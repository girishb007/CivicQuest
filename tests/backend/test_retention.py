import uuid
from datetime import timedelta

from civicquest.db import now
from civicquest.geo import point
from civicquest.media import Storage
from civicquest.models import Audit, Category, CivicAction, Media, Participation, Report, Resolution, User
from civicquest.operations import retain_originals


def test_retention_purges_private_originals_for_all_closed_media_workflows(db):
    old = now() - timedelta(days=31)
    user = User(identity_type="registered")
    category = Category(
        code="retention_" + uuid.uuid4().hex[:8],
        name="Retention test",
        report_type="place",
        family="waste",
    )
    db.add_all([user, category])
    db.flush()

    def report(**values):
        item = Report(
            reporter_id=user.id,
            report_type=values.pop("report_type", "place"),
            category=category.code,
            title="Retention test",
            location=point(19.02, 72.84),
            status=values.pop("status", "open"),
            visibility=values.pop("visibility", "public"),
            finalized_at=old,
            **values,
        )
        db.add(item)
        db.flush()
        return item

    resolved = report(status="resolved", resolved_at=old)
    removed_catch = report(report_type="civic_catch", visibility="removed")
    db.add(
        Audit(
            target_type="report",
            target_id=removed_catch.id,
            action="catch_removed",
            created_at=old,
        )
    )
    resolution_report = report()
    resolution = Resolution(
        report_id=resolution_report.id,
        user_id=user.id,
        description="Rejected old proof",
        state="rejected",
        created_at=old,
    )
    action = CivicAction(
        created_by=user.id,
        title="Old reviewed Action",
        description="Retention acceptance",
        organizer="Test",
        location_name="Test",
        location=point(19.02, 72.84),
        starts_at=old - timedelta(hours=2),
        ends_at=old - timedelta(hours=1),
        capacity=5,
        status="completed",
    )
    db.add_all([resolution, action])
    db.flush()
    db.add(
        Participation(
            action_id=action.id,
            user_id=user.id,
            state="verified",
            checked_in_at=old,
            reviewed_at=old,
        )
    )
    db.flush()

    store = Storage()
    media = []
    for index, links in enumerate(
        [
            {"report_id": resolved.id},
            {"report_id": removed_catch.id},
            {"resolution_id": resolution.id},
            {"action_id": action.id},
        ]
    ):
        token = uuid.uuid4().hex
        original = f"original/retention-{token}.jpg"
        public = f"public/retention-{token}.jpg"
        flags = {}
        if index == 1:
            flags["safety_key"] = f"original/retention-safety-{token}.jpg"
            store.put(flags["safety_key"], b"private safety frame", "image/jpeg")
        item = Media(
            owner_id=user.id,
            role="evidence",
            original_key=original,
            public_key=public,
            content_type="image/jpeg",
            size=8,
            upload_token_hash=token,
            upload_expires=now(),
            state="processed",
            flags=flags,
            **links,
        )
        db.add(item)
        store.put(original, b"original", "image/jpeg")
        store.put(public, b"derivative", "image/jpeg")
        media.append(item)
    db.flush()

    assert retain_originals(db) == 4
    for item in media:
        assert item.purged_at is not None
        assert not store.path(item.original_key).exists()
        assert store.path(item.public_key).exists()
        if item.flags.get("safety_key"):
            assert not store.path(item.flags["safety_key"]).exists()
