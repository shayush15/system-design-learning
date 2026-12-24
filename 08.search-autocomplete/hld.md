# 08. Search Autocomplete System (Typeahead) — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions

Design a real-time **Search Autocomplete (Typeahead)** system like Google Search, Amazon Product Suggest, or GitHub Repo Search that returns the **Top-K** (e.g., Top 10) query suggestions as a user types each character.

### Clarifying Questions
1. **Prefix-only vs Substring/Fuzzy?**  
   *Answer:* Primarily prefix matching (`"sys"` -> `"system design"`), with lightweight 1-edit typo fallback when exact prefix yields fewer than `K` results.
2. **Ranking Signal:** How are suggestions ranked?  
   *Answer:* Historical search frequency with **exponential time-decay** (so recent trending queries rise), plus optional locale/personalization boost.
3. **Freshness vs Latency:** Must new trending queries appear in milliseconds, or is a 5–15 minute / hourly refresh acceptable?  
   *Answer:* Hourly batch rebuilds for the global Trie + a small real-time **Flink sliding-window trending overlay** (5-minute lag). Query latency must be **< 50 ms p99**.
4. **Scale:** How many DAU and queries per second?  
   *Answer:* 100M DAU, ~2B searches/day, ~6 keystrokes per search.

---

## 2. Back-of-the-Envelope Capacity Estimation

- **DAU:** 100M users.
- **Searches / day:** `100M * 20 = 2B` searches/day.
- **Autocomplete Requests / day:** Assuming 6 keystrokes per search (with client-side 150ms debounce reducing it to ~4 requests/search): `2B * 4 = 8B` requests/day.
- **Average QPS:** `8 * 10^9 / 86,400 ≈ 92,600 QPS`.
- **Peak QPS (3x):** **~280,000 QPS**.
- **Dataset & Trie RAM:**
  - Suppose 1B unique historical queries, but filtering to queries with `frequency >= 10` (long-tail pruning) leaves **50M valid terms** (avg 25 chars).
  - Raw strings: `50M * 25 B = 1.25 GB`.
  - Prefix Trie + Top-10 cached pointers/strings per node (for prefixes up to length 20, or Radix/Patricia compression): **~15–25 GB RAM** total.
  - Fits comfortably on a **single 32 GB RAM** node (or sharded across 4–8 nodes by prefix for horizontal QPS scaling and fault isolation).

---

## 3. Requirements

### Functional Requirements
- Given prefix `q` (1–50 chars) and `limit` (default 10), return Top-K ranked suggestions.
- Normalize input (case-folding, Unicode NFKC, collapsing extra whitespace).
- Support feedback/click logging to update query frequencies asynchronously.
- Filter profanity/blocklisted terms before serving.

### Non-Functional Requirements
- **Ultra-low Latency:** p99 < 50 ms end-to-end (server processing < 10 ms).
- **High Availability:** 99.99% uptime; degrade gracefully to cached/popular suggestions if a shard fails.
- **Zero-Downtime Index Updates:** Atomic blue-green Trie snapshot swaps without blocking live readers.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Client["React Client (Debounce + AbortController + SWR)"] --> CDN["CDN / Edge Cache (1-2 char prefixes)"]
    CDN --> APIGW["API Gateway"]
    APIGW --> Router["Query Router (Prefix Shard Map)"]

    Router -->|"Shard a-g"| TrieNodeA["Trie Query Service (a-g)"]
    Router -->|"Shard h-p"| TrieNodeH["Trie Query Service (h-p)"]
    Router -->|"Shard q-z"| TrieNodeQ["Trie Query Service (q-z)"]

    Client -->|"Async Click / Search Log"| Kafka["Kafka (search_events)"]
    Kafka --> Flink["Flink (5-min Trending Window)"]
    Kafka --> DataLake["S3 / Parquet Raw Logs"]
    DataLake --> Spark["Spark Batch Aggregator (Time-Decayed Freq)"]
    Spark --> SnapshotStore["S3 Trie Snapshot"]
    Flink --> SnapshotStore
    SnapshotStore -->|"Atomic Blue-Green Reload"| TrieNodeA
    SnapshotStore -->|"Atomic Blue-Green Reload"| TrieNodeH
    SnapshotStore -->|"Atomic Blue-Green Reload"| TrieNodeQ
```

### End-to-End Flows
1. **Read Path:** Client debounces keystrokes (150ms) -> checks local SWR cache -> CDN edge (caches ultra-hot 1–2 char prefixes like `"a"`, `"re"` with `Cache-Control: public, max-age=60`) -> Query Router routes by prefix to the owning Trie shard -> `O(L)` Trie traversal returns precomputed Top-K list in < 2ms.
2. **Write / Aggregation Path:** Completed searches emit events to Kafka -> Spark aggregates frequencies daily with exponential decay (`score = count * e^(-lambda * age)`) + Flink merges 5-min trending spikes -> builds immutable Trie snapshot -> workers download and atomically swap pointer.

---

## 5. API Design

- **Query Suggestions:** `GET /v1/autocomplete?q=sys&limit=10&locale=en-US`
  - Response `200 OK` (`Cache-Control: public, max-age=30, stale-while-revalidate=60`):
    ```json
    {
      "query": "sys",
      "suggestions": [
        { "term": "system design", "score": 98420, "match_type": "EXACT_PREFIX" },
        { "term": "system design interview", "score": 64110, "match_type": "EXACT_PREFIX" }
      ],
      "snapshot_version": "2026-12-23T16:00Z"
    }
    ```
- **Search Selection Feedback (Fire-and-Forget):** `POST /v1/autocomplete/feedback`
  - `navigator.sendBeacon()` payload: `{ "prefix": "sys", "selected_term": "system design", "locale": "en-US" }` -> `202 Accepted`.

---

## 6. Database Schema & Indexes

### Aggregated Frequency Table (PostgreSQL / ClickHouse)
```sql
CREATE TABLE query_frequencies (
    locale          VARCHAR(10) NOT NULL,
    normalized_term VARCHAR(128) NOT NULL,
    display_term    VARCHAR(128) NOT NULL,
    decayed_score   DOUBLE PRECISION NOT NULL,
    is_blocked      BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at      TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (locale, normalized_term)
);

