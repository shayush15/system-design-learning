# Chapter 2: Design Patterns in Practice

For senior interviews, reciting textbook definitions isn't enough. For every pattern you use, be ready to explain **the problem it solves**, **its tradeoff**, and **why you chose it over a simpler alternative**.

Every code snippet below is self-contained and runnable in Python 3.10+.

---

## Part I: Creational Patterns

### 1. Singleton
- **Intent:** Ensure a class has a single instance and a global access point.
- **When to use:** Shared read-only config, hardware gateway handles, telemetry registries.
- **When NOT to use / Tradeoffs:** Mutable global singletons hide dependencies, create shared-state coupling between unit tests, and complicate concurrency. **In Python, prefer Dependency Injection** (e.g., pass a single instance created in `main()` or via FastAPI `Depends()`) or a module-level object — mention this proactively in interviews!
- **Real-world examples:** Logging manager, DB connection pool (scoped per process/worker, not one global cursor!).

```python
import threading

class AppConfig:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._initialized = False
                    cls._instance = instance
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.env = "production"
            self._initialized = True
```

### 2. Builder
- **Intent:** Construct complex objects step-by-step with readable optional fields and pre-build validation.
- **When to use:** Objects with 5+ optional params, conditional invariants (e.g., "cannot set `due_date` in the past").
- **When NOT to use / Tradeoffs:** Overkill in Python when a `@dataclass` with keyword defaults already does the job cleanly.
- **Real-world examples:** SQLAlchemy query builders, HTTP request builders, Pydantic/form payload builders.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class HttpRequest:
    method: str
    url: str
    timeout_s: float = 5.0
    retries: int = 0

class HttpRequestBuilder:
    def __init__(self, method: str, url: str):
        self._method = method
        self._url = url
        self._timeout_s = 5.0
        self._retries = 0

    def timeout(self, seconds: float) -> "HttpRequestBuilder":
        if seconds <= 0:
            raise ValueError("timeout must be positive")
        self._timeout_s = seconds
        return self

    def retries(self, count: int) -> "HttpRequestBuilder":
        if count < 0:
            raise ValueError("retries cannot be negative")
        self._retries = count
        return self

    def build(self) -> HttpRequest:
        return HttpRequest(self._method, self._url, self._timeout_s, self._retries)

req = HttpRequestBuilder("GET", "https://api.example.com").timeout(2.5).retries(3).build()
```

### 3. Factory (Method / Registry)
- **Intent:** Centralize object creation behind a common interface so callers don't couple to concrete classes.
- **When to use:** Creating rate limiters, notification senders, payment gateways, or parsers based on runtime config.
- **When NOT to use / Tradeoffs:** Avoid wrapping a single concrete class in a factory (unnecessary indirection / YAGNI).
- **Senior Upgrade:** Use a **registry dict** instead of growing `if/elif` chains to stay Open/Closed (OCP).

```python
from abc import ABC, abstractmethod
from typing import Callable

class Notification(ABC):
    @abstractmethod
    def send(self, message: str) -> None:
        pass

class EmailNotification(Notification):
    def send(self, message: str) -> None:
        print(f"Email: {message}")

class SMSNotification(Notification):
    def send(self, message: str) -> None:
        print(f"SMS: {message}")

class NotificationFactory:
    _registry: dict[str, Callable[[], Notification]] = {}

    @classmethod
    def register(cls, key: str, creator: Callable[[], Notification]) -> None:
        cls._registry[key] = creator

    @classmethod
    def create(cls, notification_type: str) -> Notification:
        creator = cls._registry.get(notification_type)
        if not creator:
            raise ValueError(f"Unknown notification type: {notification_type}")
        return creator()

NotificationFactory.register("email", EmailNotification)
NotificationFactory.register("sms", SMSNotification)
```

### 4. Abstract Factory (Bonus)
- **Intent:** Create *families* of related objects that must work together (e.g., `StripeClient` + `StripeWebhookVerifier` vs `RazorpayClient` + `RazorpayWebhookVerifier`).
- **When to use:** Multi-vendor integrations or multi-cloud SDK layers (AWS vs GCP storage + queue + secrets).

---

## Part II: Structural Patterns

### 5. Adapter
- **Intent:** Wrap an incompatible interface to match the contract your application expects.
- **When to use:** Integrating legacy APIs or third-party SDKs (Stripe, Twilio, SendGrid) without leaking vendor types into domain logic.
- **Tradeoff:** Extra wrapper class; keep it thin (no business rules inside adapters).

```python
class LegacyPrinter:
    def print_text(self, text: str) -> None:
        print(f"Legacy: {text}")

class ModernPrinterAdapter:
    def __init__(self, legacy: LegacyPrinter):
        self._legacy = legacy

    def print_payload(self, data: dict) -> None:
        self._legacy.print_text(str(data.get("text", "")))
