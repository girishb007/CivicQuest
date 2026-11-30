"""Bounded authenticated-write load drill against the local CivicQuest stack.

The drill creates a temporary public report plus isolated registered citizens,
uses their real session and CSRF cookies against the HTTP API, validates the
database invariants, and removes every fixture in a ``finally`` block.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import secrets
import statistics
import time
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import psycopg


@dataclass(frozen=True)
class Actor:
    user_id: str
    session_id: str
    token: str
    csrf: str


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[round((len(ordered) - 1) * fraction)] * 1000


def local_database_url() -> str:
    raw = os.environ.get("CQ_LOAD_DATABASE_URL", "")
    if not raw:
        raise SystemExit("Set CQ_LOAD_DATABASE_URL to the local PostGIS database used by the API")
    url = raw.replace("postgresql+psycopg:", "postgresql:")
    parsed = urlsplit(url)
    if parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Authenticated write load is restricted to a loopback PostgreSQL server")
    if parsed.path.rstrip("/") not in {"/civicquest", "/civicquest_write_load"}:
        raise SystemExit("Use only the local civicquest or civicquest_write_load database")
    return url


def provision(url: str, users: int) -> tuple[str, list[Actor]]:
    report_id = str(uuid.uuid4())
    reporter_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    actors: list[Actor] = []
    with psycopg.connect(url) as db:
        category = db.execute(
            "SELECT code FROM categories WHERE report_type = 'place' AND active ORDER BY code LIMIT 1"
        ).fetchone()
        if not category:
            raise RuntimeError("Seed at least one active Place category before running the drill")
        db.execute(
            """INSERT INTO users
               (id, created_at, identity_type, role, status, display_name,
                notify_report_updates, notify_action_reminders, notify_push)
               VALUES (%s, %s, 'registered', 'citizen', 'active', %s, true, true, false)""",
            (reporter_id, now, "Write load fixture reporter"),
        )
        db.execute(
            """INSERT INTO reports
               (id, created_at, reporter_id, report_type, category, title, description,
                location, accuracy_m, address, status, visibility, verification, severity,
                demo, finalized_at)
               VALUES (%s, %s, %s, 'place', %s, %s, %s,
                ST_SetSRID(ST_MakePoint(72.8777, 19.0760), 4326)::geography,
                10, 'TEMPORARY AUTHENTICATED WRITE LOAD FIXTURE', 'open', 'public',
                'unverified', 2, true, %s)""",
            (
                report_id,
                now,
                reporter_id,
                category[0],
                "Temporary authenticated write-load report",
                "Automatically removed after the bounded local acceptance drill.",
                now,
            ),
        )
        for index in range(users):
            actor = Actor(
                user_id=str(uuid.uuid4()),
                session_id=str(uuid.uuid4()),
                token=secrets.token_urlsafe(32),
                csrf=secrets.token_urlsafe(32),
            )
            actors.append(actor)
            db.execute(
                """INSERT INTO users
                   (id, created_at, identity_type, role, status, display_name,
                    notify_report_updates, notify_action_reminders, notify_push)
                   VALUES (%s, %s, 'registered', 'citizen', 'active', %s, true, true, false)""",
                (actor.user_id, now, f"Write load citizen {index + 1}"),
            )
            db.execute(
                """INSERT INTO sessions
                   (id, created_at, user_id, token_hash, csrf_hash, expires_at, revoked)
                   VALUES (%s, %s, %s, %s, %s, %s, false)""",
                (
                    actor.session_id,
                    now,
                    actor.user_id,
                    digest(actor.token),
                    digest(actor.csrf),
                    now + timedelta(hours=1),
                ),
            )
    return report_id, actors


def validate(url: str, report_id: str, actors: list[Actor]) -> dict:
    actor_ids = [actor.user_id for actor in actors]
    expected = len(actors)
    with psycopg.connect(url) as db:
        counts = {
            "seen_confirmations": db.execute(
                "SELECT count(*) FROM seen_confirmations WHERE report_id = %s", (report_id,)
            ).fetchone()[0],
            "votes": db.execute(
                "SELECT count(*) FROM report_votes WHERE report_id = %s", (report_id,)
            ).fetchone()[0],
            "follows": db.execute(
                "SELECT count(*) FROM report_follows WHERE report_id = %s", (report_id,)
            ).fetchone()[0],
            "selected_portraits": db.execute(
                "SELECT count(*) FROM users WHERE id = ANY(%s) AND portrait_id = 'explorer'",
                (actor_ids,),
            ).fetchone()[0],
            "escalation_cases": db.execute(
                "SELECT count(*) FROM escalation_cases WHERE report_id = %s", (report_id,)
            ).fetchone()[0],
            "xp_events": db.execute(
                "SELECT count(*) FROM xp_events WHERE user_id = ANY(%s)", (actor_ids,)
            ).fetchone()[0],
        }
    expected_escalations = 1 if expected >= 10 else 0
    checks = {
        "one_seen_per_citizen": counts["seen_confirmations"] == expected,
        "one_vote_per_citizen": counts["votes"] == expected,
        "one_follow_per_citizen": counts["follows"] == expected,
        "absolute_profile_update": counts["selected_portraits"] == expected,
        "single_threshold_case": counts["escalation_cases"] == expected_escalations,
        "no_attention_xp": counts["xp_events"] == 0,
    }
    return {"counts": counts, "checks": checks, "passed": all(checks.values())}


def cleanup(url: str, report_id: str, actors: list[Actor]) -> dict:
    user_ids = [actor.user_id for actor in actors]
    with psycopg.connect(url) as db:
        reporter = db.execute("SELECT reporter_id FROM reports WHERE id = %s", (report_id,)).fetchone()
        all_users = user_ids + ([reporter[0]] if reporter else [])
        escalation_ids = [
            row[0]
            for row in db.execute("SELECT id FROM escalation_cases WHERE report_id = %s", (report_id,))
        ]
        notification_ids = [
            row[0]
            for row in db.execute(
                "SELECT id FROM notifications WHERE user_id = ANY(%s) OR dedupe_key LIKE %s",
                (all_users, f"%{report_id}%"),
            )
        ]
        outbox_ids = [
            row[0]
            for row in db.execute(
                """SELECT id FROM outbox
                   WHERE dedupe_key LIKE %s OR payload::text LIKE %s""",
                (f"%{report_id}%", f"%{report_id}%"),
            )
        ]
        if notification_ids:
            outbox_ids.extend(
                row[0]
                for row in db.execute(
                    "SELECT id FROM outbox WHERE payload->>'notification_id' = ANY(%s)",
                    (notification_ids,),
                )
            )
        outbox_ids = list(set(outbox_ids))
        if outbox_ids:
            # Serialize cleanup with the native worker. It may have selected an
            # event before this transaction and can add its receipt while the
            # drill is finishing.
            list(db.execute("SELECT id FROM outbox WHERE id = ANY(%s) FOR UPDATE", (outbox_ids,)))
            db.execute("DELETE FROM job_receipts WHERE event_id = ANY(%s)", (outbox_ids,))
            db.execute("DELETE FROM outbox WHERE id = ANY(%s)", (outbox_ids,))
        if notification_ids:
            db.execute("DELETE FROM notifications WHERE id = ANY(%s)", (notification_ids,))
        # Audit history is intentionally append-only. The temporary UUIDs and
        # actions remain as private drill evidence; operational fixtures are
        # removed below.
        if escalation_ids:
            db.execute("DELETE FROM complaints WHERE escalation_id = ANY(%s)", (escalation_ids,))
        db.execute("DELETE FROM escalation_cases WHERE report_id = %s", (report_id,))
        db.execute("DELETE FROM report_follows WHERE report_id = %s", (report_id,))
        db.execute("DELETE FROM report_votes WHERE report_id = %s", (report_id,))
        db.execute("DELETE FROM seen_confirmations WHERE report_id = %s", (report_id,))
        db.execute("DELETE FROM sessions WHERE user_id = ANY(%s)", (all_users,))
        db.execute("DELETE FROM reports WHERE id = %s", (report_id,))
        db.execute("DELETE FROM users WHERE id = ANY(%s)", (all_users,))
    with psycopg.connect(url) as db:
        remaining = {
            "report": db.execute("SELECT count(*) FROM reports WHERE id = %s", (report_id,)).fetchone()[0],
            "users": db.execute("SELECT count(*) FROM users WHERE id = ANY(%s)", (all_users,)).fetchone()[0],
            "sessions": db.execute(
                "SELECT count(*) FROM sessions WHERE user_id = ANY(%s)", (all_users,)
            ).fetchone()[0],
        }
    return {"remaining": remaining, "passed": not any(remaining.values())}


async def exercise(base_url: str, report_id: str, actors: list[Actor], duplicates: int) -> list[dict]:
    results: list[dict] = []
    limits = httpx.Limits(max_connections=len(actors) * duplicates, max_keepalive_connections=len(actors))

    async def request(client: httpx.AsyncClient, operation: str, method: str, path: str, body=None):
        started = time.perf_counter()
        try:
            response = await client.request(method, path, json=body)
            results.append(
                {
                    "operation": operation,
                    "status": response.status_code,
                    "elapsed": time.perf_counter() - started,
                    "error_code": (
                        response.json().get("error", {}).get("code") if response.status_code != 200 else None
                    ),
                }
            )
        except Exception as exc:
            results.append(
                {
                    "operation": operation,
                    "status": 0,
                    "elapsed": time.perf_counter() - started,
                    "error_code": type(exc).__name__,
                }
            )

    clients = [
        httpx.AsyncClient(
            base_url=base_url,
            timeout=20,
            limits=limits,
            cookies={"cq_session": actor.token, "cq_csrf": actor.csrf},
            headers={"X-CSRF-Token": actor.csrf, "Origin": "http://localhost:3000"},
        )
        for actor in actors
    ]
    try:
        auth = await asyncio.gather(*(client.get("/api/v1/me") for client in clients))
        if any(response.status_code != 200 for response in auth):
            raise RuntimeError("A provisioned registered session was rejected by the API")
        operations = [
            ("seen", "POST", f"/api/v1/reports/{report_id}/seen", None),
            ("vote", "POST", f"/api/v1/reports/{report_id}/upvotes", None),
            ("follow", "POST", f"/api/v1/reports/{report_id}/follow", None),
            ("portrait", "PUT", "/api/v1/profiles/me/portrait", {"portrait_id": "explorer"}),
        ]
        for operation, method, path, body in operations:
            await asyncio.gather(
                *(
                    request(client, operation, method, path, body)
                    for client in clients
                    for _ in range(duplicates)
                )
            )
    finally:
        await asyncio.gather(*(client.aclose() for client in clients))
    return results


def summarize(results: list[dict]) -> dict:
    measurements = {}
    for operation in sorted({item["operation"] for item in results}):
        group = [item for item in results if item["operation"] == operation]
        times = [item["elapsed"] for item in group]
        measurements[operation] = {
            "requests": len(group),
            "successes": sum(item["status"] == 200 for item in group),
            "errors": sum(item["status"] != 200 for item in group),
            "p50_ms": round(statistics.median(times) * 1000, 2),
            "p95_ms": round(percentile(times, 0.95), 2),
            "max_ms": round(max(times) * 1000, 2),
            "statuses": dict(sorted(Counter(str(item["status"]) for item in group).items())),
            "error_codes": dict(
                sorted(Counter(item["error_code"] for item in group if item["error_code"]).items())
            ),
        }
    return measurements


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8001")
    parser.add_argument("--users", type=int, default=12)
    parser.add_argument("--duplicates", type=int, default=2)
    parser.add_argument("--output", default="docs/validation/authenticated-write-load.json")
    args = parser.parse_args()
    if not 2 <= args.users <= 25 or not 2 <= args.duplicates <= 4:
        raise SystemExit("Keep this laptop drill bounded: users 2-25 and duplicates 2-4")
    if urlsplit(args.base_url).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Authenticated write load is restricted to a loopback API")

    url = local_database_url()
    report_id = ""
    actors: list[Actor] = []
    validation = {"passed": False}
    cleanup_result = {"passed": False}
    results: list[dict] = []
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(base_url=args.base_url, timeout=5) as client:
            ready = await client.get("/health/ready")
            ready.raise_for_status()
        report_id, actors = provision(url, args.users)
        results = await exercise(args.base_url, report_id, actors, args.duplicates)
        validation = validate(url, report_id, actors)
    finally:
        if report_id:
            cleanup_result = cleanup(url, report_id, actors)

    measurements = summarize(results)
    errors = [item for item in results if item["status"] != 200]
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "local authenticated CSRF-protected writes against real API and PostGIS",
        "concurrent_users": args.users,
        "duplicate_requests_per_user": args.duplicates,
        "total_requests": len(results),
        "duration_seconds": round(time.perf_counter() - started, 2),
        "failures": len(errors),
        "measurements": measurements,
        "database_invariants": validation,
        "fixture_cleanup": cleanup_result,
        "passed": not errors and validation["passed"] and cleanup_result["passed"],
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
