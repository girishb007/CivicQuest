# Civic Catch video-processing load acceptance — 25 September 2026

## Scope

This bounded local drill ran through the real HTTP API, an isolated migrated PostgreSQL/PostGIS database, native FFmpeg/FFprobe and a private temporary media root. All inputs were generated color-pattern videos; no person or real civic event was recorded.

Four linked citizens' capture workflows were exercised with at most two concurrent workflows. The inputs alternated between two-second MP4 and WebM video. Each workflow covered capture-session creation, scoped authorization, upload, completion, repeated completion and Catch finalization.

Two negative workflows supplied an MP4 while declaring WebM and a 16-second MP4. The runner is capped at six workflows and concurrency three, refuses non-loopback services or a database whose name does not contain `video_load`, removes mutable fixtures/media, retains immutable audit receipts, and expects the disposable database to be dropped afterward.

## Result

| Check | Result |
|---|---:|
| Valid workflows processed | 4 / 4 |
| Maximum concurrent workflows | 2 |
| MIME mismatch rejected | 1 / 1 |
| Over-15-second video rejected | 1 / 1 |
| Stable repeat completions | 4 / 4 |
| H.264/YUV420P public derivatives | 4 / 4 |
| Poster derivatives | 4 / 4 |
| Private three-frame safety sheets | 4 / 4 |
| Feed/Explore/profile discovery leaks | 0 |
| XP events | 0 |

The full four-workflow wall time was **1.25 seconds**. End-to-end workflow latency was 259.92 ms minimum, 316.08 ms median, 316.08 ms p95 and 316.36 ms maximum on this machine. The total safe-derivative output was 86,778 bytes.

The machine-readable result is [video-processing-load.json](video-processing-load.json).

## Defects fixed

- Video completion now rejects a selected MIME type that disagrees with the MP4/WebM container signature.
- Repeating completion for already processed video returns the existing immutable result instead of failing or generating another derivative.
- Video safety input now uses a private three-frame contact sheet sampled across the clip. The public MP4 and poster remain separate derivatives.
- The load runner respects CivicQuest's append-only audit trigger and drops its disposable database after evidence is collected.

## Limits

This proves the bounded local native pipeline. It is not physical-phone, production concurrency, live Bedrock, S3, SQS or AWS evidence. Android Chrome/iPhone Safari `MediaRecorder` formats, mobile interruption behavior and device upload duration remain in the physical-device gate.
