"""Install sourced local showcase reports without claiming archival evidence is current."""

import json
import uuid
from datetime import timedelta
from pathlib import Path

from sqlalchemy import select, update

from .common import audit, digest, fail
from .db import now
from .geo import accountability, point
from .media import Storage, decode
from .models import Category, Media, Report, ReportMilestone, User

NAMESPACE = uuid.UUID("9e680ddd-0877-41c9-80fb-5e401f927c85")


def stable(kind, key):
    return str(uuid.uuid5(NAMESPACE, f"{kind}:{key}"))


def install_showcase(db, root=Path("data/showcase")):
    document = json.loads((root / "mumbai-archive-reports.json").read_text())
    if document.get("type") != "CivicQuestSourcedShowcase" or not document.get("reviewed_at"):
        fail("INVALID_SHOWCASE", "Showcase entries require a reviewed manifest")
    category = db.get(Category, "garbage_dump")
    if not category:
        fail("SHOWCASE_CATEGORY_MISSING", "Install categories before showcase reports", 409)
    installed = []
    for index, item in enumerate(document["items"]):
        raw = (root / item["file"]).read_bytes()
        if digest(raw) != item["sha256"]:
            fail("SHOWCASE_CHECKSUM_MISMATCH", f"Source image changed for {item['key']}", 409)
        owner = db.get(User, stable("user", item["key"]))
        if not owner:
            owner = User(
                id=stable("user", item["key"]), identity_type="registered", role="citizen",
                display_name=item["display_name"], handle=item["handle"], status="active",
            )
            db.add(owner)
        context = accountability(db, item["lat"], item["lng"], category)
        report = db.get(Report, stable("report", item["key"]))
        if not report:
            report = Report(
                id=stable("report", item["key"]), reporter_id=owner.id, report_type="place",
                category=category.code, title=item["title"], description=item["description"],
                location=point(item["lat"], item["lng"]), accuracy_m=None, address=item["address"],
                area_id=context["area"]["id"] if context["area"] else None,
                authority_id=context["authority"]["id"] if context["authority"] else None,
                status="open", visibility="public", verification="unverified",
                severity=item["severity"], demo=True, finalized_at=now(),
                created_at=now() - timedelta(hours=6 + index * 7),
            )
            db.add(report)
            db.flush()
            db.add(ReportMilestone(report_id=report.id, kind="showcase_imported", actor_id=None,
                                   details={"source_page": item["source_page"]}))
            audit(db, None, "report", report.id, "showcase_imported",
                  after={"source_page": item["source_page"]}, public=True)
        report.title = item["title"]
        report.description = item["description"]
        report.location = point(item["lat"], item["lng"])
        report.address = item["address"]
        report.area_id = context["area"]["id"] if context["area"] else None
        report.authority_id = context["authority"]["id"] if context["authority"] else None
        report.severity = item["severity"]
        provenance = {key: item[key] for key in (
            "source_page", "source_title", "creator", "captured_at", "license",
            "license_url", "location_precision"
        )}
        provenance["showcase_contributor"] = item["display_name"]
        provenance["showcase_contributor_fictional"] = True
        media = db.get(Media, stable("media", item["key"]))
        if not media:
            clean, phash = decode(raw, "image/jpeg")
            mid = stable("media", item["key"])
            original_key, public_key = f"original/{mid}", f"public/{mid}.jpg"
            Storage().put(original_key, raw, "image/jpeg")
            Storage().put(public_key, clean, "image/jpeg")
            media = Media(
                id=mid, owner_id=owner.id, report_id=report.id, role="evidence",
                original_key=original_key, public_key=public_key, content_type="image/jpeg",
                size=len(raw), sha256=digest(raw), phash=phash, state="processed",
                upload_token_hash=digest(mid), upload_expires=now(),
                flags={"safe": True, "showcase": True, "provenance": provenance, "flags": []},
            )
            db.add(media)
        else:
            media.flags = {**(media.flags or {}), "safe": True, "showcase": True,
                           "provenance": provenance}
        installed.append(report)
    # Keep the local citizen feed focused on the sourced examples. Synthetic
    # generated seed/browser fixtures remain available privately for testing.
    synthetic_reports = select(Media.report_id).where(
        Media.report_id.is_not(None), Media.flags["synthetic"].as_boolean().is_(True)
    )
    db.execute(update(Report).where(Report.id.in_(synthetic_reports)).values(visibility="private"))
    db.flush()
    return installed
