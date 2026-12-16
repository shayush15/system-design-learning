# Low-Level Design (LLD) Revision Handbook - Index

Welcome to your LLD Revision Handbook. This handbook contains concise summaries, core concepts, design patterns, and principles for rapid revision before Senior Software Engineer interviews.

## 📚 Table of Contents

- [Chapter 1: Core OOP Concepts & Principles](chapter-01-oop.md)
  - Building Blocks (Class, Object, Constructor, Enum, Access Modifiers, Interface, Abstract Class)
  - The Four Pillars of OOP (Encapsulation, Abstraction, Inheritance, Polymorphism)
  - Class Relationships (Association, Aggregation, Composition, Dependency)

- [Chapter 2: Design Patterns](chapter-02-patterns.md)
  - Creational Patterns (Singleton, Builder, Factory Method)
  - Structural Patterns (Adapter, Facade, Proxy, Decorator, Composite)
  - Behavioral Patterns (Strategy, Observer, State, Command, Template Method, Iterator, Chain of Responsibility)

- [Chapter 3: Design Principles & Best Practices](chapter-03-principles.md)
  - SOLID Principles
  - DRY, KISS, YAGNI
  - Law of Demeter, Coupling & Cohesion, Separation of Concerns, Composition over Inheritance

---

## 🛠️ How to Compile into a Single PDF Handbook

To merge all chapters into a single PDF revision book using Pandoc:

```bash
pandoc Prep/System Design/system-design-learning/handbook/chapter-01-oop.md \
       Prep/System Design/system-design-learning/handbook/chapter-02-patterns.md \
       Prep/System Design/system-design-learning/handbook/chapter-03-principles.md \
       -o LLD_Revision_Handbook.pdf --pdf-engine=xelatex --toc
```
