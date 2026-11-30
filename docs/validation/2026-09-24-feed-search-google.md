# Feed, locality search and Google-linking validation — 24 September 2026

## Delivered behavior

- Feed status controls remain All, Active and Resolved. A compact dropdown at the right edge selects 15, 50 or 100 km and can switch the origin from Mumbai centre to the browser's current location.
- Distance filtering runs in PostGIS through `ST_DWithin`; the API requires latitude, longitude and one of the three supported ranges together.
- Explore search autocompletes after two characters and ranks exact and prefix matches before loose substring matches. The reviewed Mumbai index consists of 230 India Post points plus current ward and constituency names.
- A small reviewed OpenStreetMap snapshot adds the requested Dombivli East and Dombivli West examples. These are outside BMC jurisdiction, so selection zooms the map but displays an explicit outside-coverage explanation and never invents a BMC ward or operational owner.
- Selecting any search result switches from List to Map, persists the chosen centre/zoom, and restores that viewport after reload.
- Google linking remains visible. The OAuth flow is session-bound, PKCE-protected and single-use, and returns cancellation, expired/replayed state, incomplete response, provider outage and unverified-email outcomes to Profile with safe retry copy.
- The local launcher now selects a working Node 20+ binary and compares synchronized web-file contents. This prevents a broken Homebrew Node shim or stale same-size iCloud copy from taking down the local web process.

## Evidence

- Full backend/PostGIS suite: **59 passed**.
- Focused mobile browser run: **10 passed** across mobile Chrome and mobile WebKit.
  - compact Feed range menu and report attention actions;
  - Google action visibility and missing-credential guidance;
  - partial `dom` autocomplete, Dombivli East/West selection, map zoom, coverage copy and reload restoration;
  - Google callback result messaging and URL cleanup.
- Runtime TypeScript: passed with no errors.
- Ruff on the changed Python paths: passed.
- Native backup drill: checksum-verified restore matched **49 reports, 726 users and 90 XP events**; leaderboard/progress rebuild completed.
- Live local readiness: PostgreSQL/PostGIS, API, worker and web are running; `GET /health/ready` returns PostGIS readiness and Feed returns HTTP 200.

## Source checks and limits

The two Dombivli points are OpenStreetMap suburb nodes `2629924560` and `2629924561`, retained with direct source URLs and ODbL attribution. The supplement is intentionally described as small; it does not claim to be a complete MMR locality gazetteer. Production autocomplete can add MapTiler results when an operator key is supplied, and every provider result is checked against the Greater Mumbai coverage polygon before BMC context is shown.

Real Google consent remains an external acceptance item. It requires an operator-owned Google Web OAuth client with `http://localhost:3000/api/v1/auth/google/callback` registered, plus test users when the consent screen is in Testing. No Google secret is stored in the repository.

The full Compose/ElasticMQ/Moto/image-scan gate, authenticated write/video load, physical Android Chrome and iPhone Safari checks, AWS schedules and BMC redistribution approval remain open in `docs/REMAINING_WORK.md`.
