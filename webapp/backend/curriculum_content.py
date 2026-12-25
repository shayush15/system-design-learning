"""Original Python + React senior interview starter notes for topics not yet backed by full repo files."""

from __future__ import annotations
from curriculum import TopicDef

CUSTOM_NOTES: dict[str, str] = {
    "course-roadmap": """# LLD & HLD Study Roadmap (Senior Python + React)

Focus on **high-leverage engineering judgment** rather than memorizing 100 boilerplate diagrams.

## Recommended 4-Week Sequence
1. **Week 1 — Foundations & Python Modeling** (`03`–`06` + `08` core patterns)
   - Master **Strategy, Observer, State, Factory + Registry, Decorator, Command, Repository**.
   - Practice Python idioms: `@dataclass(frozen=True, slots=True)`, `typing.Protocol`, `Decimal`, `RLock`.
2. **Week 2 — UML & Concurrency** (`07`, `09`, `13`)
   - Study our completed deep dives: **Parking Lot**, **Task Management System**, **Rate Limiter**.
   - Run all `unittest` suites and trace every lock invariant.
3. **Week 3 — Classic State & Booking Problems** (`11`, `12`, `16`, `17`)
   - Implement **LRU Cache**, **Elevator**, **Movie Booking (seat holds)**, **Splitwise**, **Payment Gateway**.
4. **Week 4 — Infrastructure & Full-Stack Polish** (`15`, `18`, HLD Ch. 4)
   - Implement **Notification System**, **Pub/Sub**, **URL Shortener**, **Task Scheduler**.
   - Weave in **React + FastAPI** architecture (cursor pagination, ETag OCC, TanStack Query optimistic updates, `Retry-After` backoff).
""",
    "join-community": """# Study Workflow & Mock Interview Checklist

Keep your prep active and measurable:
- Use the **Mark Complete** button and confidence tracker (`Needs Review`, `Solid`, `Mastered`) in this app — saved automatically in SQLite.
- Run **45-minute timed mocks** out loud:
  - 0–5 min: Clarifying questions (FR/NFR)
  - 5–15 min: Core entities, relationships & UML
  - 15–35 min: Clean, runnable Python implementation
  - 35–45 min: Concurrency races, edge cases, extensions & unit tests
- Save your own post-mock takeaways inside the **My Notes** tab on every topic!
""",
    "how-to-learn-lld": """# How to Learn LLD Effectively

Stop reading passive UML diagrams. Use this **4-step deliberate loop** for every problem:
1. **Design blind (15 min):** List FR/NFR, entities, enums, and state transitions on blank paper.
2. **Code cleanly in Python (25 min):** Separate domain, workflow, storage, and service layers.
3. **Attack your own design (10 min):**
   - *What happens when 20 threads hit this simultaneously?*
   - *What breaks if payment/storage fails halfway?*
   - *How painful is adding one new requirement (e.g., EV spot, peak pricing)?*
4. **Compare & record tradeoffs** in the **My Notes** tab.
""",
    "lld-interview-types": """# Types of LLD Interviews

| Format | Time | What Interviewers Grade |
| :--- | :--- | :--- |
| **OOD / Whiteboard Design** | 45 min | Requirements clarity, clean class diagram, SOLID, extensibility |
| **Machine Coding Round** | 60–90 min | Working runnable code, clean structure, edge cases, tests |
| **Code Review / Refactoring** | 45 min | Spotting tight coupling, God classes, races, missing tests |
| **Full-Stack Design (Python + React)** | 45–60 min | API contracts, DB schema, concurrency, caching, optimistic UI, error UX |

> **Senior Interview Tip:** Always ask up front whether they prefer **diagram-first discussion** or **working runnable Python code**.
""",
    "realization": """# Realization (Interface Implementation)

**Realization** represents a contract relationship: a concrete class implements the methods defined by an abstract interface (`ABC` or `typing.Protocol`).

- **UML notation:** Dashed line with a hollow triangle pointing to the interface (`ConcreteClass ..|> Interface`).
- **Python Example:**
```python
from abc import ABC, abstractmethod

class PaymentProcessor(ABC):
    @abstractmethod
    def charge(self, amount: float) -> bool: ...

class StripeProcessor(PaymentProcessor):  # Realizes PaymentProcessor
    def charge(self, amount: float) -> bool:
        return True
```
""",
    "class-diagram": """# UML Class Diagram

The **most important UML diagram** in LLD interviews. Shows classes, attributes, methods, visibility (`+` public, `-` private), and relationships.

```mermaid
classDiagram
    class ParkingLot {
        +assign_spot(Vehicle) ParkingTicket
    }
    class ParkingFloor {
        +int floor_number
    }
    class PricingStrategy {
        <<interface>>
        +calculate_fee(ParkingTicket) Decimal
    }
    ParkingLot *-- ParkingFloor : composition
    ParkingLot --> PricingStrategy : dependency
```

**Arrow cheat sheet:**
- `<|--` Inheritance (`is-a`)
- `<|..` Realization (implements interface)
- `*--` Composition (owns lifecycle)
- `o--` Aggregation (shared reference)
- `-->` Association / `..>` Dependency
""",
    "use-case-diagram": """# UML Use Case Diagram

Captures **who** (Actors) interacts with **what** (system capabilities) — ideal in the first 3 minutes to align on scope without jumping prematurely into classes.

- **Actors:** Driver, Admin, Payment Gateway.
- **Use Cases:** Enter Lot, Pay Fee, View Live Vacancy, Handle Lost Ticket.
- Keep it simple; interviewers rarely require formal oval diagrams unless scoping a huge multi-actor platform.
""",
    "sequence-diagram": """# UML Sequence Diagram

Shows **time-ordered interactions** across components/objects — awesome for concurrency, checkout, payment retries, and distributed HLD flows!

```mermaid
sequenceDiagram
    participant Client
    participant API as Parking Service
    participant DB as PostgreSQL
    participant Pay as Payment Gateway
    Client->>API: POST /exit (Idempotency-Key)
    API->>DB: Lock ticket & set PAYING
    API->>Pay: charge(amount, key)
    Pay-->>API: 200 OK
    API->>DB: Mark PAID, free spot, write Outbox
    API-->>Client: 200 OK (open barrier)
```
""",
    "activity-diagram": """# UML Activity Diagram

Models branching **control flow / business workflows** (similar to a flowchart with decision diamonds and parallel fork/join bars). Useful for multi-step checkout, approval chains, and background job pipelines.
""",
    "state-machine-diagram": """# UML State Machine Diagram

Essential for **Managing States** interviews (`Task`, `Order`, `ATM`, `Vending Machine`, `Elevator`). Shows valid states, triggering events, guard conditions, and illegal transitions.

```mermaid
stateDiagram-v2
    [*] --> TODO
    TODO --> IN_PROGRESS: start
    IN_PROGRESS --> TODO: pause
    IN_PROGRESS --> DONE: complete [all subtasks DONE]
    DONE --> TODO: reopen
```
""",
    "prototype": """# Prototype Pattern (Creational)

- **Intent:** Create new objects by cloning an existing configured template rather than building from scratch.
- **When to use:** Expensive initialization (e.g., pre-loaded config trees, document templates, game enemy presets).
- **Python idiom:** `copy.copy()` (shallow) vs `copy.deepcopy()` (deep), or override `__copy__` / `__deepcopy__`.
- **Tradeoff:** Watch out for accidentally sharing mutable nested lists/dicts between clones!
""",
    "bridge": """# Bridge Pattern (Structural)

- **Intent:** Split a class hierarchy into two independent orthogonal dimensions (**abstraction** × **implementation**) to avoid Cartesian subclass explosion (`SmsUrgentAlert`, `EmailUrgentAlert`, `SmsNormalAlert`...).
- **Example:** `Notification` (`Urgent`, `Digest`) holds a `Channel` (`Email`, `SMS`, `Slack`) via composition.
""",
    "flyweight": """# Flyweight Pattern (Structural)

- **Intent:** Share immutable **intrinsic state** across thousands/millions of objects to slash RAM usage, keeping unique **extrinsic state** outside.
- **Examples:** Chess piece icons, map marker sprites, Python small-integer / string interning (`sys.intern`), React virtualized row recycling.
""",
    "visitor": """# Visitor Pattern (Behavioral)

- **Intent:** Add new operations to a stable object structure (like an AST or document tree) without modifying each node class (double dispatch).
- **Python example:** Standard library `ast.NodeVisitor`!
- **Tradeoff:** Easy to add new operations; hard to add new element types.
""",
    "mediator": """# Mediator Pattern (Behavioral)

- **Intent:** Centralize many-to-many communication between colleagues inside one coordinator object so objects stay decoupled.
- **Examples:** Air traffic control tower, chat room hub, React/Redux store or parent container lifting shared state.
- **Tradeoff:** Mediator can grow into a God Object if business rules accumulate inside it.
""",
    "memento": """# Memento Pattern (Behavioral)

- **Intent:** Capture and restore an object's internal state snapshot without breaking encapsulation.
- **Examples:** Text editor Undo/Redo history, form draft rollback, React state history stacks.
- **Tradeoff:** Memory grows with snapshot count — bound history size or store diffs/deltas!
""",
    "null-object": """# Null Object Pattern

- **Intent:** Replace `None` checks everywhere with a safe, do-nothing object sharing the same interface (e.g., `NoOpLogger`, `NullNotifier`, `GuestUser`).
- **Tradeoff:** Don't mask genuine unexpected bugs that *should* raise loudly!
""",
    "mvc": """# MVC / Layered Pattern

- **Model:** Domain entities, invariants & persistence access.
- **View:** Presentation / JSON response / React UI components.
- **Controller:** Parses input, validates auth/schema, invokes service, returns HTTP status.
- In modern Python + React apps, this maps cleanly to **React SPA ↔ FastAPI Router (Controller) ↔ Service/Domain ↔ Repository/DB**.
""",
    "dependency-injection": """# Dependency Injection (DI)

Pass collaborators **into** a class/function instead of constructing them inside with `new` / direct imports.
- **Benefits:** Instant unit testing with fakes/mocks, swappable storage (InMemory ↔ Postgres/Redis), zero hidden global Singleton coupling.
- **Python example:** Constructor injection + FastAPI `Depends(get_db)`.
""",
    "specification": """# Specification Pattern

Encapsulate reusable, composable business rules / filter predicates as objects supporting `&`, `|`, `~`:
```python
class Spec:
    def is_satisfied_by(self, item) -> bool: raise NotImplementedError
    def __and__(self, other): return AndSpec(self, other)
```
Great for dynamic e-commerce search filters, task board queries, or eligibility rules.
""",
    "game-loop": """# Game Loop Pattern

Fixed-timestep or turn-based loop: **Process Input → Update State → Render Output** until termination condition. Separates game rules cleanly from UI/IO.
""",
    "thread-pool": """# Thread Pool Pattern

Maintain a bounded pool of reusable worker threads reading tasks from a queue instead of spawning a thread per request.
- **Python:** `concurrent.futures.ThreadPoolExecutor` (great for **I/O-bound** work; use `ProcessPoolExecutor` for CPU-bound work due to the GIL!).
""",
    "producer-consumer": """# Producer-Consumer Pattern

Decouple fast event producers from slower workers using a bounded thread-safe queue (`queue.Queue(maxsize=N)`) or distributed broker (Kafka/RabbitMQ/Celery) for **backpressure** and smooth throughput.
""",
    "ood-approach": """# How to Approach OOD Interviews (45 Min)
1. **0–5 min:** Clarify FRs, NFRs (concurrency? persistence? extensions?), and out-of-scope items.
2. **5–12 min:** Identify core nouns (entities), verbs (methods), and Enums.
3. **12–20 min:** Sketch UML class diagram & state transitions — verify relationships (`*--`, `o--`, `<|--`).
4. **20–35 min:** Write clean core interfaces & methods (inject dependencies, avoid God classes).
5. **35–45 min:** Walk through 2–3 concurrency/edge-case scenarios and future extensions.
""",
    "machine-coding-approach": """# How to Approach Machine Coding Interviews (60–90 Min)
1. **Read prompt thoroughly** & list MVP requirements vs bonus features.
2. **Structure modular files early:** `enums.py`, `models.py`, `strategies.py`, `service.py`, `main.py` / `tests.py`.
3. **Ship working end-to-end happy path first**, then layer validation, thread safety, and bonus strategies.
4. **Leave 10 minutes to run a clean driver script & fix bugs** — working code beats unfinished over-architecture every time!
""",
    "identifying-entities": """# How to Identify Entities & Relationships
- **Nouns** in requirements → candidate classes (`ParkingLot`, `Ticket`, `Spot`, `Payment`).
- **Closed value sets** → `Enum` (`TicketStatus`, `Priority`, `SpotType`).
- **Verbs / policies that vary** → Strategy interfaces (`PricingStrategy`, `SpotAllocationStrategy`).
- **Lifecycle rules** → Ask *"If A is deleted, should B also die?"* Yes → **Composition**; No → **Aggregation**.
""",
    "writing-clean-code": """# Writing Clean Interview Code (Python)
- Use **type hints**, `Enum`, and `@dataclass(frozen=True)` for clarity and safety.
- Guard boundaries early (fail fast with `ValueError` / explicit domain errors).
- Keep methods short and single-purpose; avoid giant nested `if/elif` chains.
- Use `Decimal` for currency, UTC-aware datetimes (`datetime.now(timezone.utc)`), and descriptive variable names.
""",
    "choosing-design-patterns": """# How to Choose Design Patterns (Without Over-Engineering)
- **Rules/algorithms vary at runtime?** → **Strategy**
- **Complex object lifecycle transitions?** → **State** (or transition dict if tiny)
- **Multiple independent listeners on change?** → **Observer**
- **Stackable behaviors (surge, retry, logging)?** → **Decorator**
- **Creating concrete types from config/input?** → **Factory + Registry**
- **Undo / queue / audit requests?** → **Command**
- **Don't force a pattern** where a simple function or dict is clearer (KISS / YAGNI).
""",
    "handling-concurrency": """# Handling Concurrency Scenarios (Python & Distributed)
- **Single-process Python:**
  - Always guard check-then-act inside the **same lock** (return `bool` from `try_assign()`).
  - Never invoke observer callbacks while holding an internal mutex (snapshot-and-notify outside lock).
  - Enforce strict **lock ordering** (or use `RLock` / snapshot reads) to avoid deadlocks.
  - Protect shared dicts (`active_tickets`, caches) under locks.
- **Distributed services:**
  - Row locking: `SELECT ... FOR UPDATE SKIP LOCKED`
  - Low-contention edits: **Optimistic Locking** (`WHERE version = $expected`)
  - Counters / rate limits: **Atomic Redis Lua scripts**
  - Dual writes (DB + cache/broker): **Transactional Outbox**
""",
}


