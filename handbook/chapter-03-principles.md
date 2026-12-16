# Chapter 3: Design Principles & Best Practices

## 1. SOLID Principles

### S - Single Responsibility Principle (SRP)
- **Explanation:** A class should have only one reason to change, meaning it should encapsulate only one specific responsibility or business function. Mixing multiple concerns (e.g., database logic inside a domain model) leads to fragile code.
- **Senior Interview Focus:** Explain how violating SRP causes high coupling and fragile unit tests. Emphasize domain-driven design separation.
- **Python Example:**
  ```python
  # Bad: Handles both user validation and persistence
  class User:
      def __init__(self, name: str): self.name = name
      def save_to_database(self): pass

  # Good: Separated into distinct classes
  class User:
      def __init__(self, name: str): self.name = name

  class UserRepository:
      def save(self, user: User): pass
  ```

### O - Open/Closed Principle (OCP)
- **Explanation:** Software entities (classes, modules, functions) should be open for extension, but closed for modification. You should be able to add new functionality without altering existing, tested code.
- **Senior Interview Focus:** Use the Strategy or Factory pattern to demonstrate how adding a new algorithm or payment method requires zero changes to core execution services.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class DiscountStrategy(ABC):
      @abstractmethod
      def apply_discount(self, amount: float) -> float: pass

  class VIPDiscount(DiscountStrategy):
      def apply_discount(self, amount: float) -> float: return amount * 0.8
  ```

### L - Liskov Substitution Principle (LSP)
- **Explanation:** Objects of a superclass should be replaceable with objects of its subclasses without breaking application correctness. Subclasses must honor the contract of the base class.
- **Senior Interview Focus:** Highlight classic pitfalls like the Circle-Ellipse problem or throwing `NotImplementedError` unexpectedly in subclasses.

### I - Interface Segregation Principle (ISP)
- **Explanation:** A client should never be forced to implement an interface that it doesn't use. Instead of one fat interface, prefer many small, client-specific interfaces.
- **Senior Interview Focus:** Discuss how fat interfaces pollute client code with unused stub methods.

### D - Dependency Inversion Principle (DIP)
- **Explanation:** High-level modules should not depend on low-level modules; both should depend on abstractions (interfaces). Furthermore, abstractions should not depend on details.
- **Senior Interview Focus:** Essential for testability. Discuss dependency injection containers and mocking persistence layers.
- **Python Example:**
  ```python
  class MessageSender(ABC):
      @abstractmethod
      def send(self, msg: str): pass

  class EmailSender(MessageSender):
      def send(self, msg: str): print(f"Sending Email: {msg}")

  class NotificationService:
      def __init__(self, sender: MessageSender):
          self.sender = sender # Depends on abstraction
  ```

---

## 2. DRY, KISS, and YAGNI

- **DRY (Don't Repeat Yourself):** Every piece of knowledge or logic must have a single, unambiguous representation within a system. Duplicated code leads to maintenance nightmares when bugs need patching across multiple places.
- **KISS (Keep It Simple, Stupid):** Avoid unnecessary architectural over-engineering. Simple code is easier to read, test, and debug.
- **YAGNI (You Aren't Gonna Need It):** Do not build features, abstractions, or flexibility layers before they are strictly needed. Premature abstraction adds unnecessary cognitive overhead.
- **Senior Interview Focus:** Balance between writing extensible code (OCP) and over-engineering (YAGNI). Explain that senior engineers design for foreseeable change, not hypothetical futures.

---

## 3. Architectural & Design Concepts

### Law of Demeter (Principle of Least Knowledge)
- **Explanation:** An object should assume as little as possible about the structure or properties of other types. Avoid method chaining like `obj.getA().getB().doSomething()`.

### Coupling and Cohesion
- **Coupling:** The degree of direct knowledge or dependency between separate modules. Aim for **low coupling** so changes in one module do not ripple across others.
- **Cohesion:** The degree to which elements inside a single module or class belong together. Aim for **high cohesion** (focused classes with a single clear purpose).

### Separation of Concerns
- **Explanation:** Dividing a program into distinct layers (e.g., Presentation layer, Business Logic layer, Data Access layer) so each tier focuses entirely on its own domain.

### Composing Object Principles
- **Explanation:** Favor **object composition** (having instances of other classes inside an object) over **class inheritance** (subclassing). Inheritance introduces rigid, compile-time hierarchies, whereas composition allows dynamic behavior changes at runtime.
- **Senior Interview Focus:** State clearly that inheritance creates tight coupling between parent and child classes, while composition promotes decoupled, pluggable architectures.
