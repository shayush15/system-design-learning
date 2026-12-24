# In-Memory File System — High-Level Design (HLD)

## 1. Distributed File System Context (GFS / S3 / EFS)
- **Metadata vs Data Plane:** Separate lightweight namespace tree (`NameNode` / Postgres metadata) from large block storage (`ChunkServers` / S3 64MB chunks).
- **Path Resolution Optimization:** Cache hot directory paths (`dentry` cache) and use copy-on-write snapshots for instant backups.
