# Pub-Sub System — High-Level Design (HLD)

## 1. Problem Statement & Clarifying Questions
Design a durable Pub-Sub messaging broker (Kafka / SNS+SQS style) supporting topic creation, multiple subscriber groups, parallel consumption, ordering guarantees, and replay.

## 2. Capacity Estimation
- **1M msg/sec** ingestion, avg **1 KB/msg** = **1 GB/sec** ingress (~86 TB/day with 3× replication → ~260 TB/day retention).

## 3. High-Level Architecture
```mermaid
graph TD
    Prod[Producers] -->|Publish partition_key| Broker[Broker Cluster - Topics & Partitions]
    Broker -->|Append Sequential Log| Disk[(Partition Logs + Replicas)]
    Broker -->|Consumer Group A - Fan-out| SubA[Workers A1, A2]
    Broker -->|Consumer Group B - Fan-out| SubB[Analytics Workers]
    SubA -->|Poison Pill| DLQ[Dead Letter Topic]
```

## 4. Deep Dives & Failure Modes
1. **Ordering + Parallelism via Partitions:** Hash `partition_key` (e.g., `order_id`) to a partition; each partition is consumed by **one** worker per consumer group, guaranteeing strict per-key ordering with horizontal scaling.
2. **Delivery Semantics:** At-least-once (commit offset *after* processing) + idempotent consumers.
3. **Backpressure & Slow Consumers:** Pull-based offset consumption (Kafka) prevents fast producers from OOM-crashing slow consumers.
4. **Zero-Copy (`sendfile`):** Brokers stream log bytes straight from OS page cache to NIC without copying into user-space JVM/Python memory.
