# Chapter 1: Core OOP Concepts & Principles

## 1. What is Object-Oriented Programming?
OOP is a programming paradigm centered around **objects** (which bundle state and behavior) rather than actions or logic. It models real-world entities to improve modularity, reusability, and maintainability.

---

## Part I: Building Blocks

### 1. Class
- Blueprint or template from which individual objects are created. Defines attributes (variables) and methods (functions).
- **Python Example:**
  ```python
  class Dog:
      def __init__(self, name: str):
          self.name = name
  ```

### 2. Object
- An instance of a class containing allocated memory and specific state values.
- **Python Example:** `my_dog = Dog("Buddy")`

### 3. Constructor
- Special method (`__init__` in Python) invoked automatically when an object is instantiated, used to initialize state.

### 4. Enum
- A set of named symbolic constants representing discrete choices/states.
- **Python Example:**
  ```python
  from enum import Enum, auto

  class Status(Enum):
      ACTIVE = auto()
      INACTIVE = auto()
  ```

### 5. Access Modifiers
- Keywords or conventions restricting visibility of class members.
- **Python Conventions:** Public (`self.name`), Protected (`self._name`), Private (`self.__name`).

### 6. Interface
- Contract defining a set of methods that a class must implement without providing implementation details.
- **Python Example:**
  ```python
  from abc import ABC, abstractmethod

  class Drawable(ABC):
      @abstractmethod
      def draw(self) -> None:
          pass
  ```

### 7. Abstract Class
- A class that cannot be instantiated directly and can contain both abstract methods (without body) and concrete methods.

---

## Part II: The Four Pillars of OOP

### 8. Encapsulation
- Bundling data and methods into a single unit while hiding internal state via access restrictions.
- **Python Example:**
  ```python
  class BankAccount:
      def __init__(self, owner: str, balance: float):
          self.owner = owner
          self.__balance = balance  # Private

      def deposit(self, amount: float) -> None:
          if amount > 0:
              self.__balance += amount

      def get_balance(self) -> float:
          return self.__balance
  ```

### 9. Abstraction
- Hiding complex implementation details and exposing only necessary behavior through interfaces/abstract classes.

### 10. Inheritance
- Mechanism where a child class acquires attributes and methods of a parent class to promote code reuse.
- **Python Example:**
  ```python
  class Animal:
      def __init__(self, name: str):
          self.name = name
      def speak(self) -> str:
          raise NotImplementedError

  class Cat(Animal):
      def speak(self) -> str:
          return f"{self.name} says Meow!"
  ```

### 11. Polymorphism
- Ability of different classes to implement methods with the same signature but distinct behaviors.
- **Python Example:**
  ```python
  def make_it_speak(animal: Animal):
      print(animal.speak())
  ```

---

## Part III: Class Relationships

### 12. Association
- A general "uses-a" relationship between independent classes where one object uses another.

### 13. Aggregation
- A weak "has-a" relationship representing a whole-part structure where the child can exist independently of the parent container.
- **Python Example:**
  ```python
  class Professor:
      def __init__(self, name: str):
          self.name = name

  class Department:
      def __init__(self, name: str, profs: list[Professor]):
          self.name = name
          self.profs = profs
  ```

### 14. Composition
- A strict "has-a" relationship where the child cannot exist independently of the parent (lifecycle dependency).
- **Python Example:**
  ```python
  class Room:
      def __init__(self, name: str):
          self.name = name

  class House:
      def __init__(self):
          self.rooms = [Room("Kitchen"), Room("Bedroom")]  # Rooms die with House
  ```

### 15. Dependency
- A transient "uses-a" relationship where a change in one class may affect another class (e.g., method parameter).
