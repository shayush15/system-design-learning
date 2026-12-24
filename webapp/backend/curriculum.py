"""Full 00-18 System Design & LLD curriculum structure mapped to local study notes."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

BASE_URL = "https://algomaster.io/learn/low-level-design"


@dataclass(frozen=True)
class TopicDef:
    slug: str
    title: str
    section_id: str
    section_title: str
    kind: str = "concept"  # guide | concept | pattern | quiz | exercise | problem
    subgroup: Optional[str] = None
    phase: str = "foundations"  # foundations | interview-questions
    is_new: bool = False
    ref_slug: Optional[str] = None
    problem_dir: Optional[str] = None  # relative to system-design-learning/
    handbook_file: Optional[str] = None  # relative to system-design-learning/
    handbook_heading: Optional[str] = None  # optional exact ### heading to extract
    summary: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def reference_url(self) -> Optional[str]:
        return f"{BASE_URL}/{self.ref_slug}" if self.ref_slug else None


def _t(
    slug: str,
    title: str,
    section_id: str,
    section_title: str,
    *,
    kind: str = "concept",
    subgroup: Optional[str] = None,
    phase: str = "foundations",
    is_new: bool = False,
    ref_slug: Optional[str] = None,
    problem_dir: Optional[str] = None,
    handbook_file: Optional[str] = None,
    handbook_heading: Optional[str] = None,
    summary: str = "",
    tags: tuple[str, ...] = (),
) -> TopicDef:
    return TopicDef(
        slug=slug,
        title=title,
        section_id=section_id,
        section_title=section_title,
        kind=kind,
        subgroup=subgroup,
        phase=phase,
        is_new=is_new,
        ref_slug=ref_slug or slug,
        problem_dir=problem_dir,
        handbook_file=handbook_file,
        handbook_heading=handbook_heading,
        summary=summary,
        tags=tags,
    )


SECTIONS: list[dict] = [
    {"id": "00", "title": "00. Welcome", "phase": "foundations"},
    {"id": "01", "title": "01. LLD Introduction", "phase": "foundations"},
    {"id": "02", "title": "02. Must-Know Concepts", "phase": "foundations"},
    {"id": "03", "title": "03. OOP Fundamentals", "phase": "foundations"},
    {"id": "04", "title": "04. Class Relationships", "phase": "foundations"},
    {"id": "05", "title": "05. Design Principles", "phase": "foundations"},
    {"id": "06", "title": "06. SOLID Principles", "phase": "foundations"},
    {"id": "07", "title": "07. UML", "phase": "foundations"},
    {"id": "08", "title": "08. Design Patterns", "phase": "foundations"},
    {"id": "09", "title": "09. LLD Interview Tips", "phase": "foundations"},
    {"id": "10", "title": "10. Games & Puzzles", "phase": "interview-questions"},
    {"id": "11", "title": "11. Data Structures & Search", "phase": "interview-questions"},
    {"id": "12", "title": "12. Managing States", "phase": "interview-questions"},
    {"id": "13", "title": "13. Management Systems", "phase": "interview-questions"},
    {"id": "14", "title": "14. Social & Content Platforms", "phase": "interview-questions"},
    {"id": "15", "title": "15. Communication & Messaging", "phase": "interview-questions"},
    {"id": "16", "title": "16. Financial & Payment Systems", "phase": "interview-questions"},
    {"id": "17", "title": "17. E-commerce & Booking Systems", "phase": "interview-questions"},
    {"id": "18", "title": "18. Developer Tools & Infrastructure", "phase": "interview-questions"},
]

TOPICS: list[TopicDef] = [
    # 00. Welcome
    _t("course-introduction", "Course Introduction", "00", "00. Welcome", kind="guide", handbook_file="README.md", summary="Repository overview, study workflow, and full-stack interview focus."),
    _t("course-roadmap", "LLD Roadmap", "00", "00. Welcome", kind="guide", summary="Recommended study order for a 7+ YOE Python + React developer."),
    _t("join-community", "Join the Community", "00", "00. Welcome", kind="guide", summary="Study links, mock interview tips, and progress checklist."),

    # 01. LLD Introduction
    _t("how-to-learn-lld", "How to Learn LLD?", "01", "01. LLD Introduction", kind="guide", is_new=True, summary="Deliberate practice loop: model → code → break with concurrency → review."),
    _t("lld-interview-types", "Types of LLD interviews", "01", "01. LLD Introduction", kind="guide", summary="OOD whiteboard vs Machine Coding vs Refactoring vs Full-Stack API rounds."),

    # 02. Must-Know Concepts
    _t("15-must-know-oop-concepts", "OOP Concepts", "02", "02. Must-Know Concepts", is_new=True, handbook_file="handbook/chapter-01-oop.md", summary="Full Chapter 1: Core OOP building blocks, pillars, Python nuances & relationships."),
    _t("15-must-know-design-patterns", "Design Patterns", "02", "02. Must-Know Concepts", is_new=True, handbook_file="handbook/chapter-02-patterns.md", summary="Full Chapter 2: 17 practical design patterns with Python code and tradeoffs."),
    _t("hld-fundamentals", "HLD Fundamentals (Bonus)", "02", "02. Must-Know Concepts", is_new=True, ref_slug=None, handbook_file="handbook/chapter-04-hld-fundamentals.md", summary="Full Chapter 4: 45-min HLD blueprint, capacity math, CAP/PACELC, caching, outbox & React UX."),

    # 03. OOP Fundamentals
    _t("classes-and-objects", "Classes and Objects", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 1. Class & Object"),
    _t("enums", "Enums", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 3. Enum"),
    _t("interfaces", "Interfaces", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 5. Interface (`ABC` vs `typing.Protocol`)"),
    _t("encapsulation", "Encapsulation", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 7. Encapsulation"),
    _t("abstraction", "Abstraction", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 8. Abstraction"),
    _t("inheritance", "Inheritance", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 9. Inheritance"),
    _t("polymorphism", "Polymorphism", "03", "03. OOP Fundamentals", handbook_file="handbook/chapter-01-oop.md", handbook_heading="### 10. Polymorphism"),
    _t("oop-fundamentals-quiz", "Quiz: OOP Fundamentals", "03", "03. OOP Fundamentals", kind="quiz"),
    _t("oop-fundamentals-exercises", "Exercise: OOP Fundamentals", "03", "03. OOP Fundamentals", kind="exercise"),

    # 04. Class Relationships
    _t("association", "Association", "04", "04. Class Relationships", handbook_file="handbook/chapter-01-oop.md", handbook_heading="## Part III: Class Relationships"),
    _t("aggregation", "Aggregation", "04", "04. Class Relationships", handbook_file="handbook/chapter-01-oop.md", handbook_heading="## Part III: Class Relationships"),
    _t("composition", "Composition", "04", "04. Class Relationships", handbook_file="handbook/chapter-01-oop.md", handbook_heading="## Part III: Class Relationships"),
    _t("dependency", "Dependency", "04", "04. Class Relationships", handbook_file="handbook/chapter-01-oop.md", handbook_heading="## Part III: Class Relationships"),
    _t("realization", "Realization", "04", "04. Class Relationships", summary="Implementing an interface/contract (ABC or Protocol) — UML dashed arrow with hollow triangle."),
    _t("class-relationships-quiz", "Quiz: Class Relationships", "04", "04. Class Relationships", kind="quiz"),
    _t("class-relationships-exercises", "Exercise: Class Relationships", "04", "04. Class Relationships", kind="exercise"),

    # 05. Design Principles
    _t("dry", "DRY Principle", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="## 2. DRY, KISS, and YAGNI"),
    _t("kiss", "KISS Principle", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="## 2. DRY, KISS, and YAGNI"),
    _t("yagni", "YAGNI Principle", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="## 2. DRY, KISS, and YAGNI"),
    _t("lod", "Law of Demeter", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### Law of Demeter (Principle of Least Knowledge)"),
    _t("soc", "Separation of Concerns", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### Separation of Concerns (Layered / Clean Architecture)"),
    _t("coupling-and-cohesion", "Coupling and Cohesion", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### Coupling and Cohesion"),
    _t("composing-objects", "Composing Over Inheritance", "05", "05. Design Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### Composition over Inheritance"),
    _t("design-principles-quiz", "Quiz: Design Principles", "05", "05. Design Principles", kind="quiz"),
    _t("design-principles-exercises", "Exercise: Design Principles", "05", "05. Design Principles", kind="exercise"),

    # 06. SOLID Principles
    _t("srp", "Single Responsibility Principle", "06", "06. SOLID Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### S — Single Responsibility Principle (SRP)"),
    _t("ocp", "Open/Closed Principle", "06", "06. SOLID Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### O — Open/Closed Principle (OCP)"),
    _t("lsp", "Liskov Substitution Principle", "06", "06. SOLID Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### L — Liskov Substitution Principle (LSP)"),
    _t("isp", "Interface Segregation Principle", "06", "06. SOLID Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### I — Interface Segregation Principle (ISP)"),
    _t("dip", "Dependency Inversion Principle", "06", "06. SOLID Principles", handbook_file="handbook/chapter-03-principles.md", handbook_heading="### D — Dependency Inversion Principle (DIP)"),
    _t("solid-principles-quiz", "Quiz: SOLID Principles", "06", "06. SOLID Principles", kind="quiz"),
    _t("solid-principles-exercises", "Exercise: SOLID Principles", "06", "06. SOLID Principles", kind="exercise"),

    # 07. UML
    _t("class-diagram", "Class Diagram", "07", "07. UML"),
    _t("use-case-diagram", "Use Case Diagram", "07", "07. UML"),
    _t("sequence-diagram", "Sequence Diagram", "07", "07. UML"),
    _t("activity-diagram", "Activity Diagram", "07", "07. UML"),
    _t("state-machine-diagram", "State Machine Diagram", "07", "07. UML"),
    _t("uml-quiz", "Quiz: UML", "07", "07. UML", kind="quiz"),

    # 08. Design Patterns
    _t("design-patterns", "Intro to Design Patterns", "08", "08. Design Patterns", kind="guide", handbook_file="handbook/chapter-02-patterns.md"),
    # Creational
    _t("singleton", "Singleton", "08", "08. Design Patterns", kind="pattern", subgroup="Creational", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 1. Singleton"),
    _t("builder", "Builder", "08", "08. Design Patterns", kind="pattern", subgroup="Creational", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 2. Builder"),
    _t("factory-method", "Factory Method", "08", "08. Design Patterns", kind="pattern", subgroup="Creational", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 3. Factory (Method / Registry)"),
    _t("abstract-factory", "Abstract Factory", "08", "08. Design Patterns", kind="pattern", subgroup="Creational", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 4. Abstract Factory (Bonus)"),
    _t("prototype", "Prototype", "08", "08. Design Patterns", kind="pattern", subgroup="Creational"),
    _t("creational-design-patterns-quiz", "Quiz: Creational Design Pattern", "08", "08. Design Patterns", kind="quiz", subgroup="Creational"),
    _t("creational-patterns-exercises", "Exercise: Creational Patterns", "08", "08. Design Patterns", kind="exercise", subgroup="Creational"),
    # Structural
    _t("adapter", "Adapter", "08", "08. Design Patterns", kind="pattern", subgroup="Structural", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 5. Adapter"),
    _t("facade", "Facade", "08", "08. Design Patterns", kind="pattern", subgroup="Structural", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 6. Facade"),
    _t("decorator", "Decorator", "08", "08. Design Patterns", kind="pattern", subgroup="Structural", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 8. Decorator"),
    _t("composite", "Composite", "08", "08. Design Patterns", kind="pattern", subgroup="Structural", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 9. Composite"),
    _t("proxy", "Proxy", "08", "08. Design Patterns", kind="pattern", subgroup="Structural", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 7. Proxy"),
    _t("bridge", "Bridge", "08", "08. Design Patterns", kind="pattern", subgroup="Structural"),
    _t("flyweight", "Flyweight", "08", "08. Design Patterns", kind="pattern", subgroup="Structural"),
    _t("structural-design-patterns-quiz", "Quiz: Structural Design Pattern", "08", "08. Design Patterns", kind="quiz", subgroup="Structural"),
    _t("structural-patterns-exercises", "Exercise: Structural Patterns", "08", "08. Design Patterns", kind="exercise", subgroup="Structural"),
    # Behavioral
    _t("strategy", "Strategy", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 11. Strategy"),
    _t("observer", "Observer", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 12. Observer (Pub/Sub)"),
    _t("iterator", "Iterator", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 16. Iterator"),
    _t("command", "Command", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 14. Command"),
    _t("state", "State", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 13. State"),
    _t("template-method", "Template Method", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 15. Template Method"),
    _t("chain-of-responsibility", "Chain of Responsibility", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 17. Chain of Responsibility"),
    _t("visitor", "Visitor", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral"),
    _t("mediator", "Mediator", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral"),
    _t("memento", "Memento", "08", "08. Design Patterns", kind="pattern", subgroup="Behavioral"),
    _t("behavioral-design-patterns-quiz", "Quiz: Behavioral Design Pattern", "08", "08. Design Patterns", kind="quiz", subgroup="Behavioral"),
    _t("behavioral-patterns-exercises", "Exercise: Behavioral Patterns", "08", "08. Design Patterns", kind="exercise", subgroup="Behavioral"),
    # Additional Patterns
    _t("null-object", "Null Object Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("repository", "Repository Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns", handbook_file="handbook/chapter-02-patterns.md", handbook_heading="### 10. Repository (Architectural Pattern — High Interview Value)"),
    _t("mvc", "MVC Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("dependency-injection", "Dependency Injection Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("specification", "Specification Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("game-loop", "Game Loop Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("thread-pool", "Thread Pool Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("producer-consumer", "Producer Consumer Pattern", "08", "08. Design Patterns", kind="pattern", subgroup="Additional Patterns"),
    _t("additional-patterns-quiz", "Quiz: Additional Patterns", "08", "08. Design Patterns", kind="quiz", subgroup="Additional Patterns"),

    # 09. LLD Interview Tips
    _t("ood-approach", "How to approach OOD Interviews", "09", "09. LLD Interview Tips", kind="guide"),
    _t("machine-coding-approach", "How to approach Machine Coding Interviews", "09", "09. LLD Interview Tips", kind="guide"),
    _t("identifying-entities", "How to Identify Entities and Model Relationships", "09", "09. LLD Interview Tips", kind="guide"),
    _t("writing-clean-code", "How to write Clean Code", "09", "09. LLD Interview Tips", kind="guide"),
    _t("choosing-design-patterns", "How to choose Design Patterns", "09", "09. LLD Interview Tips", kind="guide"),
    _t("handling-concurrency", "How to handle Concurrency Scenarios", "09", "09. LLD Interview Tips", kind="guide"),

    # === INTERVIEW QUESTIONS ===
    # 10. Games & Puzzles
    _t("design-tic-tac-toe", "Design Tic Tac Toe", "10", "10. Games & Puzzles", kind="problem", phase="interview-questions", problem_dir="04.tic-tac-toe", tags=("State", "Strategy", "Win-check O(1)")),
    _t("design-snake-and-ladder", "Design Snake and Ladder Game", "10", "10. Games & Puzzles", kind="problem", phase="interview-questions", problem_dir="05.snake-and-ladder", tags=("Factory", "Game Loop", "Queue")),
    _t("design-chess-game", "Design Chess Game", "10", "10. Games & Puzzles", kind="problem", phase="interview-questions", problem_dir="06.chess-game", tags=("Command", "Polymorphism", "Checkmate")),

    # 11. Data Structures & Search
    _t("design-lru-cache", "Design LRU Cache", "11", "11. Data Structures & Search", kind="problem", phase="interview-questions", problem_dir="07.lru-cache", tags=("Doubly Linked List", "HashMap", "Thread Safety")),
    _t("design-search-autocomplete", "Design Search Autocomplete System", "11", "11. Data Structures & Search", kind="problem", phase="interview-questions", problem_dir="08.search-autocomplete", tags=("Trie", "Top-K Heap", "Debounce")),
    _t("design-search-engine", "Design Simple Search Engine", "11", "11. Data Structures & Search", kind="problem", phase="interview-questions", problem_dir="09.search-engine", tags=("Inverted Index", "BM25/TF-IDF", "Tokenization")),

    # 12. Managing States
    _t("design-atm", "Design ATM", "12", "12. Managing States", kind="problem", phase="interview-questions", problem_dir="10.atm", tags=("State", "Chain of Resp", "ACID")),
    _t("design-vending-machine", "Design Vending Machine", "12", "12. Managing States", kind="problem", phase="interview-questions", problem_dir="11.vending-machine", tags=("State", "Inventory", "Refund")),
    _t("design-elevator-system", "Design Elevator System", "12", "12. Managing States", kind="problem", phase="interview-questions", problem_dir="12.elevator-system", tags=("Strategy", "State", "LOOK/SCAN")),
    _t("design-traffic-control-system", "Design Traffic Control System", "12", "12. Managing States", kind="problem", phase="interview-questions", problem_dir="13.traffic-control-system", tags=("State", "Observer", "Emergency")),
    _t("design-coffee-vending-machine", "Design Coffee Vending Machine", "12", "12. Managing States", kind="problem", phase="interview-questions", problem_dir="14.coffee-vending-machine", tags=("Decorator", "Ingredient Lock", "State")),

    # 13. Management Systems
    _t("design-parking-lot", "Design Parking Lot", "13", "13. Management Systems", kind="problem", phase="interview-questions", problem_dir="01.parking-lot", tags=("Strategy", "Decorator", "Observer", "Concurrency", "Outbox")),
    _t("design-task-management-system", "Design Task Management System", "13", "13. Management Systems", kind="problem", phase="interview-questions", problem_dir="02.task-management-system", tags=("State", "Builder", "Observer", "OCC", "Cycles")),
    _t("design-inventory-management-system", "Design Inventory Management System", "13", "13. Management Systems", kind="problem", phase="interview-questions", problem_dir="15.inventory-management-system", tags=("Reservation", "Low-Stock Alert", "Locking")),
    _t("design-library-management-system", "Design Library Management System", "13", "13. Management Systems", kind="problem", phase="interview-questions", problem_dir="16.library-management-system", tags=("Reservation Queue", "Fines", "Search")),
    _t("design-restaurant-management-system", "Design Restaurant Management System", "13", "13. Management Systems", kind="problem", phase="interview-questions", problem_dir="17.restaurant-management-system", tags=("Order State", "Tables", "Kitchen Queue")),

    # 14. Social & Content Platforms
    _t("design-stack-overflow", "Design Stack Overflow", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="18.stack-overflow", tags=("Voting", "Reputation", "Tags", "Search")),
    _t("design-social-network", "Design a Social Network", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="19.social-network", tags=("Fan-out", "News Feed", "Privacy")),
    _t("design-learning-platform", "Design Learning Platform", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="20.learning-platform", tags=("Courses", "Progress", "Subscriptions")),
    _t("design-cricinfo", "Design Cricinfo", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="21.cricinfo", tags=("Observer", "SSE/WS", "Live Score")),
    _t("design-linkedin", "Design LinkedIn", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="22.linkedin", tags=("Connections", "Jobs", "Feed")),
    _t("design-spotify", "Design Spotify", "14", "14. Social & Content Platforms", kind="problem", phase="interview-questions", problem_dir="23.spotify", tags=("Playlists", "Streaming", "CDN")),

    # 15. Communication & Messaging
    _t("design-notification-system", "Design Notification System", "15", "15. Communication & Messaging", kind="problem", phase="interview-questions", problem_dir="24.notification-system", tags=("Factory", "Queue", "Retries", "DLQ")),
    _t("design-pub-sub", "Design Pub Sub System", "15", "15. Communication & Messaging", kind="problem", phase="interview-questions", problem_dir="25.pub-sub-system", tags=("Observer", "Topics", "Fan-out", "Backpressure")),
    _t("design-chat-application", "Design Chat Application", "15", "15. Communication & Messaging", kind="problem", phase="interview-questions", problem_dir="26.chat-application", tags=("WebSockets", "Presence", "Delivery Receipts")),

    # 16. Financial & Payment Systems
    _t("design-splitwise", "Design Splitwise", "16", "16. Financial & Payment Systems", kind="problem", phase="interview-questions", problem_dir="27.splitwise", tags=("Strategy", "Decimal", "Simplify Debt")),
    _t("design-payment-gateway", "Design Payment Gateway", "16", "16. Financial & Payment Systems", kind="problem", phase="interview-questions", problem_dir="28.payment-gateway", tags=("Idempotency", "Ledger", "Webhooks")),
    _t("design-online-stock-exchange", "Design Online Stock Exchange", "16", "16. Financial & Payment Systems", kind="problem", phase="interview-questions", problem_dir="29.online-stock-exchange", tags=("Order Book", "Heaps", "Price-Time Priority")),

    # 17. E-commerce & Booking Systems
    _t("design-amazon-locker", "Design Amazon Locker", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="30.amazon-locker", tags=("Spot Sizing", "OTP", "Expiry")),
    _t("design-shopping-cart", "Design Shopping Cart", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="31.shopping-cart", tags=("Discounts", "Decorator", "Currency")),
    _t("design-amazon", "Design Amazon", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="32.amazon", tags=("Catalog", "Checkout Saga", "Orders")),
    _t("design-movie-booking-system", "Design Movie Booking System", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="33.movie-booking-system", tags=("Seat Hold TTL", "Concurrency", "Redis")),
    _t("design-car-rental-system", "Design Car Rental System", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="34.car-rental-system", tags=("Interval Overlap", "Pricing", "Booking")),
    _t("design-meeting-room-scheduler", "Design Meeting Scheduler", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="35.meeting-scheduler", tags=("Intervals", "Notifications", "Concurrency")),
    _t("design-online-auction-system", "Design Online Auction System", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="36.online-auction-system", tags=("OCC", "Auto-bid", "WebSockets")),
    _t("design-online-food-delivery-service", "Design Online Food Delivery Service", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="37.food-delivery-service", tags=("Geohash", "Order State", "Dispatch")),
    _t("design-uber", "Design Ride Hailing Service", "17", "17. E-commerce & Booking Systems", kind="problem", phase="interview-questions", problem_dir="38.ride-hailing-service", tags=("Geospatial", "Matching", "Surge Pricing")),

    # 18. Developer Tools & Infrastructure
    _t("design-logging-framework", "Design Logging Framework", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="39.logging-framework", tags=("Chain of Resp", "Async Queue", "Strategy")),
    _t("design-url-shortener", "Design URL Shortener", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="40.url-shortener", tags=("Base62", "Caching", "Analytics")),
    _t("design-rate-limiter", "Design Rate Limiter", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="03.rate-limiter", tags=("5 Algorithms", "Redis Lua", "HTTP 429", "Fail-Open")),
    _t("design-in-memory-file-system", "Design In Memory File System", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="41.in-memory-file-system", tags=("Composite", "Trie/Tree", "Permissions")),
    _t("design-task-scheduler", "Design Task Scheduler", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="42.task-scheduler", tags=("Priority Queue", "Thread Pool", "Retries")),
    _t("design-version-control-system", "Design Version Control System", "18", "18. Developer Tools & Infrastructure", kind="problem", phase="interview-questions", problem_dir="43.version-control-system", tags=("DAG", "Content Hashing", "Branch/Merge")),
]

TOPIC_BY_SLUG: dict[str, TopicDef] = {t.slug: t for t in TOPICS}
