# CivicQuest V1 release checklist

## Local release candidate

- [x] Compose starts PostGIS, migrations, seed, Redis, ElasticMQ, API, worker and production web.
- [x] API readiness reports PostGIS 3.6 and web returns HTTP 200.
- [x] Backend/PostGIS/Moto suite passes 69 tests and Python lint passes.
- [x] Automated Chromium/mobile Chromium/mobile WebKit journeys pass.
- [x] ElasticMQ restores an unconsumed message after restart.
- [x] A queued outbox event completes once and records its receipt.
- [x] API, web, database and queue images have zero fixed HIGH/CRITICAL findings under the recorded Trivy policy.
- [x] Real MP4/WebM processing and authenticated write-load drills pass.
- [x] Local backup/restore and projection rebuild pass.

Evidence: [container/queue/storage gate](validation/2026-09-25-container-queue-storage.md), [security acceptance](validation/2026-09-25-security-acceptance.md), [video load](validation/2026-09-25-video-processing-load.md), and [authenticated write load](validation/2026-09-24-authenticated-write-load.md).

## Required before public launch

- [ ] Complete physical Android Chrome and iPhone Safari camera, video, permissions, install and share acceptance.
- [ ] Supply operator-owned Google OAuth credentials and pass live new-account, existing-account and merge journeys.
- [ ] Approve the AWS account, domain, budget, secrets and staging environment; validate IAM, CDN, RDS restore and push delivery there.
- [ ] Approve redistributable BMC/administrative datasets and enable reviewed reference/retention schedules.
- [ ] Approve moderation, appeals, incident response, retention, minors, sensitive-location, removal and AI-processing policies.
- [ ] Record final image digests, database migration revision, Terraform plan and rollback owner.

Do not label mocked Google, Moto, ElasticMQ, local filesystem, synthetic reports or archival photographs as live-provider validation.

