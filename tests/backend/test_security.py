# ruff: noqa: F811

import io
import uuid
from datetime import timedelta

import pytest
from civicquest.config import settings
from civicquest.db import now
from civicquest.geo import point
from civicquest.media import Storage
from civicquest.models import Category, CivicAction, Media, Report, User
from PIL import Image
from sqlalchemy import select
from test_journeys import clients as client_factory  # noqa: F401


@pytest.fixture
def isolated_media(monkeypatch, tmp_path):
    monkeypatch.setenv("CQ_MEDIA_ROOT", str(tmp_path))
    settings.cache_clear()
    yield tmp_path
    settings.cache_clear()


def draft_body(db):
    category = db.scalar(
        select(Category).where(Category.report_type == "place", Category.active.is_(True)).limit(1)
    )
    assert category
    return {
        "report_type": "place",
        "category": category.code,
        "title": "Security acceptance draft",
        "description": "Synthetic evidence used only by the security test.",
        "address": "Mumbai",
        "severity": "medium",
        "lat": 19.076,
        "lng": 72.878,
        "accuracy_m": 12,
    }


def create_draft(client, db):
    response = client.post(
        "/api/v1/reports/drafts",
        json=draft_body(db),
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


def jpeg_bytes():
    output = io.BytesIO()
    Image.new("RGB", (40, 40), "#4d704b").save(output, format="JPEG")
    return output.getvalue()


def presign(client, report_id, size):
    response = client.post(
        f"/api/v1/reports/{report_id}/media/presign",
        json={"content_type": "image/jpeg", "size": size, "role": "evidence"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_mutations_require_session_csrf_and_same_origin(db, client_factory):
    owner, _ = client_factory()
    body = draft_body(db)
    path = "/api/v1/reports/drafts"
    key = {"Idempotency-Key": str(uuid.uuid4())}

    csrf = owner.headers.pop("x-csrf-token")
    missing = owner.post(path, json=body, headers=key)
    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "CSRF_FAILED"

    owner.headers["x-csrf-token"] = csrf
    foreign = owner.post(
        path,
        json=body,
        headers={**key, "Origin": "https://attacker.example"},
    )
    assert foreign.status_code == 403
    assert foreign.json()["error"]["code"] == "ORIGIN_REJECTED"
    safe_read = owner.get("/api/v1/me")
    assert safe_read.status_code == 200
    assert safe_read.headers["x-content-type-options"] == "nosniff"
    assert safe_read.headers["x-frame-options"] == "DENY"
    assert safe_read.headers["cache-control"] == "no-store"
    assert safe_read.headers["x-request-id"]


def test_report_and_upload_idor_mime_size_corruption_and_reuse(
    db, client_factory, isolated_media
):
    owner, _ = client_factory()
    stranger, _ = client_factory()
    report_id = create_draft(owner, db)
    assert stranger.get(f"/api/v1/reports/{report_id}").status_code == 404
    assert stranger.patch(f"/api/v1/reports/{report_id}", json=draft_body(db)).status_code == 403
    assert stranger.post(
        f"/api/v1/reports/{report_id}/media/presign",
        json={"content_type": "image/jpeg", "size": 20, "role": "evidence"},
    ).status_code == 403

    valid = jpeg_bytes()
    valid_report = create_draft(owner, db)
    signed = presign(owner, valid_report, len(valid))
    assert stranger.put(
        signed["upload_url"], content=valid, headers=signed["headers"]
    ).status_code == 403
    mismatch = owner.put(
        signed["upload_url"], content=valid, headers={"Content-Type": "image/png"}
    )
    assert mismatch.status_code == 415
    assert mismatch.json()["error"]["code"] == "UPLOAD_TYPE_MISMATCH"
    assert owner.put(signed["upload_url"], content=valid, headers=signed["headers"]).status_code == 200
    assert stranger.post(f"/api/v1/media/{signed['id']}/complete").status_code == 403
    completed = owner.post(f"/api/v1/media/{signed['id']}/complete")
    assert completed.status_code == 200
    assert completed.json()["state"] == "processed"
    assert owner.put(signed["upload_url"], content=valid, headers=signed["headers"]).status_code == 403
    assert stranger.get(f"/api/v1/media/{signed['id']}/view").status_code == 404
    assert owner.get(f"/api/v1/media/{signed['id']}/view").status_code == 200

    short_report = create_draft(owner, db)
    short = presign(owner, short_report, 10)
    too_large = owner.put(short["upload_url"], content=b"x" * 11, headers=short["headers"])
    assert too_large.status_code == 413
    assert too_large.json()["error"]["code"] == "UPLOAD_TOO_LARGE"

    corrupt_data = b"not-a-real-jpeg"
    corrupt_report = create_draft(owner, db)
    corrupt = presign(owner, corrupt_report, len(corrupt_data))
    assert owner.put(
        corrupt["upload_url"], content=corrupt_data, headers=corrupt["headers"]
    ).status_code == 200
    rejected = owner.post(f"/api/v1/media/{corrupt['id']}/complete")
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "INVALID_IMAGE"
    assert stranger.get(f"/api/v1/media/{corrupt['id']}/view").status_code == 404


def test_originals_are_moderator_only_and_restriction_revokes_public_delivery(
    db, client_factory, isolated_media
):
    owner, owner_id = client_factory()
    stranger, _ = client_factory(True)
    moderator, moderator_id = client_factory(True)
    db.get(User, moderator_id).role = "moderator"
    category = "security_" + uuid.uuid4().hex
    db.add(Category(code=category, name="Security test", report_type="place", family="waste"))
    db.flush()
    report = Report(
        reporter_id=owner_id,
        category=category,
        report_type="place",
        title="Delivery authorization test",
        location=point(19.076, 72.878),
        status="open",
        visibility="public",
    )
    db.add(report)
    db.flush()
    media = Media(
        owner_id=owner_id,
        report_id=report.id,
        role="evidence",
        original_key=f"original/security-{uuid.uuid4().hex}.jpg",
        public_key=f"public/security-{uuid.uuid4().hex}.jpg",
        content_type="image/jpeg",
        size=8,
        state="processed",
        upload_token_hash="expired-test-token",
        upload_expires=now() + timedelta(minutes=5),
        flags={"public_content_type": "image/jpeg"},
    )
    db.add(media)
    db.flush()
    Storage().put(media.original_key, b"original", "image/jpeg")
    Storage().put(media.public_key, b"public", "image/jpeg")

    assert stranger.get(f"/api/v1/media/{media.id}/view").content == b"public"
    assert stranger.get(f"/api/v1/admin/media/{media.id}/original").status_code == 403
    original = moderator.get(f"/api/v1/admin/media/{media.id}/original")
    assert original.status_code == 200
    assert original.content == b"original"
    detail = stranger.get(f"/api/v1/reports/{report.id}").json()
    assert "original_key" not in str(detail)
    assert "public_key" not in str(detail)

    report.visibility = "restricted"
    db.flush()
    assert stranger.get(f"/api/v1/reports/{report.id}").status_code == 404
    assert stranger.get(f"/api/v1/media/{media.id}/view").status_code == 404
    assert owner.get(f"/api/v1/media/{media.id}/view").status_code == 200


def test_registered_citizen_cannot_cross_moderator_or_admin_boundaries(db, client_factory):
    citizen, citizen_id = client_factory(True)
    assert citizen.get("/api/v1/admin/moderation/cases").status_code == 403
    assert citizen.get("/api/v1/admin/escalation-cases").status_code == 403
    assert citizen.get("/api/v1/admin/jobs").status_code == 403
    assert citizen.get("/api/v1/admin/community-groups").status_code == 403
    assert citizen.post(
        "/api/v1/admin/actions",
        json={"role": "admin"},
        headers={"Idempotency-Key": str(uuid.uuid4())},
    ).status_code == 403
    assert db.get(User, citizen_id).role == "citizen"


def test_checkin_challenge_is_user_bound_and_single_use(db, client_factory):
    first, first_id = client_factory(True)
    second, _ = client_factory(True)
    event = CivicAction(
        created_by=first_id,
        title="Security acceptance action",
        description="Synthetic event for check-in replay testing.",
        organizer="CivicQuest test",
        location_name="Mumbai test point",
        location=point(19.02, 72.84),
        starts_at=now() - timedelta(minutes=5),
        ends_at=now() + timedelta(hours=1),
        capacity=5,
        status="published",
    )
    db.add(event)
    db.flush()
    assert first.post(f"/api/v1/civic-actions/{event.id}/join").status_code == 200
    assert second.post(f"/api/v1/civic-actions/{event.id}/join").status_code == 200
    token = first.post(f"/api/v1/civic-actions/{event.id}/check-in/challenge").json()["challenge"]
    payload = {"lat": 19.02, "lng": 72.84, "accuracy_m": 10, "challenge": token}
    stolen = second.post(f"/api/v1/civic-actions/{event.id}/check-in", json=payload)
    assert stolen.status_code == 409
    assert stolen.json()["error"]["code"] == "CHECKIN_CHALLENGE_INVALID"
    assert first.post(f"/api/v1/civic-actions/{event.id}/check-in", json=payload).status_code == 200
    replay = first.post(f"/api/v1/civic-actions/{event.id}/check-in", json=payload)
    assert replay.status_code == 409
    assert replay.json()["error"]["code"] == "CHECKIN_CHALLENGE_INVALID"
