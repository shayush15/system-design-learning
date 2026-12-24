# Chapter 1: Core OOP Concepts & Python Nuances

## 1. What is Object-Oriented Programming?
OOP models a system around **objects** that bundle state (data) and behavior (methods) to improve modularity, encapsulation, reusability, and testability.

> **Senior Python Interview Tip:** Python is multi-paradigm — don't force Java-style ceremony where a `@dataclass`, `Protocol`, closure, or pure function is simpler and clearer. Interviewers look for **modeling judgment**, not just textbook syntax.

---

## Part I: Building Blocks

### 1. Class & Object
- **Class:** Blueprint defining attributes and behavior.
- **Object:** Concrete instance allocated in memory with its own state.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Coordinate:
    lat: float
    lng: float

hq = Coordinate(12.9716, 77.5946)
```

> **When to use `@dataclass`:** Value objects, DTOs, configs, and domain records. Set `frozen=True` for immutability (hashable, thread-safe to share). Add `slots=True` (Python 3.10+) to lower memory overhead and prevent accidental dynamic attribute typos.

### 2. Constructor (`__init__` vs `__new__`)
- `__new__(cls, ...)`: Allocates and returns the new instance (rarely overridden; used for immutable subclasses or singletons).
- `__init__(self, ...)`: Initializes instance state on the already-created object.

### 3. Enum
Represents a closed set of named symbolic constants — prevents "magic string" bugs and makes state machines explicit.

```python
from enum import Enum

class OrderStatus(Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"
```

> **Tip:** Prefer explicit string values (`"PENDING"`) over `auto()` for enums serialized to JSON, databases, or logs so renaming/reordering members never breaks stored data.

### 4. Access Modifiers (Python Reality Check)
Python has **no compiler-enforced `private`/`protected` keywords**:

| Syntax | Convention | Actual Runtime Behavior |
| :--- | :--- | :--- |
| `self.name` | Public | Accessible everywhere |
| `self._name` | Protected / internal | Convention only; warns readers not to depend on it |
| `self.__name` | "Private" | **Name-mangling** to `_ClassName__name` (avoids subclass collisions, *not* real security) |

Use `@property` when you want validated attribute access without breaking callers.

### 5. Interface (`ABC` vs `typing.Protocol`)
Python offers two ways to define contracts:

- **`ABC` (Nominal typing):** Subclasses must explicitly inherit from the base class. Best when you want shared base logic or runtime instantiation checks.
- **`Protocol` (Structural / duck typing):** Any class implementing the required methods matches automatically — great for decoupling adapters and tests.

```python
from abc import ABC, abstractmethod
from typing import Protocol

class PaymentGatewayABC(ABC):
    @abstractmethod
    def charge(self, amount: float) -> bool:
        pass

class NotifierProtocol(Protocol):
    def send(self, recipient: str, message: str) -> None: ...
```

### 6. Abstract Class
Cannot be instantiated directly and may mix **abstract methods** (must be overridden) with **concrete shared methods** (template logic).

---

## Part II: The Four Pillars of OOP

### 7. Encapsulation
Bundle state with the invariants that protect it. Expose **intent-revealing methods** (`withdraw`, `deposit`) instead of raw setters (`set_balance`).

```python
from decimal import Decimal

class BankAccount:
    def __init__(self, owner: str, initial_balance: Decimal = Decimal("0")):
        if initial_balance < 0:
            raise ValueError("Initial balance cannot be negative")
        self.owner = owner
        self._balance = initial_balance

    @property
    def balance(self) -> Decimal:
        return self._balance

    def deposit(self, amount: Decimal) -> None:
        if amount <= 0:
            raise ValueError("Deposit must be positive")
        self._balance += amount

    def withdraw(self, amount: Decimal) -> None:
        if amount <= 0 or amount > self._balance:
            raise ValueError("Invalid withdrawal amount")
        self._balance -= amount
```

> **Senior insight:** Notice `Decimal` instead of `float` for money (`0.1 + 0.2 != 0.3` in IEEE 754 floats). Always mention this in payment/billing/pricing interviews.

### 8. Abstraction
Hide internal mechanics behind a clean contract so callers depend on *what* a component does, not *how*.
- Example: `IStorage.get/set` hides whether rate-limit counters live in memory, Redis, or DynamoDB.

### 9. Inheritance
Child classes reuse and extend parent behavior (`is-a`).
- Python supports multiple inheritance resolved via **C3 Linearization (MRO)** — inspect with `ClassName.__mro__`.
- **Pitfall:** Deep inheritance trees create fragile base-class bugs (changing a parent silently breaks children). Prefer shallow hierarchies (1–2 levels) or **composition**.

```python
class Animal:
    def __init__(self, name: str):
        self.name = name

    def speak(self) -> str:
        raise NotImplementedError("Subclasses must implement speak()")

class Cat(Animal):
    def speak(self) -> str:
        return f"{self.name} says Meow!"
```

### 10. Polymorphism
Callers interact through a common interface; each concrete type executes its own behavior.
- **Subtype polymorphism:** `def notify(channel: Notification): channel.send(msg)`
- **Duck typing:** Any object implementing `.send(msg)` works in Python.
- **Ad-hoc / operator overloading:** `__eq__`, `__lt__`, `__len__`, `__iter__`.

---

## Part III: Class Relationships

| Relationship | Phrase | Lifecycle Coupling | Example |
| :--- | :--- | :--- | :--- |
| **Association** | "knows-a" / "uses-a" | Independent | `Driver` ↔ `Car` |
| **Aggregation** | Weak "has-a" | Child outlives parent | `Department` ◇→ `Professor` |
| **Composition** | Strong "has-a" | Child dies with parent | `House` ◆→ `Room`, `ParkingFloor` ◆→ `ParkingSpot` |
| **Dependency** | Transient "uses" | Method parameter / local var | `ParkingLot.checkout(..., strategy: PricingStrategy)` |
| **Inheritance** | "is-a" | Tightest coupling | `Car` → `Vehicle` |

```python
# Aggregation: Professor is passed in and exists independently
class Professor:
    def __init__(self, name: str):
        self.name = name

class Department:
    def __init__(self, name: str, professors: list[Professor]):
        self.name = name
        self.professors = professors

# Composition: Rooms are created and owned exclusively by House
class Room:
    def __init__(self, name: str):
        self.name = name

class House:
    def __init__(self):
        self._rooms = [Room("Kitchen"), Room("Bedroom")]
```

> **Quick Interview Tip:** When drawing UML class diagrams, explicitly call out **why** you chose composition (e.g., `ParkingLot` owns `ParkingFloor`s) vs aggregation (e.g., `Task` references `User`) — it signals senior-level domain modeling.