def build_starter_markdown(topic: TopicDef) -> str:
    if topic.slug in CUSTOM_NOTES:
        return CUSTOM_NOTES[topic.slug]

    tags_line = ", ".join(f"`{tag}`" for tag in topic.tags) if topic.tags else "`Core Concept`"
    if topic.kind == "quiz":
        return f"""# {topic.title}

Use this self-check quiz to test recall before moving on. Write your answers in **My Notes**!

## Rapid-Fire Self-Check Prompts
1. Explain the core intent of **{topic.section_title}** in one crisp sentence an interviewer would love.
2. Give **one real Python backend** example and **one React frontend** example where this applies.
3. Describe a **common anti-pattern or bug** when engineers misuse this concept.
4. When would you intentionally **skip or simplify** this in a 45-minute interview?
5. Contrast the two closest concepts in this section (e.g., tradeoff, coupling, runtime flexibility).
"""
    if topic.kind == "exercise":
        return f"""# {topic.title}

Hands-on practice prompt for **{topic.section_title}**.

## Mini Design Challenge
1. Sketch a **minimal Python class structure** (no boilerplate) demonstrating the core concept cleanly.
2. Refactor a tightly coupled `if/elif` snippet so adding a new requirement touches **zero** existing service code.
3. Write **2 focused `unittest` cases** verifying the invariant and one failure/edge case.
4. Record your solution outline and lessons learned in **My Notes**.
"""
    if topic.kind == "problem":
        return f"""# {topic.title} — Study Blueprint

> **Status:** Starter blueprint — full `hld.md` / `lld.md` / `src/` not added yet. Use **My Notes** to draft your solution or ask me to generate the full runnable module!

**Key Focus Areas:** {tags_line}

## 1. Clarifying Questions (0–5 min)
- Core Functional Requirements (3–5 bullet points)
- Scale, latency SLO, consistency vs availability (`CP` vs `AP`)
- Single-machine LLD vs distributed HLD expectations

## 2. Back-of-the-Envelope Estimation
- DAU, avg & peak QPS (read:write ratio)
- Storage/year & hot Redis memory footprint

## 3. Core Entities, Enums & Design Patterns
- Identify nouns (entities), closed sets (`Enum`), and varying policies (**Strategy / State / Observer / Factory**)
- Define UML class relationships (composition vs aggregation vs dependency)

## 4. API Design & Data Model
- REST/WebSocket contracts, cursor pagination, `Idempotency-Key` / `If-Match` OCC
- Primary tables, foreign keys, and **critical composite/partial indexes**

## 5. Concurrency, Edge Cases & Failure Modes
- Race conditions on hot resources (locks, `FOR UPDATE SKIP LOCKED`, OCC `version`, Redis Lua)
- Partial failure handling, rollback/compensation, retries with backoff, DLQ

## 6. Full-Stack (Python + React) Angle
- Backend: FastAPI service boundaries, Pydantic validation, async/worker offload
- Frontend: caching/invalidation (TanStack Query), optimistic UI rollback, live updates (SSE/WS), error UX
"""
    return f"""# {topic.title}

> **Starter Note** — expand this topic with examples, tradeoffs, and interview pitfalls in **My Notes**.

## Study Checklist
- Definition & core problem solved
- Clean Python 3.10+ example (idiomatic, type-hinted)
- When to use **and when NOT to use** (tradeoffs)
- Real-world Python backend / React frontend / system design example
"""
