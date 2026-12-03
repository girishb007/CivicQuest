# CivicQuest

> Level up your city.

CivicQuest is an open-source, mobile-first civic participation platform for India. It turns civic discovery, reporting, verification, and community action into a measurable experience with Civic XP, profiles, quests, and impact sharing.

The repository now contains a locally runnable V1 release candidate: a Next.js mobile PWA, FastAPI API/worker, PostgreSQL/PostGIS, Redis, persistent ElasticMQ, media processing, tests and AWS deployment configuration.

## Product vision

CivicQuest is inspired by location-based exploration games, but its goal is real-world civic improvement:

```text
Discover -> Report or act -> Build attention -> Identify responsibility -> Verify change -> Earn Civic XP
```

The concept has three participation areas:

- **Places**: infrastructure and public-space issues such as garbage, potholes, water leaks, and broken streetlights.
- **Civic Catches**: reports about civic-behavior violations, handled with verification, moderation, privacy, and due-process safeguards.
- **Civic Actions**: positive offline activities such as cleanups, restoration drives, and NGO-led community work.

The guiding principle is: **reporting matters, fixing matters more**.

## System architecture

CivicQuest is deployed as a **modular monolith**: one Next.js web application and one FastAPI application, with a separate worker for asynchronous jobs. The domain boxes below are modules, not independently deployed microservices. The diagram shows the current application boundaries and the local/cloud adapter choices.

```mermaid
flowchart TB
    CITIZEN["Citizen / guest<br/>mobile browser"]
    STAFF["Moderator / administrator<br/>browser"]

    subgraph EXPERIENCE["Experience layer"]
        WEB["Next.js · React · TypeScript<br/>responsive web / PWA"]
    end

    subgraph APP["Application layer · FastAPI modular monolith"]
        IDENTITY["Identity<br/>guest sessions · provider adapter"]
        REPORTS["Civic reports<br/>drafts · evidence · status"]
        GEO["Geospatial & accountability<br/>maps · wards · ownership"]
        DISCOVERY["Discovery & engagement<br/>feeds · hotspots · community"]
        TRUST["Trust & safety<br/>moderation · verification · appeals"]
        PROGRESS["Participation<br/>Civic XP · quests · civic actions"]
        MEDIA["Media<br/>upload authorization · safe derivatives"]
    end

    subgraph ASYNC["Asynchronous processing"]
        QUEUE["Durable job queue<br/>ElasticMQ locally · SQS in cloud"]
        WORKER["Python background worker<br/>media · classification · notifications"]
    end

    subgraph DATA["Persistence & state"]
        POSTGIS[("PostgreSQL + PostGIS<br/>system of record")]
        REDIS[("Redis<br/>cache · rate limits · ephemeral state")]
        OBJECTS[("Media storage adapter<br/>local filesystem · S3")]
    end

    subgraph PROVIDERS["Optional provider integrations"]
        OAUTH["Google OAuth"]
        MAPS["Map / geocoding provider"]
        AI["Bedrock / AI provider"]
        PUSH["Web Push · VAPID"]
    end

    CITIZEN --> WEB
    STAFF --> WEB
    WEB <-->|"HTTPS / JSON"| API["FastAPI API"]
    API --> IDENTITY
    API --> REPORTS
    API --> GEO
    API --> DISCOVERY
    API --> TRUST
    API --> PROGRESS
    API --> MEDIA

    IDENTITY --> POSTGIS
    REPORTS --> POSTGIS
    GEO --> POSTGIS
    DISCOVERY --> POSTGIS
    TRUST --> POSTGIS
    PROGRESS --> POSTGIS
    MEDIA --> OBJECTS
    API --> REDIS
    GEO --> MAPS
    IDENTITY -. "when configured" .-> OAUTH

    REPORTS --> QUEUE
    TRUST --> QUEUE
    PROGRESS --> QUEUE
    QUEUE --> WORKER
    WORKER --> POSTGIS
    WORKER --> OBJECTS
    WORKER -. "when configured" .-> AI
    WORKER -. "when configured" .-> PUSH
```

