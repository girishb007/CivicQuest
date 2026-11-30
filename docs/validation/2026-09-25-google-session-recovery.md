# Google link session recovery validation — 2026-09-25

## Problem

The Profile screen could retain the readable `cq_csrf` cookie after the HttpOnly
`cq_session` cookie had expired or been removed. The web client treated the CSRF
cookie as proof of a session, so `POST /api/v1/auth/link/google` returned
`SESSION_REQUIRED` and the UI displayed “Start a guest session to continue.”

## Fix

The shared API client now recognizes a `401` response whose structured error code
is `SESSION_REQUIRED`, creates a fresh guest session, and retries the original
request once. The retry is limited to this pre-authentication failure and does not
apply to unrelated authorization errors.

## Browser regression

A Chrome-for-Testing CDP run opened `/profile`, deleted only `cq_session` while
leaving `cq_csrf`, then clicked **Connect Google**. Observed results:

- `POST /api/v1/auth/link/google`: `200`
- a new guest session was created and `/api/v1/me` recovered from `401` to `200`
- the browser reached `accounts.google.com`
- OAuth client ID and callback URI matched the configured web client
- OAuth state and nonce were present
- PKCE used `S256`
- the stale-session toast did not appear

## Deployment checks

- `GET http://localhost:3000/profile`: `200`
- API public configuration reports Google enabled with callback
  `http://localhost:3000/api/v1/auth/google/callback`
- rebuilt `civicquest-web:latest` image:
  `sha256:9dbb7f75fc7348a2cbb631276feb567b5501f397b0887bdf48ca2c86b2efbd36`
- Trivy 0.74.0 (`HIGH,CRITICAL`, ignoring unfixed): `HIGH=0`, `CRITICAL=0`

The live Google consent, callback, new-account link, existing-account link, and
account-merge checks still require a user to complete Google authentication in
the browser.
