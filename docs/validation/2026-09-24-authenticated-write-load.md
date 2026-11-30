# Authenticated write-load acceptance — 24 September 2026 (rerun 25 September)

## Scope

This bounded local drill exercised the real FastAPI service and PostgreSQL/PostGIS database through registered sessions and valid CSRF tokens. Twelve concurrent citizens each sent two identical requests for four absolute-state mutations:

- “I’ve Seen This”
- upvote
- follow this issue
- profile portrait selection

The script creates one temporary public Place report, twelve temporary registered citizens and their sessions. It validates the database before removing the operational fixtures in a `finally` block. CivicQuest’s append-only private audit events remain as acceptance evidence; they contain only temporary UUIDs and action names. The ten public showcase reports are not modified.

## Invocation

With the native API and PostGIS stack running:

```sh
export CQ_LOAD_DATABASE_URL='postgresql+psycopg://civicquest@127.0.0.1:55434/civicquest'
"$HOME/Library/Caches/CivicQuest/api-env/bin/python" \
  scripts/ops/load_authenticated_writes.py --users 12 --duplicates 2
```

The guardrails allow only a loopback API and loopback `civicquest` or `civicquest_write_load` database. The workload is capped at 25 users and four duplicate requests per user.

## Result

The post-security-change rerun issued 96 authenticated, CSRF-protected writes in 1.35 seconds with zero HTTP failures.

| Mutation | Requests | p50 | p95 | Maximum | Errors |
|---|---:|---:|---:|---:|---:|
| Seen | 24 | 108.46 ms | 129.79 ms | 131.23 ms | 0 |
| Vote | 24 | 85.28 ms | 105.91 ms | 107.97 ms | 0 |
| Follow | 24 | 109.44 ms | 124.45 ms | 125.38 ms | 0 |
| Portrait | 24 | 77.42 ms | 90.87 ms | 92.73 ms | 0 |

Database checks passed:

- exactly twelve Seen confirmations, votes and follows existed despite twenty-four requests for each mutation;
- all twelve absolute profile updates converged on the selected portrait;
- the twelve citizens created exactly one escalation case at the ten-Seen threshold;
- the attention and profile mutations created zero XP events;
- the temporary report, citizens and sessions were fully removed after measurement;
- the public feed still contained exactly ten reports after cleanup.

The machine-readable result is [authenticated-write-load.json](authenticated-write-load.json).

## Defect found and fixed

The first run found five HTTP 409 responses among twenty-four concurrent follow requests. Both requests could observe no existing follow row and then race on the composite primary key. The endpoint now uses PostgreSQL `INSERT ... ON CONFLICT DO NOTHING`, while retaining the linked-account alias check. The unchanged workload then completed with all twenty-four follow requests returning HTTP 200 and one row per citizen.
