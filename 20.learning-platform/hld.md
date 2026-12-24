# Learning Platform (LMS) — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design an online learning platform supporting course authoring, video/article lessons, paid enrollments, lesson progress tracking, and completion certificates.

## 2. Capacity Estimation
Assume **5M DAU**, **50M video/lesson progress heartbeats/day** (~600 avg / 3,000 peak QPS). Video bytes served via **CDN + HLS** (zero video traffic through Python API!).

## 3. High-Level Architecture
```mermaid
graph TD
    Client[React Video Player] -->|HLS Segments + Signed Cookies| CDN[CloudFront CDN]
    Client -->|REST API| GW[API Gateway]
    GW --> CourseSvc[Course & Enrollment Service]
    CourseSvc -->|ACID| DB[(PostgreSQL)]
    CourseSvc -->|Course Catalog Cache| Redis[(Redis)]
    CourseSvc -.->|Outbox: CourseCompleted| Worker[Certificate PDF Worker]
    Worker --> S3[(S3 Certificates)]
```

## 4. Deep Dives & Failure Modes
1. **HLS Adaptive Bitrate + Signed URLs:** Upload raw video to S3 → MediaConvert transcodes to 360p/720p/1080p `.m3u8` segments; issue short-lived CloudFront signed cookies only to enrolled users.
2. **Video Progress Heartbeats:** React player sends idempotent `PUT /lessons/{id}/progress` every 15s (debounced) + on `ended`; store `MAX(watched_seconds)` so out-of-order packets never regress progress.
3. **Certificate Issuance:** Issued idempotently once `completed_lessons == total_lessons` via Outbox worker.
