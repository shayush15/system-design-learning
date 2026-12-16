# Chapter 2: Design Patterns

## Part I: Creational Patterns

### 1. Singleton
- **Explanation:** Ensures a class has only one instance globally and provides a single global access point to it. Useful for database connections, configuration managers, or loggers.
- **Python Example:**
  ```python
  import threading

  class DatabaseConnection:
      _instance = None
      _lock = threading.Lock()

      def __new__(cls):
          if not cls._instance:
              with cls._lock:
                  if not cls._instance:
                      cls._instance = super().__new__(cls)
          return cls._instance
  ```

### 2. Builder
- **Explanation:** Simplifies the construction of complex objects step-by-step, especially when an object requires many optional parameters or configurations.
- **Python Example:**
  ```python
  class Burger:
      def __init__(self):
          self.bun = None
          self.patty = None
          self.cheese = False

  class BurgerBuilder:
      def __init__(self):
          self.burger = Burger()
      def add_bun(self, bun: str):
          self.burger.bun = bun
          return self
      def add_patty(self, patty: str):
          self.burger.patty = patty
          return self
      def add_cheese(self):
          self.burger.cheese = True
          return self
      def build(self) -> Burger:
          return self.burger

  # Usage:
  my_burger = BurgerBuilder().add_bun("Sesame").add_patty("Beef").add_cheese().build()
  ```

### 3. Factory Method
- **Explanation:** Provides an interface for creating objects in a superclass, but allows subclasses or factory methods to decide which specific class to instantiate.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class Notification(ABC):
      @abstractmethod
      def send(self, message: str): pass

  class EmailNotification(Notification):
      def send(self, message: str): print(f"Sending Email: {message}")

  class SMSNotification(Notification):
      def send(self, message: str): print(f"Sending SMS: {message}")

  class NotificationFactory:
      @staticmethod
      def create_notification(notification_type: str) -> Notification:
          if notification_type == "email":
              return EmailNotification()
          elif notification_type == "sms":
              return SMSNotification()
          raise ValueError("Unknown type")
  ```

---

## Part II: Structural Patterns

### 4. Adapter
- **Explanation:** Acts as a bridge between two incompatible interfaces, allowing classes to work together that normally couldn't due to mismatched method signatures.
- **Python Example:**
  ```python
  class OldPrinter:
      def print_old(self, text: str): print(f"Old: {text}")

  class ModernPrinter:
      def print_new(self, data: dict): pass

  class PrinterAdapter(ModernPrinter):
      def __init__(self, old_printer: OldPrinter):
          self.old_printer = old_printer
      def print_new(self, data: dict):
          text = data.get("text", "")
          self.old_printer.print_old(text)
  ```

### 5. Facade
- **Explanation:** Provides a simplified, high-level interface to a complex subsystem or a group of classes, making it easier for clients to use.
- **Python Example:**
  ```python
  class CPU:
      def freeze(self): print("CPU Freezing...")
  class Memory:
      def load(self): print("Memory Loading...")

  class ComputerFacade:
      def __init__(self):
          self.cpu = CPU()
          self.memory = Memory()
      def start_computer(self):
          self.cpu.freeze()
          self.memory.load()
  ```

### 6. Proxy
- **Explanation:** Provides a placeholder or surrogate object for another object to control access, add security, or lazy-load resources.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class BankAccount(ABC):
      @abstractmethod
      def withdraw(self, amount: float): pass

  class RealBankAccount(BankAccount):
      def withdraw(self, amount: float): print(f"Withdrawn {amount}")

  class SecurityProxy(BankAccount):
      def __init__(self, real_account: RealBankAccount, role: str):
          self.real_account = real_account
          self.role = role
      def withdraw(self, amount: float):
          if self.role != "ADMIN":
              raise PermissionError("Access Denied")
          self.real_account.withdraw(amount)
  ```

