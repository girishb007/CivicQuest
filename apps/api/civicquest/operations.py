"""Account privacy and recoverable operator jobs."""

from datetime import timedelta

from fastapi import APIRouter, Depends, Response
from sqlalchemy import delete, select

from .auth import current_user, moderator
from .common import audit, fail, notify, user_ids
from .config import settings
from .db import get_db, now
from .media import Storage
from .models import (
    Audit,
    CivicAction,
    Dataset,
    Identity,
    Media,
    Notification,
    Outbox,
    Participation,
    PushSubscription,
    Report,
    Resolution,
    Session,
    ShareCard,
    User,
)

router = APIRouter(prefix="/api/v1")


@router.delete("/sessions")
def revoke_sessions(response: Response, user=Depends(current_user), db=Depends(get_db, scope="function")):
    for session in db.scalars(select(Session).where(Session.user_id.in_(user_ids(db, user.id)))):
        session.revoked = True
    response.delete_cookie("cq_session")
    response.delete_cookie("cq_csrf")
    audit(db, user.id, "user", user.id, "sessions_revoked")
    return {"revoked": True}


@router.delete("/account")
def delete_account(response: Response, user=Depends(current_user), db=Depends(get_db, scope="function")):
    ids = user_ids(db, user.id)
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    for member in db.scalars(select(User).where(User.id.in_(ids))):
        member.status = "deleted"
        member.email = None
        member.handle = None
        member.display_name = "Deleted account"
        member.portrait_id = None
    for session in db.scalars(select(Session).where(Session.user_id.in_(ids))):
        session.revoked = True
    db.execute(delete(Identity).where(Identity.user_id.in_(ids)))
    db.execute(delete(PushSubscription).where(PushSubscription.user_id.in_(ids)))
    for report in db.scalars(select(Report).where(Report.reporter_id.in_(ids))):
        report.visibility = "removed"
        report.resolved_at = report.resolved_at or now()
    for card in db.scalars(select(ShareCard).where(ShareCard.user_id.in_(ids))):
        card.state = "revoked"
    audit(db, user.id, "user", user.id, "account_deleted")
    response.delete_cookie("cq_session")
    response.delete_cookie("cq_csrf")
    return {"deleted": True, "original_retention_days": settings().original_retention_days}


@router.get("/admin/jobs")
def jobs(user=Depends(moderator), db=Depends(get_db, scope="function")):
    return {
        "items": [
            {
                "id": event.id,
                "kind": event.kind,
                "state": event.state,
                "attempts": event.attempts,
                "error_type": event.error,
                "available_at": event.available_at.isoformat(),
            }
            for event in db.scalars(
                select(Outbox).where(Outbox.state != "complete").order_by(Outbox.created_at).limit(100)
            )
        ]
    }


@router.post("/admin/jobs/{event_id}/retry")
def retry(event_id: str, user=Depends(moderator), db=Depends(get_db, scope="function")):
    event = db.scalar(select(Outbox).where(Outbox.id == event_id).with_for_update())
    if not event or event.state != "dead":
        fail("NOT_RETRYABLE", "Only a dead job can be manually retried", 409)
    event.state = "pending"
    event.attempts = 0
    event.available_at = now()
    event.dispatched_at = None
    audit(db, user.id, "job", event.id, "retried")
    return {"state": event.state}


@router.get("/admin/datasets")
def datasets(user=Depends(moderator), db=Depends(get_db, scope="function")):
    return {
        "items": [
            {
                "id": item.id,
                "name": item.name,
                "version": item.version,
                "source_url": item.source_url,
                "license": item.license,
                "reviewed": item.reviewed,
                "synthetic": item.synthetic,
                "checksum": item.checksum,
            }
            for item in db.scalars(select(Dataset).order_by(Dataset.created_at.desc()))
        ]
    }


def retain_originals(db):
    cutoff = now() - timedelta(days=settings().original_retention_days)
    store = Storage()
    count = 0
    query = select(Media).where(Media.purged_at.is_(None), Media.state == "processed")

    def last_report_closure(report):
        if report.status == "resolved" and report.resolved_at:
            return report.resolved_at
        if report.visibility not in {"restricted", "removed"} and report.status != "rejected":
            return None
        return db.scalar(
            select(Audit.created_at)
            .where(
                Audit.target_type == "report",
                Audit.target_id == report.id,
                Audit.action.in_(
                    [
                        "restrict",
                        "remove",
                        "reject",
                        "duplicate_merged",
                        "catch_restricted",
                        "catch_removed",
                    ]
                ),
            )
            .order_by(Audit.created_at.desc())
            .limit(1)
        ) or report.finalized_at or report.created_at

    def closure(media):
        if media.action_id:
            participation = db.get(Participation, (media.action_id, media.owner_id))
            if participation and participation.state in {"verified", "rejected"}:
                return participation.reviewed_at
        if media.resolution_id:
            resolution = db.get(Resolution, media.resolution_id)
            if resolution and resolution.state in {"verified", "accepted", "rejected"}:
                report = db.get(Report, resolution.report_id)
                return last_report_closure(report) or resolution.created_at
        if media.report_id:
            return last_report_closure(db.get(Report, media.report_id))
        return None

    for media in db.scalars(query.with_for_update(skip_locked=True)):
        closed_at = closure(media)
        if not closed_at or closed_at >= cutoff:
            continue
        store.delete(media.original_key)
        store.delete(media.flags.get("safety_key"))
        media.purged_at = now()
        count += 1
    return count


def schedule_action_reminders(db, at=None):
    at = at or now()
    created = 0
    rows = db.execute(
        select(Participation, CivicAction, User)
        .join(CivicAction, CivicAction.id == Participation.action_id)
        .join(User, User.id == Participation.user_id)
        .where(
            CivicAction.status == "published",
            CivicAction.starts_at > at,
            CivicAction.starts_at <= at + timedelta(hours=24),
            Participation.state.in_(["joined", "checked_in"]),
            User.status == "active",
            User.notify_action_reminders.is_(True),
        )
    )
    for participation, action, user in rows:
        hours = (action.starts_at - at).total_seconds() / 3600
        band = "2h" if hours <= 2 else "24h"
        key = f"action-reminder:{action.id}:{participation.user_id}:{band}"
        before = db.scalar(select(Notification.id).where(Notification.dedupe_key == key))
        notify(
            db,
            participation.user_id,
            "Civic Action starts soon" if band == "2h" else "Civic Action tomorrow",
            f"{action.title} · {action.location_name}",
            f"/actions/{action.id}",
            key,
        )
        created += int(before is None)
    return created
