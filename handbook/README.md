# System Design & LLD Revision Handbook

Concise, high-signal revision notes tailored for **Senior Full-Stack Engineer (Python + React, 7+ YOE)** interviews.

## Table of Contents

- [Chapter 1: Core OOP Concepts & Python Nuances](chapter-01-oop.md)
  - Building blocks (`class`, `Enum`, `Protocol` vs `ABC`, `@dataclass`, `__slots__`)
  - Four pillars of OOP + Python-specific reality (name mangling, duck typing, MRO)
  - Class relationships (Association, Aggregation, Composition, Dependency)
- [Chapter 2: Design Patterns in Practice](chapter-02-patterns.md)
  - Creational (Singleton caveats, Factory Method, Abstract Factory, Builder)
  - Structural (Adapter, Facade, Proxy, Decorator, Composite, Repository)
  - Behavioral (Strategy, Observer, State, Command, Template Method, Iterator, Chain of Responsibility)
  - Every pattern includes **When to Use**, **When NOT to Use / Tradeoffs**, **Self-Contained Python Example**, and **Real-World Python/React Examples**
- [Chapter 3: Design Principles & Best Practices](chapter-03-principles.md)
  - SOLID with complete Python examples (including LSP & ISP)
  - DRY, KISS, YAGNI & how seniors balance extensibility vs over-engineering
  - Law of Demeter, Coupling & Cohesion, Separation of Concerns, Composition over Inheritance
  - Python (FastAPI/SQLAlchemy) & React application of principles
- [Chapter 4: HLD Fundamentals & Building Blocks](chapter-04-hld-fundamentals.md)
  - 45-minute HLD interview blueprint & pacing
  - Latency numbers & back-of-the-envelope formulas
  - CAP, PACELC, ACID vs BASE, and consistency models
  - Storage, indexing, replication, sharding & consistent hashing
  - Caching patterns & failure mitigations (stampede, penetration, avalanche)
  - Async messaging, Transactional Outbox, idempotency, retries & circuit breakers
  - Concurrency control (pessimistic, optimistic, distributed locks & fencing tokens)
  - Real-time delivery (Polling vs SSE vs WebSockets)
  - Full-Stack / React frontend HLD checklist

---

## Compiling into a Single PDF (Optional)

Run from the `system-design-learning/` directory (paths quoted for directories with spaces):

```bash
pandoc "handbook/chapter-01-oop.md" \
       "handbook/chapter-02-patterns.md" \
       "handbook/chapter-03-principles.md" \
       "handbook/chapter-04-hld-fundamentals.md" \
       -o "LLD_HLD_Revision_Handbook.pdf" --toc
```

*(Note: add `--pdf-engine=xelatex` if LaTeX is installed; otherwise omit or use `--pdf-engine=weasyprint` / print from your browser viewer.)*