### 7. Decorator
- **Explanation:** Dynamically adds new behaviors or responsibilities to an object by wrapping it inside decorator classes that share the same interface.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class Notifier(ABC):
      @abstractmethod
      def send(self, message: str): pass

  class BasicNotifier(Notifier):
      def send(self, message: str): print(f"Sending message: {message}")

  class SlackDecorator(Notifier):
      def __init__(self, notifier: Notifier):
          self.notifier = notifier
      def send(self, message: str):
          self.notifier.send(message)
          print(f"Also sending via Slack: {message}")
  ```

### 8. Composite
- **Explanation:** Allows clients to treat individual objects and compositions of objects (trees) uniformly.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class FileSystemItem(ABC):
      @abstractmethod
      def show_details(self): pass

  class File(FileSystemItem):
      def __init__(self, name: str): self.name = name
      def show_details(self): print(f"File: {self.name}")

  class Directory(FileSystemItem):
      def __init__(self, name: str):
          self.name = name
          self.children = []
      def add(self, item: FileSystemItem): self.children.append(item)
      def show_details(self):
          print(f"Directory: {self.name}")
          for child in self.children: child.show_details()
  ```

---

## Part III: Behavioral Patterns

### 9. Strategy
- **Explanation:** Encapsulates a family of algorithms into separate classes, making them interchangeable at runtime without modifying the client code.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class ShippingStrategy(ABC):
      @abstractmethod
      def calculate(self, weight: float) -> float: pass

  class AirShipping(ShippingStrategy):
      def calculate(self, weight: float) -> float: return weight * 5.0

  class GroundShipping(ShippingStrategy):
      def calculate(self, weight: float) -> float: return weight * 2.0
  ```

### 10. Observer
- **Explanation:** Establishes a one-to-many dependency between objects so that when one object changes state, all its dependents are notified automatically.
- **Python Example:**
  ```python
  class EventManager:
      def __init__(self):
          self.listeners = []
      def subscribe(self, listener): self.listeners.append(listener)
      def notify(self, event: str):
          for l in self.listeners: l(event)
  ```

### 11. State
- **Explanation:** Allows an object to alter its internal behavior dynamically when its underlying state changes, avoiding massive conditional state checks.
- **Python Example:**
  ```python
  class State(ABC):
      @abstractmethod
      def press_button(self, context): pass

  class OffState(State):
      def press_button(self, context):
          print("Turning On...")
          context.state = OnState()

  class OnState(State):
      def press_button(self, context):
          print("Turning Off...")
          context.state = OffState()
  ```

### 12. Command
- **Explanation:** Encapsulates a request as an object, allowing you to parameterize methods with different requests, queue operations, or support undoable actions.
- **Python Example:**
  ```python
  class Command(ABC):
      @abstractmethod
      def execute(self): pass

  class TurnOnLightCommand(Command):
      def __init__(self, light): self.light = light
      def execute(self): self.light.turn_on()
  ```

### 13. Template Method
- **Explanation:** Defines the skeleton of an algorithm in a base class, deferring specific steps to subclasses without altering the overall algorithm structure.
- **Python Example:**
  ```python
  class DataImporter(ABC):
      def import_data(self):
          self.read_file()
          self.parse_data()
          self.save_to_db()

      @abstractmethod
      def read_file(self): pass
      @abstractmethod
      def parse_data(self): pass
      def save_to_db(self): print("Saved to database.")
  ```

### 14. Iterator
- **Explanation:** Sequentially accesses elements of a collection without exposing its underlying internal data structures (like lists, trees, or graphs).
- **Python Example:**
  ```python
  class Playlist:
      def __init__(self): self.songs = []
      def __iter__(self): return iter(self.songs)
  ```

### 15. Chain of Responsibility
- **Explanation:** Passes a request along a chain of potential handlers until one of them handles the request or it reaches the end of the chain.
- **Python Example:**
  ```python
  class Handler(ABC):
      def __init__(self, next_handler=None): self.next_handler = next_handler
      def handle(self, request: str):
          if self.next_handler: self.next_handler.handle(request)
  ```