```

### 6. Facade
- **Intent:** Expose one simple high-level entry point over a complex subsystem.
- **When to use:** Service/orchestrator classes (`ParkingLot`, `TaskManager`, checkout flows) that coordinate repositories, cache, events, and payments.
- **Tradeoff:** Can accidentally turn into a **God Object** if you dump all domain logic inside it instead of delegating.

```python
class CPU:
    def freeze(self) -> None: print("CPU freezing")

class Memory:
    def load(self) -> None: print("Memory loading")

class ComputerFacade:
    def __init__(self):
        self._cpu = CPU()
        self._memory = Memory()

    def start(self) -> None:
        self._cpu.freeze()
        self._memory.load()
```

### 7. Proxy
- **Intent:** Stand in front of a real object with the same interface to control access, cache, rate-limit, lazy-load, or log.
- **Real-world examples:** API Gateway, Reverse Proxy (Nginx), ORM lazy proxies, Python `unittest.mock`, caching proxy.

```python
from abc import ABC, abstractmethod

class Account(ABC):
    @abstractmethod
    def withdraw(self, amount: float) -> None:
        pass

class RealAccount(Account):
    def withdraw(self, amount: float) -> None:
        print(f"Withdrew {amount}")

class AuthProxy(Account):
    def __init__(self, real: Account, role: str):
        self._real = real
        self._role = role

    def withdraw(self, amount: float) -> None:
        if self._role != "ADMIN":
            raise PermissionError("Admin role required")
        self._real.withdraw(amount)
```

### 8. Decorator
- **Intent:** Layer additional responsibilities dynamically around an object sharing the same interface.
- **When to use:** Cross-cutting concerns — retries, logging, metrics, peak-hour pricing multiplier, multi-channel notifications.
- **Python bonus:** Function decorators (`@lru_cache`, FastAPI `@app.get`, auth middleware) are built-in language features.

```python
from abc import ABC, abstractmethod

class Notifier(ABC):
    @abstractmethod
    def send(self, message: str) -> None:
        pass

class EmailNotifier(Notifier):
    def send(self, message: str) -> None:
        print(f"Email: {message}")

class SlackNotifierDecorator(Notifier):
    def __init__(self, wrapped: Notifier):
        self._wrapped = wrapped

    def send(self, message: str) -> None:
        self._wrapped.send(message)
        print(f"Slack: {message}")
```

### 9. Composite
- **Intent:** Treat leaf items and tree containers uniformly.
- **Real-world examples:** File systems, nested tasks/subtasks, React component trees, permission groups.

```python
from abc import ABC, abstractmethod

class FileSystemItem(ABC):
    @abstractmethod
    def show(self, indent: int = 0) -> None:
        pass

class File(FileSystemItem):
    def __init__(self, name: str):
        self.name = name

    def show(self, indent: int = 0) -> None:
        print("  " * indent + f"File: {self.name}")

class Directory(FileSystemItem):
    def __init__(self, name: str):
        self.name = name
        self.children: list[FileSystemItem] = []

    def add(self, item: FileSystemItem) -> None:
        self.children.append(item)

    def show(self, indent: int = 0) -> None:
        print("  " * indent + f"Dir: {self.name}")
        for child in self.children:
            child.show(indent + 1)
```

### 10. Repository (Architectural Pattern — High Interview Value)
- **Intent:** Abstract persistence behind collection-like interfaces so domain logic never imports SQL/ORM code.
- **When to use:** Almost every backend LLD interview where storage may be in-memory first and Postgres/Redis later.

```python
from abc import ABC, abstractmethod
from typing import Optional

