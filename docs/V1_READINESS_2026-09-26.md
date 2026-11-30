# V1 readiness and rollout checklist — 26 September 2026

Verdict: a locally runnable release candidate, not yet a public-launch-approved V1.

This reconciles the active 25 September three-phase plan in REMAINING_WORK.md with RELEASE_CHECKLIST.md, the implementation and validation records. Earlier September inventories are historical: their old pending items and test counts must not override newer evidence. Completed below means implemented with recorded local evidence, not live production acceptance. The full backend/browser suite was not rerun for this audit.

## Done against the plan

- [x] Foundation: Next.js PWA, FastAPI/worker, PostGIS, migrations, queue/outbox, storage adapters, CI and infrastructure configuration.
- [x] Explore: map/list, clusters, category/status filters, search, viewport restoration and report/ward previews.
- [x] Reporting: photo/location/severity, human report codes, durable upload recovery, private originals/public derivatives and report lifecycle.
- [x] Mumbai accountability: 24 wards, 36 Assembly and six Parliamentary constituencies; representative and source context; 230 postal points across 89 pincodes.
- [x] Reviewed ownership rules for waste/water; uncertain asset owners remain explicitly unconfirmed.
- [x] Trust: Seen, comments, follow, escalation records, moderation, resolution, appeals and reward reversals.
- [x] Civic Catches: live photo/video pipeline, fail-closed safety, moderator review and zero-XP isolation.
- [x] Progress: XP ledger, levels, badges, quests, ward goals, profiles and scoped leaderboards.
- [x] Actions: administration, joining, check-in, proof, review and compensating reversal.
- [x] Sharing/PWA: eligible cards, share/copy/download, notification preferences, reminder jobs and offline shell.
- [x] Local operations: recorded 69 backend tests, browser journeys, security/write/video drills, backup/restore, queue persistence and container scans (25 September evidence).
- [x] Contributor, moderator, administrator and operations guides.

## Still required for public V1

- [ ] Physical Android Chrome and iPhone Safari: camera/video, permissions, install, sharing and interrupted uploads.
- [ ] Real Google consent and new-account/existing-account/merge journeys. Local credentials are configured and enabled; mocked tests are not live acceptance.
- [ ] Choose launch hostname, operator AWS account/region, budget and operational owner.
- [ ] Provision staging from reviewed Terraform; configure secrets, private networking, images and certificates. Validate real IAM, S3/SQS, CDN authorization and RDS restore.
- [ ] Validate the actual map provider, allowed origins, attribution, usage limits and failure behavior. MapTiler satellite needs an operator key; no key is currently configured.
- [ ] Validate real push/VAPID delivery if included; otherwise explicitly launch with the inbox fallback.
- [ ] Validate the live AI/media-safety provider if enabling dependent publication. Keep unavailable safety paths fail-closed or keep that feature disabled.
- [ ] Approve public redistribution/use of civic datasets and review current official records.
- [ ] Approve moderation, appeals, retention, removal, minors, sensitive-location, AI-processing and incident-response policies; assign responsible people.
- [ ] Run reference refresh and retention jobs manually in staging, then enable reviewed schedules and alerts.
- [ ] Reconcile the large existing uncommitted/untracked implementation into a reviewed release commit; exclude credentials, local runtimes and generated caches. Record image digests, migration revision, release tag, rollback owner and rollback procedure.
- [ ] Re-run release checks against that exact candidate, smoke-test staging, then run a limited Mumbai pilot before widening access.

Do not import local synthetic seed identities or present archival showcase photographs as new citizen complaints. Asset-specific ownership beyond the reviewed waste/water rules requires additional verified data, or must remain honestly unconfirmed.

## What must be obtained or configured?

