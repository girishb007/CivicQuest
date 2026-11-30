# Vercel free beta — deployment preparation

Status: configuration prepared, not deployed. No public URL exists yet. Vercel account access and a hosted API are still required.

Use a Hobby project only for a personal, non-commercial beta. Do not choose Pro, a Pro trial, paid marketplace integrations or a purchased domain for this $0 rollout.

## Vercel project settings

- Framework: Next.js.
- Root Directory: `apps/web`.
- Include files outside the root directory in the build so the workspace lockfile is available.
- Node.js: 22.x.
- Install: `pnpm install --frozen-lockfile` (pnpm 10.17.1 from root packageManager).
- Build: `node scripts/vercel-preflight.mjs && pnpm build` (checked in via apps/web/vercel.json).
- Output directory: Next.js default; do not override it with a static-export folder.
- Environment: server-only `API_INTERNAL_URL=https://<deployed-api-hostname>` in the relevant deployment environment.
- Do not put API/storage/database credentials in NEXT_PUBLIC variables.

The preflight rejects localhost, IP addresses, credentials embedded in URLs, insecure HTTP, and URL paths. It validates configuration only, not live readiness. The API proxy allows up to 120 seconds for free-backend cold starts.

## Free backend dependencies still needed

Vercel deploys the existing Next.js website. The current FastAPI/FFmpeg backend, database, worker and storage are not automatically created by deploying this folder.

The proposed free test stack is Render Free for API, Supabase Free for PostGIS and private object storage, and Upstash Redis Free for production rate limiting. Account provisioning, compatibility, quotas and end-to-end acceptance remain outstanding. Hosted projects must not point to this laptop.

Before a working tester rollout:

- Add/validate a Supabase S3-compatible endpoint in the media adapter; current S3 client defaults to AWS.
- Use direct presigned browser uploads. Vercel Functions have a 4.5 MB payload limit, so do not route large photo/video bytes through the Next.js API proxy. Check authorized media downloads too.
- Adapt the persistent outbox worker for the free host lifecycle. A sleeping backend cannot promise timely reminders or continuous processing. No bypass of provider idle rules.
- Run migrations, approve/import the civic datasets, create a moderator account, configure strong secrets and disable demo identities.
- Set API `CQ_ORIGIN` to the actual stable Vercel HTTPS hostname; update Google's exact callback URL if Google sign-in is included.
- Verify cookies, CSRF, direct uploads/CORS, media privacy, reports, processing, search and moderation from the hosted frontend.
- Check storage/bandwidth quotas and backup/export procedure; use only free plans and no paid provider features.

Do not advertise a successful frontend build alone as a working V1 deployment.

## Sources checked 3 October 2026

- https://vercel.com/docs/frameworks/full-stack/nextjs
- https://vercel.com/docs/plans/hobby
- https://vercel.com/docs/functions/limitations

## Local validation

3 October: six preflight cases passed (missing URL, HTTP localhost, HTTPS localhost, IP address, path rejected; HTTPS hostname accepted). An isolated Next.js 16.3.5 webpack production build and its TypeScript pass completed using the installed runtime dependencies. This does not certify a fresh frozen install on Vercel, provider connectivity, or a live deployment.
