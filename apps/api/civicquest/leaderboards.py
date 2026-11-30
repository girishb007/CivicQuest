from sqlalchemy import func, select

from .common import user_ids
from .db import now
from .models import Area, LeaderboardSnapshot, User, XPEvent
from .progress import TZ


def period_key(period: str) -> str:
    return now().astimezone(TZ).strftime("month:%Y-%m") if period == "month" else "all"


def calculate(db, area_id: str | None, period: str) -> list[dict]:
    query = select(User).where(
        User.status == "active", User.identity_type == "registered", User.handle.is_not(None)
    )
    if area_id:
        query = query.where(User.home_area_id == area_id)
    entries = []
    for user in db.scalars(query):
        xp = select(func.coalesce(func.sum(XPEvent.points), 0)).where(
            XPEvent.user_id.in_(user_ids(db, user.id))
        )
        if period == "month":
            xp = xp.where(XPEvent.local_date >= now().astimezone(TZ).date().replace(day=1).isoformat())
        entries.append(
            {"handle": user.handle, "display_name": user.display_name, "xp": int(db.scalar(xp) or 0)}
        )
    entries.sort(key=lambda entry: (-entry["xp"], entry["handle"]))
    return [{**entry, "rank": index + 1} for index, entry in enumerate(entries[:100])]


def create_snapshot(db, area_id: str | None, period: str) -> LeaderboardSnapshot:
    scope = f"local:{area_id}" if area_id else "mumbai"
    snapshot = LeaderboardSnapshot(
        scope=scope,
        period=period_key(period),
        entries=calculate(db, area_id, period),
    )
    db.add(snapshot)
    db.flush()
    return snapshot


def rebuild_snapshots(db) -> int:
    scopes: list[str | None] = [None]
    scopes.extend(
        db.scalars(select(Area.id).where(Area.active.is_(True), Area.area_type == "ward").order_by(Area.code))
    )
    count = 0
    for area_id in scopes:
        for period in ("month", "all"):
            create_snapshot(db, area_id, period)
            count += 1
    return count


def latest(db, area_id: str | None, period: str) -> LeaderboardSnapshot | None:
    scope = f"local:{area_id}" if area_id else "mumbai"
    return db.scalar(
        select(LeaderboardSnapshot)
        .where(LeaderboardSnapshot.scope == scope, LeaderboardSnapshot.period == period_key(period))
        .order_by(LeaderboardSnapshot.created_at.desc())
        .limit(1)
    )


def safe_entries(db, snapshot: LeaderboardSnapshot) -> list[dict]:
    active = {
        user.handle: user.display_name
        for user in db.scalars(
            select(User).where(
                User.status == "active", User.identity_type == "registered", User.handle.is_not(None)
            )
        )
    }
    items = [
        {**entry, "display_name": active[entry["handle"]]}
        for entry in snapshot.entries
        if entry.get("handle") in active
    ]
    return [{**entry, "rank": index + 1} for index, entry in enumerate(items)]
