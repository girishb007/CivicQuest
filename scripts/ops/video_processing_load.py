"""Run a bounded Civic Catch video-processing drill against a local isolated stack.

The API must use the same ``CQ_VIDEO_LOAD_DATABASE_URL`` and ``CQ_MEDIA_ROOT``
as this process. The database name must contain ``video_load``; the drill refuses
any other target. All generated media is synthetic. Mutable workflow records and
storage objects are removed before exit; append-only audit history remains until
the isolated database is dropped after the drill.
"""

import argparse
import asyncio
import json
import os
import resource
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from civicquest.common import digest
from civicquest.config import settings
from civicquest.db import now
from civicquest.media import Storage
from civicquest.models import (
    CatchCaptureSession,
    Media,
    ModerationCase,
    Report,
    Session,
    User,
    XPEvent,
)
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session as DbSession


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.environ.get("CQ_VIDEO_LOAD_BASE_URL", "http://127.0.0.1:8013"))
    parser.add_argument("--origin", default=os.environ.get("CQ_VIDEO_LOAD_ORIGIN", "http://localhost:3000"))
    parser.add_argument("--workflows", type=int, default=4)
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument(
        "--output",
        default="docs/validation/video-processing-load.json",
        help="JSON evidence path",
    )
    return parser.parse_args()


def validate_target(args):
    database_url = os.environ.get("CQ_VIDEO_LOAD_DATABASE_URL", "")
    database = urlsplit(database_url.replace("postgresql+psycopg:", "postgresql:")).path.lower()
    host = urlsplit(database_url.replace("postgresql+psycopg:", "postgresql:")).hostname
    api_host = urlsplit(args.base_url).hostname
    if host not in {"127.0.0.1", "localhost"} or "video_load" not in database:
        raise SystemExit("CQ_VIDEO_LOAD_DATABASE_URL must be an isolated localhost database containing video_load")
    if api_host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("The video drill can only target a local API")
    if not 1 <= args.workflows <= 6 or not 1 <= args.concurrency <= min(args.workflows, 3):
        raise SystemExit("Use 1-6 workflows and concurrency between 1 and min(workflows, 3)")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("FFmpeg and FFprobe are required")
    return database_url


def make_video(path, duration, kind):
    codec = ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if kind == "webm":
        codec = ["-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8"]
    subprocess.run(
        [
            shutil.which("ffmpeg"),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=160x120:rate=8",
            "-t",
            str(duration),
            "-an",
            *codec,
            "-threads",
            "1",
            str(path),
        ],
        check=True,
        timeout=45,
    )


def create_principal(engine):
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with DbSession(engine) as db, db.begin():
        user = User(
            identity_type="registered",
            display_name="Synthetic video load citizen",
            handle="video_load_" + uuid.uuid4().hex[:12],
        )
        db.add(user)
        db.flush()
        db.add(
            Session(
                user_id=user.id,
                token_hash=digest(token),
                csrf_hash=digest(csrf),
                expires_at=now() + timedelta(hours=1),
            )
        )
        return user.id, user.handle, token, csrf


def response_json(response, expected=200):
    if response.status_code != expected:
        raise RuntimeError(f"{response.request.method} {response.request.url}: {response.status_code} {response.text}")
    return response.json()


async def upload_video(client, session_id, source, declared_type):
    signed = response_json(
        await client.post(
            f"/api/v1/catches/capture-sessions/{session_id}/media/presign",
            json={"content_type": declared_type, "size": len(source), "role": "evidence"},
        )
    )
    upload = await client.put(
        signed["upload_url"],
        content=source,
        headers={**signed["headers"], "X-CSRF-Token": client.headers["X-CSRF-Token"]},
    )
    response_json(upload)
    return signed


