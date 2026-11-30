# Focused security acceptance — 25 September 2026

## Scope

The focused suite exercised the real FastAPI authorization and media services against an isolated migrated PostgreSQL/PostGIS database. It used separate guest, registered citizen and moderator sessions and a private temporary media root.

The checks cover:

- missing CSRF tokens and foreign browser origins on mutations;
- report, upload, original-media and moderation IDOR boundaries;
- declared upload type, authorized size, corrupt image and completed-token reuse rejection;
- private-original access and public-derivative revocation after restriction;
- citizen attempts to call moderator and administrator routes;
- user-bound, single-use Civic Action check-in challenges;
- Google OAuth state binding, single use, PKCE, verified-claim handling and session rotation;
- safe OAuth cancellation, replay, expired-session and provider-failure redirects.

## Result

The five focused security cases passed. The wider journey and real-video group passed 28 tests, and the complete backend/PostGIS suite passed **67 tests** with no failures. Changed Python files pass Ruff.

The test fixtures do not call Google. The verified ID token and provider keys are controlled mocks, so live Google consent and merge acceptance remain a separate credential-dependent gate.

## Defects fixed

- Local PUT uploads now require the HTTP `Content-Type` to match the scoped upload authorization before bytes are stored. Decoded image/video contents are still checked separately during completion.
- OAuth state is bound to the initiating session and consumed before cancellation or provider exchange, preventing replay. A successful link revokes the prior guest session and issues a new session/CSRF pair.
- Concurrent absolute-state report follows use PostgreSQL conflict handling so request retries do not surface primary-key races.

## Reproduction

```sh
export CQ_TEST_DATABASE_URL='postgresql+psycopg://civicquest@127.0.0.1:55434/civicquest_test'
export PYTHONPATH=apps/api
"$HOME/Library/Caches/CivicQuest/api-env/bin/python" -m pytest -q tests/backend/test_security.py
"$HOME/Library/Caches/CivicQuest/api-env/bin/python" -m pytest -q
```

Physical Android Chrome and iPhone Safari security/camera behavior remains in the physical-device release gate.
