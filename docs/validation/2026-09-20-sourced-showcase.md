# Sourced Mumbai showcase and accountability validation — 20 September 2026

## Installed local showcase

Ten idempotent reports use bundled Wikimedia Commons derivatives. Each manifest entry records its source page, creator, capture date, license, byte checksum and location precision. Report detail shows a compact creator/year/license/source credit instead of a large showcase notice. The citizen-facing names are fictional showcase profiles. The records remain unverified and have no XP or official complaint IDs. Generated synthetic reports remain private so the local public feed contains exactly these ten sourced examples.

| CivicQuest report | Contextual location | Ward | Operational owner | MLA | MP |
|---|---|---|---|---|---|
| CQ-MUM-001661 | Byculla Station East | E Ward | E Ward Solid Waste Management section | Manoj Pandurang Jamsutkar | Arvind Ganpat Sawant |
| CQ-MUM-001662 | Versova Jetty | K/W Ward | K/W Ward Solid Waste Management section | Haroon Khan | Ravindra Dattaram Waikar |
| CQ-MUM-001663 | Paspoli and Moraji Nagar, Powai | S Ward | S Ward Solid Waste Management section | Ashok Dharmaraj Patil | Sanjay Dina Patil |
| CQ-MUM-001900 | Mahim Beach | G/N Ward | G/N Ward Solid Waste Management section | Mahesh Baliram Sawant | Anil Yeshwant Desai |
| CQ-MUM-001901 | Oshiwara River | P/S Ward | P/S Ward Solid Waste Management section | Vidya Thakur | Ravindra Dattaram Waikar |
| CQ-MUM-001902 | Dharavi railway corridor | H/E Ward | H/E Ward Solid Waste Management section | Adv. Ashish Shelar | Varsha Eknath Gaikwad |
| CQ-MUM-001903 | Bandra station surroundings | H/E Ward | H/E Ward Solid Waste Management section | Adv. Ashish Shelar | Varsha Eknath Gaikwad |
| CQ-MUM-001904 | Bandra station surroundings | H/E Ward | H/E Ward Solid Waste Management section | Adv. Ashish Shelar | Varsha Eknath Gaikwad |
| CQ-MUM-001905 | Bandra station surroundings | H/E Ward | H/E Ward Solid Waste Management section | Adv. Ashish Shelar | Varsha Eknath Gaikwad |
| CQ-MUM-001906 | Wadala West waterfront | F/N Ward | F/N Ward Solid Waste Management section | Kalidas Nilkanth Kolambkar | Anil Yeshwant Desai |

Every lookup returned reviewed, nonsynthetic geometry, one category-specific BMC owner, one current MLA and one current MP. All six representative portraits returned nonzero decoded dimensions in mobile Chrome. The Versova marker is explicitly approximate and placed slightly inland because the reviewed Parliamentary boundary does not cover the first coastal contextual point.

## Source handling

- Maharashtra CEO/ECI elected-candidate Gazette remains the officeholder source for MLAs. PRS 15th Assembly data supplies separately tracked MLA portrait URLs.
- Digital Sansad remains the current-member and portrait source for MPs.
- Digital Sansad portraits set a same-site resource policy, so browsers cannot embed them directly. `/api/v1/representatives/{id}/photo` relays only HTTPS portrait URLs attached to reviewed records on the exact `sansad.in` or `prsindia.org` allowlist, rejects redirects and non-image content types, caps responses at 2 MB and sends `nosniff`.

## Evidence

- Alembic head upgraded through migration 0017 on the main and isolated test databases.
- Full backend/PostGIS suite: 53 passed.
- TypeScript: passed.
- Ruff on changed backend, migration and tests: passed.
- Manifest/checksum test: included in the 52-test suite.
- Mobile Chrome (393 × 852): compact source credit, E Ward owner, MLA and MP names all visible; MLA portrait decoded at 466 × 628 and MP portrait decoded at 156 × 201.
- Mobile Chrome continuation: feed contains 10 cards; the removed verbose showcase heading occurs 0 times; MLA row navigation opens the Byculla representative page with one active report; E Ward renders two compact operational-owner rows and two help-desk contacts with no nested officer cards.
- Running application: `http://localhost:3000`.

## Remaining limitation

These are archival product demonstrations, not current field observations. A live civic report still requires a new citizen submission and current evidence. Physical-phone and live-provider release gates remain pending.