-- Fast prefix scan for fallback / snapshot generation
CREATE INDEX idx_query_freq_prefix
    ON query_frequencies (locale, normalized_term text_pattern_ops, decayed_score DESC)
    WHERE is_blocked = FALSE;
```

### Redis Prefix Cache (Optional L2 / Backup)
- `HASH` or `STRING` key: `ac:{locale}:{normalized_prefix}` -> JSON/MsgPack Top-10 array, TTL 5 minutes.

---

## 7. Deep Dives & Failure Modes

### 1. Trie Memory Optimization & Top-K Caching
- **Naive Trie:** Traversing the entire subtree under `"a"` at query time visits millions of nodes -> seconds of latency!
- **Top-K Per Node:** Store a bounded list of the Top-K (e.g., `K=10`) `(term, score)` pairs directly on every `TrieNode`. Querying `"a"` is now **O(1)** (1 node lookup) instead of O(subtree).
- **Memory Optimization:** Use **Radix / Patricia Trie** (compress single-child chains like `"intervie"` -> `"w"` into one edge) and cap prefix depth at 25 characters (longer queries fall back to search engine).

### 2. Sharding & Hot Prefixes (`"a"`, `"the"`, `"how"`)
- **Problem:** Naive range sharding (`a-g`, `h-p`, `q-z`) creates skew because `"s"`, `"c"`, `"p"` have far more English words than `"x"`, `"z"`.
- **Solution:** Use a **balanced Prefix Range Map** computed from historical prefix distribution (e.g., `"aa-am"`, `"an-az"`, `"ba-bz"`), and **CDN + L1 caching** for 1–2 char prefixes (only `26 + 26^2 = 702` keys!) which absorbs >40% of all keystroke traffic.

### 3. Real-Time Trending vs Batch Aggregation
- **Problem:** Updating a live shared Trie on every search causes lock contention and memory fragmentation.
- **Solution:** Keep the main Trie **immutable** per snapshot and swap atomically via pointer/reference replacement (`snapshot_swap`). Overlay a tiny in-memory **Trending Boost Map** (updated every 1–5 min from Flink) during merge.

### 4. Typo Tolerance & Normalization
- Normalize Unicode (`NFKC`), lowercase, and strip punctuation before lookup (`"System  Design!"` -> `"system design"`).
- If exact prefix returns `< limit` results and `len(prefix) >= 3`, run a bounded **edit-distance-1** fallback (deletions/substitutions/transpositions on the Trie) to recover from typos like `"sytem"` -> `"system"`.

### 5. React Frontend Architecture (Critical Senior Differentiator)
- **Debouncing (150–250ms):** Prevents firing a network request on every 50ms keystroke during fast typing.
- **`AbortController` Race-Condition Prevention:** If request `"sy"` resolves *after* `"sys"`, naive `setState` overwrites newer suggestions with stale ones! Always pass `signal` from `new AbortController()` to `fetch()`, and abort the previous in-flight request when a new one starts.
- **Stale-While-Revalidate + Local Prefix Map:** Cache `prefix -> suggestions` in a `Map` in React/TanStack Query; when user backspaces from `"syst"` to `"sys"`, render instantaneously from local cache.
- **Accessibility:** Implement WAI-ARIA `role="combobox"`, `aria-activedescendant`, and `ArrowUp` / `ArrowDown` / `Enter` / `Escape` keyboard navigation.

---

## 8. Observability & Tradeoffs

### Key Metrics & Alerts
- **Query Latency (p50 / p99):** Alert if p99 > 50 ms.
- **Zero-Result Rate:** `%` of queries >= 3 chars returning 0 suggestions — spikes indicate broken normalization or snapshot corruption.
- **CTR on Position 1–3:** Measures ranking quality.
- **Snapshot Reload Lag:** Alert if Trie snapshot age > 2 hours.

### Architecture Tradeoffs
| Approach | Lookup Complexity | Memory Footprint | Real-Time Updates | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| **In-Memory Trie + Top-K Cache** | **O(L)** (fastest, <2ms) | Medium–High (RAM) | Snapshot swap + overlay | High-QPS global typeahead (Google/Amazon) |
| **Redis ZSET (`ZRANGEBYLEX`)** | O(log N + K) | High | Native O(log N) `ZINCRBY` | Medium QPS (<50K), simple ops |
| **Elasticsearch (`edge_ngram`)** | O(postings) (~10–30ms) | Disk + OS Page Cache | Near-real-time (1s refresh) | Combined full-text + autocomplete |
