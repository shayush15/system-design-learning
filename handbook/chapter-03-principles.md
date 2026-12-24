# Chapter 3: Design Principles & Best Practices

## 1. SOLID Principles

### S — Single Responsibility Principle (SRP)
- **Rule:** A class or module should have **one reason to change** (one cohesive actor/stakeholder).
- **Senior Focus:** Mixing domain rules with SQL, HTTP, or email formatting makes unit tests slow and changes risky. Separate **domain models**, **application services**, and **repositories/adapters**.
- **React equivalent:** Keep data fetching/state logic in custom hooks (`useTasks`), rendering in presentational components (`TaskCard`).

```python
# Bad: domain object knows how to persist itself
class UserBad:
    def __init__(self, name: str):
        self.name = name
    def save_to_db(self):
        pass

# Good: clear separation of concerns
class User:
    def __init__(self, name: str):
        self.name = name

class UserRepository:
    def save(self, user: User) -> None:
        pass
```

### O — Open/Closed Principle (OCP)
- **Rule:** Open for extension, closed for modification. Adding a new behavior should not require editing tested core logic.
- **Senior Focus:** Use **Strategy**, **Decorator**, or a **Registry Factory** so adding `PeakHourPricingStrategy` or `LeakyBucketRateLimiter` touches zero existing service code.

```python
from abc import ABC, abstractmethod

class DiscountStrategy(ABC):
    @abstractmethod
    def apply(self, amount: float) -> float:
        pass

class VIPDiscount(DiscountStrategy):
    def apply(self, amount: float) -> float:
        return amount * 0.8

class SeasonalDiscount(DiscountStrategy):
    def apply(self, amount: float) -> float:
        return amount * 0.9
```

### L — Liskov Substitution Principle (LSP)
- **Rule:** Any subclass must be safely substitutable for its base class without violating caller expectations (preconditions cannot be strengthened; postconditions cannot be weakened).
- **Classic Violations:** Square inheriting from Rectangle (mutating `width` unexpectedly changes `height`), or a subclass throwing `NotImplementedError` for a base method.

```python
# Bad: ReadOnlyStorage violates Storage's contract by blowing up on write()
class StorageBad:
    def write(self, key: str, value: str) -> None: ...

class ReadOnlyStorageBad(StorageBad):
    def write(self, key: str, value: str) -> None:
        raise NotImplementedError("Cannot write!")  # Breaks callers expecting StorageBad

# Good: split read and write capabilities so contracts are always honored
from abc import ABC, abstractmethod

class Reader(ABC):
    @abstractmethod
    def read(self, key: str) -> str: ...

class Writer(ABC):
    @abstractmethod
    def write(self, key: str, value: str) -> None: ...
```

### I — Interface Segregation Principle (ISP)
- **Rule:** Clients should not be forced to depend on methods they don't use. Prefer small, role-specific interfaces over one "fat" interface.

```python
# Bad: fat interface forces every worker to implement unrelated methods
class WorkerBad(ABC):
    @abstractmethod
    def charge_ev(self) -> None: ...
    @abstractmethod
    def park_vehicle(self) -> None: ...

# Good: cohesive, focused interfaces
class Parkable(ABC):
    @abstractmethod
    def park_vehicle(self) -> None: ...

class EvChargeable(ABC):
    @abstractmethod
    def charge_ev(self) -> None: ...
```

### D — Dependency Inversion Principle (DIP)
- **Rule:** High-level policies should depend on abstractions, not concrete low-level details.
- **Senior Focus:** Crucial for unit testability and swapping infra (Postgres ↔ In-Memory, Stripe ↔ Mock, Redis ↔ Local cache). In FastAPI, `Depends()` is DIP in action.

```python
from abc import ABC, abstractmethod

class MessageSender(ABC):
    @abstractmethod
    def send(self, recipient: str, msg: str) -> None:
        pass

class EmailSender(MessageSender):
    def send(self, recipient: str, msg: str) -> None:
        print(f"Email to {recipient}: {msg}")

class NotificationService:
    def __init__(self, sender: MessageSender):
        self._sender = sender  # Depends on abstraction, injected via constructor

    def notify(self, recipient: str, msg: str) -> None:
        self._sender.send(recipient, msg)
```

---

## 2. DRY, KISS, and YAGNI

- **DRY (Don't Repeat Yourself):** Avoid duplicating *business knowledge/rules* in multiple places.
  - **Senior nuance:** Two lines that look similar *by coincidence* are NOT a DRY violation — **wrong abstraction is costlier than small duplication**.
- **KISS (Keep It Simple):** Choose the simplest design that satisfies current requirements and edge cases.
- **YAGNI (You Aren't Gonna Need It):** Don't build speculative plugin frameworks, sharded caches, or microservices before requirements justify them.
- **Interview sweet spot:** *"Design clean extension points where change is likely (e.g., `PricingStrategy`), and keep everything else direct and simple."*

---

## 3. Core Architectural Principles

### Law of Demeter (Principle of Least Knowledge)
Avoid deep train-wrecks like `order.get_customer().get_address().get_zip()`. Ask the owning object directly (`order.shipping_zip()`). Reduces ripple effects when internal structures change.

### Coupling and Cohesion
- **Low Coupling:** Modules communicate through small, explicit contracts (e.g., IDs, DTOs, events) rather than reaching into each other's internals.
- **High Cohesion:** Everything inside a class/module serves one focused purpose.

### Separation of Concerns (Layered / Clean Architecture)
```
Presentation / API Layer   (FastAPI routers, Pydantic schemas, HTTP codes)
        ↓
Service / Domain Layer     (Business rules, state machines, invariants)
        ↓
Infrastructure / Adapter   (SQLAlchemy repos, Redis client, Stripe SDK)
```
Keep HTTP/framework concepts (`Request`, `HTTPException`) out of domain classes so your core logic is reusable from CLI, Celery workers, or tests.

### Composition over Inheritance
Favor **holding collaborating objects** over subclassing to share behavior.
- Inheritance locks behavior at class-definition time and creates tight parent-child coupling.
- Composition lets you swap behavior at runtime (`ParkingLot` + `PricingStrategy` + `SpotAllocationStrategy`), mirror microservices boundaries, and mock dependencies trivially in tests.
- *Rule of thumb:* Use inheritance for genuine, stable **`is-a`** taxonomies; use composition for **`has-a` / `uses-a`** capabilities.

### Fail Fast & Explicit Invariants
Validate inputs and state transitions at boundaries (`ValueError`, Pydantic models, DB `CHECK`/`UNIQUE`/`FK` constraints). Never silently swallow errors or leave objects in half-updated states.
