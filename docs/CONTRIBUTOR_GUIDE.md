# CivicQuest contributor guide

## Start the application

Use Docker Desktop or Colima with Docker Compose:

```sh
cp .env.example .env
docker compose up --build
```

Open `http://localhost:3000`. The first startup migrates and seeds synthetic local data. The API readiness endpoint is `http://localhost:8000/health/ready`; PostgreSQL is exposed on `127.0.0.1:55432` with database/user/password `civicquest` for local use only.

The native macOS alternative is documented in [LOCAL_NATIVE.md](LOCAL_NATIVE.md). Never point tests, seed, rebuild, load, backup/restore drills, or reference imports at a production database.

## Repository layout

- `apps/web`: Next.js mobile web/PWA.
- `apps/api/civicquest`: FastAPI domain, API, worker, media and CLI code.
- `infrastructure/database`: Alembic migrations.
- `infrastructure/docker`: production-like local images.
- `infrastructure/terraform`: reviewed AWS configuration; applying it is a separate approved operation.
- `tests/backend` and `tests/e2e`: backend/PostGIS and browser acceptance.
- `data/reference`: reviewed source manifests. Keep source, effective date, license, checksum and review state with imported civic data.

## Change rules

Keep lifecycle, visibility and verification independent. Save a domain change and its outbox event in one transaction. Make retryable mutations idempotent and reward grants ledger-backed. Public responses must never expose original media keys, private moderation notes, precise event check-ins, or private reports.

Do not represent fixtures, mocked providers, archived photographs or emulator results as live civic facts. Operational BMC ownership and MLA/MP context are separate concepts. Add or update migrations for schema changes; do not rewrite applied migrations.

## Checks

Run the smallest relevant checks while working, then the complete gate before handoff:

```sh
uv run ruff check apps/api tests/backend scripts/ops
CQ_TEST_DATABASE_URL=postgresql+psycopg://civicquest@127.0.0.1:55434/civicquest_test uv run pytest -q
cd apps/web && pnpm typecheck && pnpm test
pnpm playwright test
```

PostGIS tests require an isolated, migrated and seeded test database. Physical Android Chrome and iPhone Safari remain required for final camera, video, Web Share, install and permission acceptance.

