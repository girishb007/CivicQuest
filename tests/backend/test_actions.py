from datetime import timedelta

import pytest
from civicquest.action_routes import action_data, approve_participant, challenge, checkin, join
from civicquest.db import now
from civicquest.geo import point
from civicquest.models import CivicAction, Notification, Outbox, Participation, User
from civicquest.progress import profile
from civicquest.schemas import Checkin, Decision
from fastapi import HTTPException
from sqlalchemy import func, select


def test_action_geofence_replay_approval_and_invalidation(db):
    citizen = User(identity_type="registered")
    admin = User(identity_type="registered", role="admin")
    db.add_all([citizen, admin])
    db.flush()
    event = CivicAction(
        created_by=admin.id,
        title="Synthetic cleanup",
        description="Synthetic cleanup event",
        organizer="Test",
        location_name="Test",
        location=point(19.02, 72.84),
        starts_at=now() - timedelta(minutes=5),
        ends_at=now() + timedelta(hours=2),
        capacity=1,
        status="published",
    )
    db.add(event)
    db.flush()
    join(event.id, citizen, db)
    db.flush()
    token = challenge(event.id, citizen, db)["challenge"]
    db.flush()
    with pytest.raises(HTTPException):
        checkin(event.id, Checkin(lat=19.2, lng=72.84, accuracy_m=10, challenge=token), citizen, db)
    checkin(event.id, Checkin(lat=19.02, lng=72.84, accuracy_m=10, challenge=token), citizen, db)
    db.flush()
    with pytest.raises(HTTPException):
        checkin(event.id, Checkin(lat=19.02, lng=72.84, accuracy_m=10, challenge=token), citizen, db)
    assert profile(db, citizen)["xp"] == 0
    participation = db.get(Participation, (event.id, citizen.id))
    participation.state = "pending"
    db.flush()
    approve_participant(
        event.id, citizen.id, Decision(approved=True, reason="Reviewed before and after proof"), admin, db
    )
    db.flush()
    participation = db.get(Participation, (event.id, citizen.id))
    assert participation.reviewed_at is not None
    assert action_data(db, event, citizen)["participation"]["review_reason"] == (
        "Reviewed before and after proof"
    )
    approve_participant(event.id, citizen.id, Decision(approved=True, reason="Repeated approval"), admin, db)
    assert profile(db, citizen)["xp"] == 120
    assert "first_verified_action" in profile(db, citizen)["badges"]
    from civicquest.routes import claim_quest

    claim_quest("cleanup", citizen, db)
    assert profile(db, citizen)["xp"] == 145
    approve_participant(
        event.id, citizen.id, Decision(approved=False, reason="Proof invalidated after review"), admin, db
    )
    assert profile(db, citizen)["xp"] == 0
    assert "first_verified_action" not in profile(db, citizen)["badges"]


def test_action_reminders_respect_preferences_bands_and_deduplicate(db):
    from civicquest.operations import schedule_action_reminders

    reference = now()
    admin = User(identity_type="registered", role="admin")
    citizen = User(identity_type="registered", notify_action_reminders=True)
    opted_out = User(identity_type="registered", notify_action_reminders=False)
    db.add_all([admin, citizen, opted_out])
    db.flush()
    event = CivicAction(
        created_by=admin.id,
        title="Reminder test Action",
        description="Synthetic scheduled reminder acceptance.",
        organizer="Test",
        location_name="Test location",
        location=point(19.02, 72.84),
        starts_at=reference + timedelta(hours=20),
        ends_at=reference + timedelta(hours=24),
        capacity=5,
        status="published",
    )
    db.add(event)
    db.flush()
    db.add_all(
        [
            Participation(action_id=event.id, user_id=citizen.id),
            Participation(action_id=event.id, user_id=opted_out.id),
        ]
    )
    db.flush()
    assert schedule_action_reminders(db, reference) == 1
    assert schedule_action_reminders(db, reference) == 0
    assert schedule_action_reminders(db, reference + timedelta(hours=19)) == 1
    assert db.scalar(
        select(func.count()).select_from(Notification).where(Notification.user_id == citizen.id)
    ) == 2
    assert db.scalar(
        select(func.count()).select_from(Notification).where(Notification.user_id == opted_out.id)
    ) == 0
    assert db.scalar(select(func.count()).select_from(Outbox).where(Outbox.kind == "push")) >= 2