class UserRepository(ABC):
    @abstractmethod
    def get_by_id(self, user_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    def save(self, user: dict) -> None:
        pass

class InMemoryUserRepository(UserRepository):
    def __init__(self):
        self._data: dict[str, dict] = {}

    def get_by_id(self, user_id: str) -> Optional[dict]:
        return self._data.get(user_id)

    def save(self, user: dict) -> None:
        self._data[user["id"]] = user
```

---

## Part III: Behavioral Patterns

### 11. Strategy
- **Intent:** Encapsulate interchangeable algorithms behind a shared interface.
- **When to use:** Pricing rules (hourly/daily/peak), rate-limiting algorithms, sorting/spot allocation policies, payment processors.
- **When NOT to use:** If there are only 2 trivial branches that rarely change, a plain function or dict of callables is cleaner than creating 3 classes.

```python
from abc import ABC, abstractmethod

class ShippingStrategy(ABC):
    @abstractmethod
    def calculate(self, weight_kg: float) -> float:
        pass

class AirShipping(ShippingStrategy):
    def calculate(self, weight_kg: float) -> float:
        return weight_kg * 5.0

class GroundShipping(ShippingStrategy):
    def calculate(self, weight_kg: float) -> float:
        return weight_kg * 2.0
```

### 12. Observer (Pub/Sub)
- **Intent:** Notify multiple subscribers automatically when state changes without coupling publisher to concrete listeners.
- **When to use:** Parking display boards, audit logs, webhook dispatch, React state/Context subscriptions, RxJS/EventEmitter.
- **Concurrency pitfall:** **Never invoke observers while holding an internal mutex** — snapshot the subscriber list under lock, release the lock, then notify (avoids deadlocks and slow listeners stalling writers).

```python
import threading
from typing import Callable

class EventBus:
    def __init__(self):
        self._lock = threading.Lock()
        self._listeners: list[Callable[[str], None]] = []

    def subscribe(self, listener: Callable[[str], None]) -> None:
        with self._lock:
            self._listeners.append(listener)

    def publish(self, event: str) -> None:
        with self._lock:
            snapshot = list(self._listeners)
        for listener in snapshot:
            listener(event)
```

### 13. State
- **Intent:** Vary an object's behavior based on its current lifecycle state, isolating transition rules per state.
- **When to use:** Complex workflows with state-specific rules & side effects (Task status, Order lifecycle, Vending Machine, Elevator).
- **Tradeoff vs Transition Table:** For simple graphs with no per-state behavior, a `dict[State, set[State]]` is far less boilerplate than N state classes.

```python
from abc import ABC, abstractmethod

class SwitchState(ABC):
    @abstractmethod
    def press(self, switch: "LightSwitch") -> None:
        pass

class OffState(SwitchState):
    def press(self, switch: "LightSwitch") -> None:
        print("Turning ON")
        switch.state = OnState()

class OnState(SwitchState):
    def press(self, switch: "LightSwitch") -> None:
        print("Turning OFF")
        switch.state = OffState()

class LightSwitch:
    def __init__(self):
        self.state: SwitchState = OffState()

    def press(self) -> None:
        self.state.press(self)
```

### 14. Command
- **Intent:** Turn a request into a standalone object to support queueing, retries, auditing, or undo/redo.
- **Real-world examples:** Undo/redo stacks in editors, Celery/background jobs, Saga compensating actions.

```python
from abc import ABC, abstractmethod

class Command(ABC):
    @abstractmethod
    def execute(self) -> None: pass
    @abstractmethod
    def undo(self) -> None: pass

class Light:
    def __init__(self): self.is_on = False
    def on(self) -> None: self.is_on = True
    def off(self) -> None: self.is_on = False

class TurnOnCommand(Command):
    def __init__(self, light: Light):
        self._light = light

    def execute(self) -> None: self._light.on()
    def undo(self) -> None: self._light.off()
```

### 15. Template Method
- **Intent:** Fix the algorithm skeleton in a base class and let subclasses fill in specific steps.
- **Tradeoff:** Relies on inheritance; prefer **Strategy** (composition) if steps need to change independently at runtime.

```python
from abc import ABC, abstractmethod

class DataImporter(ABC):
    def import_data(self) -> None:
        raw = self.read()
        records = self.parse(raw)
        self.save(records)

    @abstractmethod
    def read(self) -> str: pass

    @abstractmethod
    def parse(self, raw: str) -> list[str]: pass

    def save(self, records: list[str]) -> None:
        print(f"Saved {len(records)} records")
```

### 16. Iterator
- **Intent:** Traverse a collection sequentially without exposing internal storage.
- **Python bonus:** Implementing `__iter__` with a generator (`yield`) gives lazy O(1)-memory iteration out of the box.

```python
class Playlist:
    def __init__(self, songs: list[str]):
        self._songs = songs

    def __iter__(self):
        for song in self._songs:
            yield song
```

### 17. Chain of Responsibility
- **Intent:** Pass a request through a pipeline of handlers until handled, rejected, or completed.
- **Real-world examples:** FastAPI/Express/Django middleware, Axios interceptors, auth → rate-limit → validation → controller pipelines.

```python
from abc import ABC, abstractmethod
from typing import Optional

class Middleware(ABC):
    def __init__(self, next_handler: Optional["Middleware"] = None):
        self._next = next_handler

    def handle(self, request: dict) -> bool:
        if not self.process(request):
            return False
        return self._next.handle(request) if self._next else True

    @abstractmethod
    def process(self, request: dict) -> bool:
        pass
```

---

## Quick Pattern Cheat Sheet (For LLD Interviews)

| Problem | Pattern(s) to Reach For |
| :--- | :--- |
| Parking Lot | Strategy (pricing, allocation), Observer (display board), Factory (vehicles) |
| Task Management | State (workflow), Observer (audit log), Builder (task creation), Repository |
| Rate Limiter | Strategy (algorithms), Factory + Registry, Proxy/Middleware |
| Notification System | Factory + Strategy (channels), Decorator (retry/logging), Queue/Command |
| Splitwise / Expense | Strategy (equal/exact/percent split), Command (undo/audit), Observer |
| Elevator System | State (idle/moving/maintenance), Strategy (scheduling), Observer (floor buttons) |