| Item | Needed for V1? | Current position |
| --- | --- | --- |
| Domain | Recommended for a public branded launch; existing AWS design expects controlled hostnames | One domain is enough; app/staging/origin can be subdomains. No separate domain per service is needed. |
| HTTPS/DNS | Yes for a reliable public camera/location/PWA experience | Configure viewer and origin DNS/TLS. CloudFront certificate goes in us-east-1; ALB certificate in its region. |
| Hosting | Yes | Terraform exists; no deployed environment is certified by this audit. Frontend hosting alone is insufficient for API, worker, PostGIS, queues and media. |
| Google OAuth project | If Google linking ships | Local credentials enabled; configure exact production callback and pass live flows. |
| Map service | Yes, a reliable tile source | OpenFreeMap street vectors now work without an API key; MapTiler key enables satellite. Review public-use operating expectations. |
| Push keys | Only for browser push | Unconfigured locally; inbox fallback exists. |
| AI provider | If the corresponding safety/processing feature ships | Live integration acceptance remains open. |
| Support contact and moderators | Yes | Guides exist; people, contact and response coverage still need assignment. |
| App Store / Play Store account | No for the current web/PWA launch | Native app-store packaging would be separate scope. |
| Paid email/SMS service | Not inherently required for current guest + Google scope | Add only if email/SMS workflows are actually enabled. |

A temporary provider hostname can support an early preview without buying a domain. The current custom-domain AWS topology still needs controlled DNS/certificates or deliberate configuration changes. Domain registration alone does not deploy the application.

## Local startup verified today

Native runtime: http://localhost:3000, API 127.0.0.1:8001, PostGIS 127.0.0.1:55434, database-outbox worker. Web HTTP 200 and API readiness passed. Start/synchronize with `python3 scripts/dev/start-native.py`.

Docker/Colima was initially stopped. Colima started, but Compose encountered an existing web-container name conflict. Native services were used without deleting any containers or volumes. Only approximately 1.7 GB disk space was available; restore headroom before container rebuilds. Today's native run does not re-certify the full Compose stack.

## Map refresh

Follow-up: Street and 2D/3D controls were removed at the user’s request; only a compact Wards toggle remains. Search now ranks Mumbai first for `mum`, supports keyboard selection and exposes loading/error/empty states. TypeScript and six mobile Chromium/WebKit search checks pass. See [small pilot hosting](SMALL_PILOT_HOSTING.md) for the proposed alternative to AWS hosting. The implementation list below describes the initial refresh before this simplification.

Implemented in CityMap and mobile-v1.css:

- Crisp OpenFreeMap Positron vector basemap replaces the desaturated raster fallback.
- Floating Street / 3D / Wards controls; Satellite appears when a MapTiler key is configured.
- Optional 55-degree perspective and building extrusions at neighbourhood zooms where the source has buildings; this is not photorealistic Google 3D.
- Lighter ward shading, compass/reset orientation control, larger touch targets and clearer search/filter styling.
- Existing report sources, clustering, filters, geographic selection, preview callbacks and viewport contracts retained. Layers are recreated after basemap switches.
- Tile failures display a List-view fallback message; satellite has not been live-validated because credentials are absent.

NammaKasa reference: the repository's 12 September rendered walkthrough identifies MapLibre + CARTO/OSM, numbered clusters, severity colours and ward shading. Its live URL was reached during research, but fresh rendered comparison was unavailable in this session. The walkthrough is dated evidence, not a claim about today's exact implementation.

Recommendation: ship a clean street map by default; make satellite optional. Google photorealistic 3D would require a separate integration, billing, coverage and mobile-performance acceptance. It is not needed to deliver the civic workflows.

Sources checked:
- https://www.nammakasa.in/
- https://openfreemap.org/quick_start/
- https://maplibre.org/maplibre-gl-js/docs/examples/display-buildings-in-3d/
- https://docs.maptiler.com/cloud/api/maps/
- https://developers.google.com/maps/documentation/javascript/3d/overview
- https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-requirements.html

Validation for this change: TypeScript passed against the synchronized native web runtime. Four focused browser checks passed: cluster zoom/map-list round trip and report drill-down/back/filter/scroll restoration in both mobile Chromium and mobile WebKit. Native Safari visual review was inconclusive because its controlled window repeatedly stalled/changed; physical-device acceptance remains open. Web and API readiness returned 200/OK. Full release regression and live satellite-provider acceptance remain pending.
