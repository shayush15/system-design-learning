# Simple Search Engine — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a full-text search engine (Elasticsearch / Algolia style) supporting document ingestion, updates/deletes, ranked keyword search, boolean filters, and highlighted snippets.

**Clarifying questions:**
- Corpus size & update rate? → **100M documents**, 5K writes/sec (CDC from primary DB), 10K search QPS.
- Latency SLO? → **p95 < 100 ms** for top-20 ranked results.
- Consistency? → **Near-real-time (NRT, < 1–2 s)** eventual consistency after DB commit.

---

## 2. Back-of-the-Envelope Capacity Estimation
Assume **100M docs**, avg **2 KB raw text** (~200 GB raw):
- **Index size (compressed postings + stored fields):** ~150–250 GB → shard across **10 primary shards** (~20–25 GB/shard, fits in OS page cache!).
- **Read QPS:** `10,000 QPS` → **2–3 replicas per shard** handles ~30K shard-level queries/sec with headroom.

---

## 3. Requirements
- **Functional:** Index/update/delete documents, tokenized inverted index, BM25 relevance ranking, `AND`/`OR` boolean operators, snippet highlighting, faceted filtering.
- **Non-Functional:** Low latency (< 100 ms), horizontal scaling via document-partitioned shards, zero lost updates via CDC/Outbox.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client[React Search UI] -->|GET /search?q=...| API[Coordinator / Query Service]
    DB[(Primary Postgres + Outbox)] -->|CDC / Kafka| Indexer[Index Ingestion Workers]
    Indexer -->|Route by hash doc_id| S1[Shard 0 - Primary + Replica]
    Indexer -->|Route by hash doc_id| S2[Shard 1 - Primary + Replica]
    API -->|Scatter-Gather Top-K| S1
    API -->|Scatter-Gather Top-K| S2
    API -->|Merge & Hydrate Snippets| Client
```

---

## 5. API Design
- `POST /api/v1/docs` — Upsert document `{doc_id, title, body, tags}`
- `GET /api/v1/search?q=distributed+lock&op=AND&limit=20&cursor=...` → `{items: [{doc_id, title, score, snippet}], total_hits}`

---

## 6. Storage & Index Layout
- **Document-Partitioned Shards (`hash(doc_id) % N`):** Each shard owns a complete Inverted Index (`term → posting list of (doc_id, tf, positions)`) for its subset of documents.
- **Immutable Segments + Tombstone Bitset:** New writes buffer in RAM and flush as immutable segments; deletes set a tombstone bit; background compaction merges segments and purges tombstones.

---

## 7. Deep Dives & Failure Modes
1. **Scatter-Gather & Global IDF:** Coordinator broadcasts query to all `N` shards, each returns top-K `(doc_id, local_score)`. For small/skewed shards, pass global `doc_freq` or shard uniformly so local IDF approximates global IDF accurately.
2. **Tail-Latency Mitigation:** Hedged requests / shard replica fallback + timeout budget (`80 ms`) returning partial results with `timed_out: true` rather than failing the whole page.
3. **Stop-Words & Stemming Consistency:** Index-time and query-time **must** use the exact same `Tokenizer` pipeline.
4. **React Frontend UX:** Debounce typing (`250 ms`), cancel stale in-flight requests via `AbortController`, highlight matched terms safely (escape HTML before wrapping `<mark>`).

---

## 8. Observability & Tradeoffs

| Decision | Chosen | Alternative | Why |
| :--- | :--- | :--- | :--- |
| Partitioning | By `doc_id` | By `term` | Avoids hot-term shards and distributed posting-list joins |
| Ranking | BM25 | Raw TF-IDF | Saturates high term frequency & normalizes document length |
| Updates | Immutable segments + tombstones | In-place B-Tree | Sequential disk I/O + lock-free reader snapshots |