In the local Compose stack, the queue is persistent ElasticMQ and uploaded media uses the local filesystem. Cloud deployments can use Amazon SQS and S3 through the same provider boundaries. Google sign-in, map services, AI assistance, and push delivery require operator credentials and are not assumed to be active in a local run.

## Mobile UI flow

The report-capture screen below shows the mobile-first evidence and location step. The [screenshots directory](screenshots%20/) contains additional screens from the reporting, map, and accountability journeys.

![CivicQuest mobile report-capture screen](screenshots%20/report%20garbage%20page.png)

## Run locally

```sh
cp .env.example .env
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). Local Compose uses synthetic fixtures and local adapters. Google, MapTiler, Bedrock, push delivery and AWS require operator-owned credentials and separate live validation.

## Current status

The full local stack, migrations, seed, worker delivery, queue persistence, media processing, backup/restore, container scans and automated backend/browser journeys have passed. Physical Android/iPhone acceptance, live Google OAuth, reviewed cloud deployment and dataset-policy approval remain launch gates. See [remaining work](docs/REMAINING_WORK.md) and the [release checklist](docs/RELEASE_CHECKLIST.md).

- Product vision hub: [CivicQuest Product Vision Hub](https://girishbisane8668.atlassian.net/wiki/spaces/~635304b6fc0cc7a600add921/pages/393217/CivicQuest+Product+Vision+Hub)
- Product vision slides: [CivicQuest Product Vision PDF](CivicQuest_Product_Vision.pdf)
- Figma concept: [CivicQuest - Mumbai Product Vision](https://www.figma.com/design/43BWAaDcCrxYLYROLAdOvM/CivicQuest-%E2%80%94-Mumbai-Product-Vision?node-id=1-2&p=f&t=WLBnPNu84pLUJdcw-0)
- Figma - https://www.figma.com/design/43BWAaDcCrxYLYROLAdOvM/CivicQuest-%E2%80%94-Mumbai-Product-Vision?node-id=33-2&t=SieNNs8eF0lY2Xco-0
- Target pilot geography: Mumbai, India
- Intended platform: mobile-first
- Planned reward model: Civic XP, not cash or coupons in the initial concept

## Repository map

| Path | Purpose |
| --- | --- |
| `CivicQuest_Project_Vision.md` | Product brief, user journeys, feature ideas, data model, and open decisions |
| `docs/CONTRIBUTOR_GUIDE.md` | Local setup, architecture rules and validation |
| `docs/MODERATOR_GUIDE.md` | Evidence, escalation, resolution and appeal review |
| `docs/ADMIN_GUIDE.md` | Actions, accountability data, groups and operations |
| `docs/RELEASE_CHECKLIST.md` | Passed local gates and remaining launch prerequisites |
| `SECURITY.md` | How to report security, privacy, or abuse concerns |
| `.github/` | Issue forms and pull request guidance |

Implementation status and operating instructions live under `docs/`.

## Contributing

Contributions are welcome, including product critique, UX research, civic taxonomy, safety review, documentation, design, engineering, and local-government context.

Before proposing implementation work, please read the vision and review the open product and safety decisions in it. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and use an issue to discuss substantial changes before opening a pull request.

## Safety and responsible design

CivicQuest must never turn an unverified allegation into public punishment. Identity exposure, face visibility, evidence retention, moderation, appeals, reporting, and authority escalation require explicit product, legal, and safety decisions before launch.

The project should prioritize reporting civic issues and positive civic action, protect bystanders and vulnerable people, minimize personal data, and provide fair review for disputed reports. See [SECURITY.md](SECURITY.md) for the scope of security and privacy concerns.

## License

CivicQuest is released under the [MIT License](LICENSE). Contributions are accepted under the same license.
