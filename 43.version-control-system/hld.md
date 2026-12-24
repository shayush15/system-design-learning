# Version Control System (Git) — High-Level Design (HLD)

## 1. Content-Addressable DAG Architecture
- **Content-Addressable Object Store:** Every file (`blob`), directory (`tree`), and `commit` is keyed by its **SHA-256 hash** → automatic deduplication, tamper detection, and O(1) equality checks across branches.
- **Packfiles & Delta Compression:** Periodically pack loose objects using delta encoding to shrink storage 10× for large repos.
