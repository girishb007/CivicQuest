# CivicQuest administrator guide

Administrators can use `/admin` for the moderator queues plus Civic Actions, ward goals, operational ownership, officers and Community Groups. Local demo identities are synthetic and must remain disabled outside local/test mode.

## Civic Actions

Create events with accurate time, capacity and coordinates. Edit or cancel before completion when facts change. Check-in requires joined status, event timing, a one-time challenge, distance within 100 metres and reported accuracy within 50 metres. Use manual check-in only as an audited exception. Approve before/after proof once; invalidation creates a compensating reward entry.

## Accountability data

Import administrative wards separately from Assembly and Parliamentary constituencies. For every officer, authority and ownership rule, retain its source URL, effective dates and review date. Allow overlapping electoral context. Leave unsupported categories as “Owner not confirmed.” Expire superseded records instead of deleting their history.

## Community Groups and ward goals

Publish only reviewed groups with coverage, provenance, last-verified date and external contact links. CivicQuest V1 does not create in-app group membership or DMs. Ward goals count eligible verified outcomes once and reverse invalidated outcomes.

## Operations

Use `/api/v1/admin/jobs` to inspect failed jobs and `civicquest retry-jobs` for an audited bulk retry. Use `civicquest rebuild` for rebuildable projections and `civicquest retention` for due private-original cleanup. Follow [OPERATIONS.md](OPERATIONS.md) for backup, restore, reference refresh, deployment and rollback.

