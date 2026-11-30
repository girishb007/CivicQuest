# Container, queue and storage acceptance — 25 September 2026

## Result

The clean local container gate passed. `docker compose up -d --no-build --force-recreate` started PostGIS, Redis and ElasticMQ; migrations and seed exited 0; API and database health checks passed; worker and production Next.js remained running; `http://localhost:3000` returned HTTP 200.

The first disk-starved database image contained a truncated PostGIS library. It was rejected by the seed query, rebuilt without cache and verified as a nonempty 1,313,192-byte shared library before acceptance. The rebuilt database reports PostGIS 3.6.

ElasticMQ configuration is copied into its image rather than mounted from the cloud-backed workspace. A dedicated test queue retained marker `8460322c-8c95-4f29-b2cc-568064e2b4b2` across container stop/start, returned the exact body and was deleted. A real `hotspots` outbox event `4cd7cf85-1509-401e-859c-eeb9a6ad331e` completed with zero retries and a receipt.

Moto S3/SQS adapter tests passed as part of the 69-test backend/PostGIS suite. The S3 test checks private-original/public-derivative separation, content types and deletion; the SQS test checks send, receive and delete.

Trivy 0.74.0 scanned the API, web, database and queue images for fixed HIGH and CRITICAL vulnerabilities. All four recorded zero HIGH and zero CRITICAL results after runtime npm removal, current Go-built `gosu`, and Alpine package upgrades. Exact image IDs and policy are in [container-scan-summary.json](container-scan-summary.json).

This is local/emulated evidence. It is not AWS IAM, S3, SQS, CloudFront, RDS restore or live-provider validation.