async def run_drill(args, engine, samples, user):
    user_id, handle, token, csrf = user
    timings = []
    report_ids = []
    capture_ids = []
    media_ids = []
    semaphore = asyncio.Semaphore(args.concurrency)
    client_args = {
        "base_url": args.base_url,
        "headers": {"X-CSRF-Token": csrf, "Origin": args.origin},
        "cookies": {"cq_session": token, "cq_csrf": csrf},
        "timeout": httpx.Timeout(120),
        "limits": httpx.Limits(max_connections=args.concurrency + 2, max_keepalive_connections=args.concurrency + 2),
    }
    async with httpx.AsyncClient(**client_args) as client:
        before_xp = response_json(await client.get("/api/v1/me"))["xp"]

        async def valid_workflow(index):
            async with semaphore:
                kind = "webm" if index % 2 == 0 else "mp4"
                content_type = f"video/{kind}"
                started = time.perf_counter()
                capture = response_json(
                    await client.post(
                        "/api/v1/catches/capture-sessions",
                        json={"lat": 19.018 + index * 0.00001, "lng": 72.842, "accuracy_m": 8},
                    )
                )
                capture_ids.append(capture["id"])
                signed = await upload_video(client, capture["id"], samples[kind], content_type)
                media_ids.append(signed["id"])
                completed = response_json(
                    await client.post(
                        f"/api/v1/catches/capture-sessions/{capture['id']}/media/{signed['id']}/complete"
                    )
                )
                repeated = response_json(
                    await client.post(
                        f"/api/v1/catches/capture-sessions/{capture['id']}/media/{signed['id']}/complete"
                    )
                )
                if completed != repeated or completed["state"] != "processed":
                    raise RuntimeError("Repeat completion was not stable")
                finalized = response_json(
                    await client.post(
                        f"/api/v1/catches/capture-sessions/{capture['id']}/finalize",
                        json={
                            "category": "littering",
                            "description": f"Synthetic load evidence {index}",
                            "address": "Synthetic test location, Mumbai",
                        },
                    )
                )
                if finalized["xp"] != 0:
                    raise RuntimeError("Civic Catch unexpectedly awarded XP")
                report_ids.append(finalized["id"])
                timings.append(time.perf_counter() - started)

        await asyncio.gather(*(valid_workflow(index) for index in range(args.workflows)))

        async def rejected(source, declared_type, expected_code):
            capture = response_json(
                await client.post(
                    "/api/v1/catches/capture-sessions",
                    json={"lat": 19.019, "lng": 72.843, "accuracy_m": 8},
                )
            )
            capture_ids.append(capture["id"])
            signed = await upload_video(client, capture["id"], source, declared_type)
            media_ids.append(signed["id"])
            response = await client.post(
                f"/api/v1/catches/capture-sessions/{capture['id']}/media/{signed['id']}/complete"
            )
            if response.status_code != 400 or response.json()["error"]["code"] != expected_code:
                raise RuntimeError(f"Expected {expected_code}, received {response.status_code} {response.text}")

        await rejected(samples["mp4"], "video/webm", "MEDIA_TYPE_MISMATCH")
        await rejected(samples["long"], "video/mp4", "VIDEO_DURATION")

        after_xp = response_json(await client.get("/api/v1/me"))["xp"]
        if after_xp != before_xp:
            raise RuntimeError(f"Civic Catch changed XP from {before_xp} to {after_xp}")
        discovery = [
            response_json(await client.get("/api/v1/feed/places?limit=100")),
            response_json(await client.get("/api/v1/feed/trending?limit=100")),
            response_json(
                await client.get(
                    "/api/v1/explore?lat=19.018&lng=72.842&radius_m=5000&types=place,civic_catch"
                )
            ),
            response_json(await client.get(f"/api/v1/profiles/{handle}/catches")),
        ]
        serialized = json.dumps(discovery)
        if any(report_id in serialized for report_id in report_ids):
            raise RuntimeError("A pending Civic Catch leaked into public discovery")

    with DbSession(engine) as db:
        media = list(db.scalars(select(Media).where(Media.id.in_(media_ids))))
        processed = [item for item in media if item.state == "processed"]
        if len(processed) != args.workflows:
            raise RuntimeError(f"Expected {args.workflows} processed media rows; found {len(processed)}")
        xp_count = db.query(XPEvent).filter(XPEvent.user_id == user_id).count()
        if xp_count:
            raise RuntimeError(f"Civic Catch created {xp_count} XP ledger rows")
        derivative_bytes = 0
        for item in processed:
            if item.flags.get("safety_sample_count") != 3:
                raise RuntimeError("Video safety contact sheet does not contain three samples")
            keys = [item.original_key, item.public_key, item.flags.get("poster_key"), item.flags.get("safety_key")]
            if not all(key and Storage().path(key).is_file() for key in keys):
                raise RuntimeError("A required private or public video artifact is missing")
            derivative = Storage().path(item.public_key)
            derivative_bytes += derivative.stat().st_size
            probe = subprocess.run(
                [
                    shutil.which("ffprobe"),
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=codec_name,pix_fmt:format=duration",
                    "-of",
                    "json",
                    str(derivative),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=15,
            )
            metadata = json.loads(probe.stdout)
            stream = metadata["streams"][0]
            if stream["codec_name"] != "h264" or stream["pix_fmt"] != "yuv420p":
                raise RuntimeError(f"Unexpected safe derivative format: {stream}")
            if float(metadata["format"]["duration"]) > 15.25:
                raise RuntimeError("Safe derivative exceeded the duration limit")

    ordered = sorted(timings)
    p95_index = max(0, int(0.95 * (len(ordered) - 1)))
    return {
        "synthetic_only": True,
        "physical_device_validation": False,
        "workflows": args.workflows,
        "max_concurrent_workflows": args.concurrency,
        "valid_inputs": {key: len(value) for key, value in samples.items() if key != "long"},
        "processed": args.workflows,
        "rejected": {"mime_mismatch": 1, "over_15_seconds": 1},
        "repeat_completion_stable": True,
        "poster_derivatives": args.workflows,
        "private_three_frame_safety_sheets": args.workflows,
        "public_discovery_leaks": 0,
        "xp_events": 0,
        "total_derivative_bytes": derivative_bytes,
        "latency_ms": {
            "min": round(min(timings) * 1000, 2),
            "median": round(ordered[len(ordered) // 2] * 1000, 2),
            "p95": round(ordered[p95_index] * 1000, 2),
            "max": round(max(timings) * 1000, 2),
        },
    }


def cleanup(engine, user_id):
    keys = []
    with DbSession(engine) as db, db.begin():
        report_ids = list(db.scalars(select(Report.id).where(Report.reporter_id == user_id)))
        capture_ids = list(
            db.scalars(select(CatchCaptureSession.id).where(CatchCaptureSession.user_id == user_id))
        )
        media = list(db.scalars(select(Media).where(Media.capture_session_id.in_(capture_ids))))
        for item in media:
            keys.extend(
                [item.original_key, item.public_key, item.flags.get("poster_key"), item.flags.get("safety_key")]
            )
        if report_ids:
            db.execute(delete(ModerationCase).where(ModerationCase.report_id.in_(report_ids)))
        # Audit rows are append-only by schema design. The target is a dedicated
        # disposable database, so those receipts are retained until it is dropped.
        if capture_ids:
            db.execute(delete(Media).where(Media.capture_session_id.in_(capture_ids)))
        db.execute(delete(CatchCaptureSession).where(CatchCaptureSession.user_id == user_id))
        db.execute(delete(Report).where(Report.reporter_id == user_id))
        db.execute(delete(Session).where(Session.user_id == user_id))
        db.execute(delete(User).where(User.id == user_id))
    store = Storage()
    for key in keys:
        store.delete(key)


async def main():
    args = arguments()
    database_url = validate_target(args)
    settings.cache_clear()
    engine = create_engine(database_url, pool_pre_ping=True)
    started = time.perf_counter()
    user = None
    with tempfile.TemporaryDirectory(prefix="civicquest-video-load-") as folder:
        root = Path(folder)
        mp4, webm, long_video = root / "valid.mp4", root / "valid.webm", root / "over-limit.mp4"
        make_video(mp4, 2, "mp4")
        make_video(webm, 2, "webm")
        make_video(long_video, 16, "mp4")
        samples = {"mp4": mp4.read_bytes(), "webm": webm.read_bytes(), "long": long_video.read_bytes()}
        try:
            user = create_principal(engine)
            evidence = await run_drill(args, engine, samples, user)
            usage = resource.getrusage(resource.RUSAGE_SELF)
            rss_divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
            evidence.update(
                {
                    "status": "passed",
                    "wall_seconds": round(time.perf_counter() - started, 2),
                    "driver_cpu_seconds": round(usage.ru_utime + usage.ru_stime, 2),
                    "driver_max_rss_mib": round(usage.ru_maxrss / rss_divisor, 2),
                    "limits": {
                        "max_workflows": 6,
                        "max_concurrency": 3,
                        "api_timeout_seconds": 120,
                        "input_resolution": "160x120",
                        "valid_duration_seconds": 2,
                        "over_limit_probe_seconds": 16,
                    },
                }
            )
        finally:
            if user:
                cleanup(engine, user[0])
            engine.dispose()
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
