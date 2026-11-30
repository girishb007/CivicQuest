# Small public pilot hosting

> Superseded for the current rollout: the user requires $0 hosting and selected Vercel. See [Vercel beta preparation](VERCEL_BETA.md). The paid Render recommendation below is historical.

Recommendation: Render for the first invited users, using its provided HTTPS hostname. A purchased domain is optional. This is a deployment recommendation; nothing has been published or provisioned.

GitHub Pages serves static HTML/CSS/JavaScript. CivicQuest currently requires Next.js server routes, FastAPI, PostGIS, a worker and persistent media. Pages alone cannot host this application. The repository can stay on GitHub and connect to Render for deployments.

## Proposed topology

- Public Next.js web service; same-origin `/api` proxy to a private FastAPI service.
- FastAPI container with FFmpeg, plus a background worker from the same image.
- Managed PostgreSQL with PostGIS.
- Redis-compatible Render Key Value: production rate limiting currently requires it and fails closed when unavailable.
- Database outbox queue mode for the small pilot, avoiding SQS.
- Private shared object storage for original and derivative media.

Important existing dependency: production settings require `storage=s3`; the media adapter currently creates an AWS S3 client without an explicit alternative endpoint. To be completely AWS-free, add and validate an S3-compatible storage endpoint (for example R2) or a different storage adapter, including browser uploads, authorization, CORS, private media and worker processing. A Render disk is not a drop-in shared media solution: API and worker must access the same objects. Do not bypass production guards or run public services in demo mode.

## Before inviting users

- Prepare Render configuration and service connectivity; production origin, strong secret and exact Google callback.
- Adapt and validate storage if avoiding AWS entirely.
- Run migrations and import only approved data, not the local demo seed.
- Configure live providers or keep dependent functionality explicitly disabled.
- Pass deployment smoke tests, physical-phone reporting/upload checks, backup/restore, and moderator acceptance.
- Use a small invited cohort and confirm moderation/support ownership. Few users do not remove public-data/privacy requirements.

A reliable pilot is unlikely to be completely free with the current architecture. Render free web services sleep after inactivity, have ephemeral local files, and free Postgres expires after 30 days; background workers are not available as free instances. Use paid persistent services for real reports. A cost estimate should follow the selected service sizes and storage limits rather than assume a free static-hosting budget.

Sources checked 27 September 2026:
- [GitHub Pages: static hosting](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
- [Render web services and provided hostname](https://render.com/docs/web-services)
- [Render service types](https://render.com/docs/service-types)
- [Render Postgres and PostGIS](https://render.com/docs/postgresql)
- [Render free-tier limits](https://render.com/docs/free)
- [Render persistent disks](https://render.com/docs/disks)
