# V1 continuation validation — 19 September 2026

## Completed acceptance items

- Comment abuse and removal now passes as a complete multi-session browser journey: a registered citizen publishes factual context, an independent guest reports it, a moderator removes it, and the public projection no longer returns it.
- The browser test now waits for and validates the comment POST response. Its fixture uses a non-PII identifier; the earlier decimal timestamp was correctly rejected by the application's phone-number protection and had produced a false-positive UI assertion.
- Explore stores its list/map mode, filters, map viewport and scroll position before opening a report or area sheet.
- Sheet selection is encoded in browser history. Returning from a full report restores the report sheet, filtered list and saved scroll position; closing the sheet removes the hash without losing Explore state.
- Map focus uses `preventScroll`, and the map region is keyboard-focusable.
- Place capture keeps unfinished photo evidence in private browser IndexedDB for at most 24 hours and restores it after reload. Successful submission or explicit removal clears it.
- Upload retries preserve the draft and idempotency keys. Lost completion responses reuse the same media; expired PUT or completion authorization obtains a new scoped authorization and re-uploads once.
- Place capture rejects files over 20 MB before requesting authorization. A generated 4032×3024 HEIC decodes through the backend and produces a metadata-free JPEG derivative capped at 1600 pixels.
- Migration 0015 installs the V1 category catalog in non-demo environments. Capture exposes exactly the six locked Place categories. The legacy `overflowing_bin` subtype remains readable for existing reports but is no longer a seventh top-level capture choice; `open_drain` now resolves to the `drainage` family.
- A dated ownership snapshot installs 48 reviewed rules: waste and water for every BMC ward. The importer requires all 24 wards, is idempotent, and refuses a conflicting active reviewed rule. Roads, drainage, lighting and Other intentionally remain unassigned.
- Civic Catch photo/video safety now fails closed. Videos generate a private three-frame contact sheet for provider or moderator review; uncertain media creates one audited queue case. The mobile flow preserves an upload/processing retry in the open tab, supports moderator publish/restrict decisions, and lets an author remove public journal entries.
- Civic Action history now records and displays join, check-in and review timestamps. The mobile admin panel presents private before/after proof and supports verification, rejection, manual check-in and compensating reversal.
- The rebuild command generated 50 stored leaderboard projections: Mumbai plus 24 BMC wards, for current month and all time. The mobile selector passed in desktop Chrome and Pixel 7 emulation; stored entries are filtered again against current public-profile eligibility at delivery.
- A generated Civic Card passed file-based Web Share, WhatsApp-link, copy-link and browser-download checks in desktop Chrome and Pixel 7 emulation. The UI handles a revoked image response, while backend acceptance rechecks all six card kinds against current profile, ward, Action or resolution eligibility.
- The scheduled reminder task creates deduplicated 24-hour and 2-hour Action inbox events only for opted-in active participants. EventBridge configuration runs it hourly when schedules are enabled. The manifest serves 192/512 PNG icons and a 180px Apple icon; browser checks confirm shell-only caching and a clear inbox fallback when push is unavailable.
- The daily retention job now covers closed Place/Catch reports, resolution proof and reviewed Action proof. Acceptance verifies private originals and video safety samples are purged after 30 days while eligible public derivatives remain. The live local run found no currently due originals.

## Evidence

- Full Playwright run with trace recording disabled because of limited disk: **30 passed** in desktop Chrome and Pixel 7 emulation before the upload additions. The expanded capture/shell suite then passed **12/12**, so all **34 current cases** have passing evidence.
- Geography suite: **10 passed**, including cluster zoom and report drill-down restoration in both browser projects.
- Comment moderation journey: **2 passed**, one per browser project.
- Backend/PostGIS suite: **51 passed**. Upload recovery unit suite: **3 passed**. Focused Civic Catch tests: **4 passed**, including private three-frame video evidence and retry-safe completion.
- Civic Action join → geofenced check-in → before/after upload → approval → 120-XP release → reversal passed in desktop Chrome and Pixel 7 emulation.
- Web TypeScript check passed from the prepared native runtime.
- Native web, API, PostGIS and worker services are reachable through `http://localhost:3000`.

Trace recording remains enabled in the repository configuration for normal failure diagnosis. It was disabled only for the complete validation command because the machine currently has approximately 3.5 GB free and had already produced a truncated trace during an otherwise passing teardown.
