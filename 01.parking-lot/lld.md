# Parking Lot - Low-Level Design (LLD)

## 1. Interview Candidate Flow
When answering an LLD interview question, present your design in this structured order:
1. **Clarify Requirements & Constraints** (Functional & Non-Functional).
2. **Identify Core Entities & Enums**.
3. **Define Class Relationships & UML Class Diagram**.
4. **Apply Design Patterns** (Strategy, Factory, Singleton).
5. **Address Concurrency, Edge Cases, and Extensions**.

---

## 2. Requirements & Scope

### Functional Requirements
- Multiple floors, each containing various spot types (`COMPACT`, `LARGE`, `ELECTRIC`, `MOTORCYCLE`).
- Support different vehicle types (`CAR`, `TRUCK`, `VAN`, `MOTORCYCLE`).
- Entry gate issues a `ParkingTicket` upon finding an available matching spot.
- Exit gate calculates fee using the **Strategy Pattern**, processes payment via a **Payment** class, and frees the spot.
- Real-time display board updates per floor.

### Non-Functional Requirements
- **Thread Safety:** Prevent double allocation of the same parking spot during simultaneous requests using fine-grained locks.
- **Extensibility:** Easily add new vehicle types, spot types, or pricing rules without modifying core classes (Open/Closed Principle).

---

## 3. Core Entities & Enums

- **Enums:**
  - `VehicleType`: `MOTORCYCLE`, `CAR`, `VAN`, `TRUCK`
  - `SpotType`: `MOTORCYCLE`, `COMPACT`, `LARGE`, `ELECTRIC`
  - `TicketStatus`: `ACTIVE`, `PAID`, `LOST`
  - `PaymentStatus`: `PENDING`, `SUCCESS`, `FAILED`
- **Classes:**
  - `Vehicle` (Base class for `Car`, `Truck`, etc.)
  - `ParkingSpot` (Spot ID, type, availability status, thread lock)
  - `ParkingFloor` (Floor number, list of spots, display board)
  - `ParkingTicket` (Ticket ID, entry time, vehicle, spot)
  - `PricingStrategy` (Interface for hourly / flat rate calculations)
  - `Payment` (Payment ID, amount, status, timestamp)
  - `ParkingLot` (Singleton coordinator managing floors and checkout)

---

## 4. UML Class Diagram

```mermaid
classDiagram
    direction LR

    class ParkingLot {
        -List<ParkingFloor> floors
        -Map<String, ParkingTicket> activeTickets
        +getInstance() ParkingLot
        +assignSpot(Vehicle vehicle, SpotType type) ParkingTicket
        +checkout(String ticketId, PricingStrategy strategy) float
    }

    class ParkingFloor {
        -int floorNumber
        -List<ParkingSpot> spots
        +findAndLockSpot(SpotType type) ParkingSpot
    }

    class ParkingSpot {
        -int spotId
        -SpotType type
        -bool isFree
        -Vehicle vehicle
        +assignVehicle(Vehicle v) bool
        +removeVehicle()
    }

    class Vehicle {
        <<abstract>>
        +String licensePlate
        +VehicleType type
    }

    class Car {
    }

    class Truck {
    }

    class ParkingTicket {
        -String ticketId
        -DateTime entryTime
        -DateTime exitTime
        -ParkingSpot spot
        -Vehicle vehicle
        -TicketStatus status
    }

    class Payment {
        -String paymentId
        -float amount
        -PaymentStatus status
        -DateTime timestamp
        +processPayment() bool
    }

    class PricingStrategy {
        <<interface>>
        +calculateFee(ParkingTicket ticket) float
    }

    class HourlyPricingStrategy {
        +calculateFee(ParkingTicket ticket) float
    }

    ParkingLot --> ParkingFloor : contains
    ParkingFloor --> ParkingSpot : contains
    Vehicle <|-- Car : inherits
    Vehicle <|-- Truck : inherits
    ParkingTicket --> ParkingSpot : references
    ParkingTicket --> Vehicle : references
    ParkingTicket --> Payment : generates
    HourlyPricingStrategy ..|> PricingStrategy : implements
    ParkingLot --> PricingStrategy : uses
```

---

## 5. Design Patterns Used
1. **Singleton Pattern:** Used for `ParkingLot` to coordinate global floor access.
2. **Strategy Pattern:** Used for pricing calculations (`HourlyPricingStrategy`, `FlatRatePricingStrategy`) to keep fee logic pluggable.
3. **Factory Pattern:** Used to instantiate vehicle objects based on input types.

---

## 6. Complete Python Code Skeleton

```python
from abc import ABC, abstractmethod
from enum import Enum
from datetime import datetime
import threading
import uuid

class VehicleType(Enum):
    MOTORCYCLE = 1
    CAR = 2
    TRUCK = 3

class SpotType(Enum):
    MOTORCYCLE = 1
    COMPACT = 2
    LARGE = 3

class TicketStatus(Enum):
    ACTIVE = 1
    PAID = 2

class PaymentType(Enum):
    CASH = 1
    CREDIT_CARD = 2
    UPI = 3
    WALLET = 4

class PaymentStatus(Enum):
    PENDING = 1
    SUCCESS = 2
    FAILED = 3

class Vehicle(ABC):
    def __init__(self, license_plate: str, v_type: VehicleType):
        self.license_plate = license_plate
        self.v_type = v_type

class Car(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.CAR)

class Truck(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.TRUCK)

class ParkingSpot:
    def __init__(self, spot_id: int, spot_type: SpotType):
        self.spot_id = spot_id
        self.spot_type = spot_type
        self.is_free = True
        self.vehicle = None
        self.lock = threading.Lock()

    def assign_vehicle(self, vehicle: Vehicle) -> bool:
        with self.lock:
            if self.is_free:
                self.vehicle = vehicle
                self.is_free = False
                return True
            return False

    def remove_vehicle(self):
        with self.lock:
            self.vehicle = None
            self.is_free = True

class ParkingFloor:
    def __init__(self, floor_number: int):
        self.floor_number = floor_number
        self.spots = []

    def add_spot(self, spot: ParkingSpot):
        self.spots.append(spot)

    def find_and_lock_spot(self, vehicle: Vehicle, spot_type: SpotType) -> ParkingSpot:
        for spot in self.spots:
            if spot.spot_type == spot_type and spot.is_free:
                if spot.assign_vehicle(vehicle):  # Thread-safe check & assign
                    return spot
        return None

class Payment:
    def __init__(self, amount: float, payment_type: PaymentType):
        self.payment_id = str(uuid.uuid4())
        self.amount = amount
        self.payment_type = payment_type
        self.status = PaymentStatus.PENDING
        self.timestamp = datetime.now()

    def process_payment(self) -> bool:
        # Simulate payment gateway interaction based on payment_type
        self.status = PaymentStatus.SUCCESS
        return True

class PricingStrategy(ABC):
    @abstractmethod
    def calculate_fee(self, ticket: 'ParkingTicket') -> float:
        pass

class HourlyPricingStrategy(PricingStrategy):
    def calculate_fee(self, ticket: 'ParkingTicket') -> float:
        duration_hours = (datetime.now() - ticket.entry_time).total_seconds() / 3600
        rate_per_hour = 10.0
        return max(1.0, duration_hours * rate_per_hour)

class ParkingTicket:
    def __init__(self, vehicle: Vehicle, spot: ParkingSpot):
        self.ticket_id = str(uuid.uuid4())
        self.entry_time = datetime.now()
        self.exit_time = None
        self.vehicle = vehicle
        self.spot = spot
        self.status = TicketStatus.ACTIVE
        self.payment = None

class ParkingLot:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.floors = []
            self.active_tickets = {}
            self._initialized = True

    def add_floor(self, floor: ParkingFloor):
        self.floors.append(floor)

    def assign_spot(self, vehicle: Vehicle, spot_type: SpotType) -> ParkingTicket:
        for floor in self.floors:
            spot = floor.find_and_lock_spot(vehicle, spot_type)
            if spot:
                ticket = ParkingTicket(vehicle, spot)
                self.active_tickets[ticket.ticket_id] = ticket
                return ticket
        return None

    def checkout(self, ticket_id: str, pricing_strategy: PricingStrategy, payment_type: PaymentType = PaymentType.CREDIT_CARD) -> float:
        ticket = self.active_tickets.get(ticket_id)
        if not ticket or ticket.status == TicketStatus.PAID:
            raise ValueError("Invalid or already paid ticket")

        ticket.exit_time = datetime.now()
        fee = pricing_strategy.calculate_fee(ticket)
        
        payment = Payment(fee, payment_type)
        if payment.process_payment():
            ticket.payment = payment
            ticket.status = TicketStatus.PAID
            ticket.spot.remove_vehicle()
            del self.active_tickets[ticket_id]
            return fee
        else:
            raise RuntimeError("Payment failed")
```

---

## 7. How Requirements (FR & NFR) are Satisfied

### Satisfying Functional Requirements
- **Spot Allocation & Tickets:** Managed by `ParkingLot` and `ParkingFloor` inspecting available slots and issuing a `ParkingTicket` upon vehicle entry.
- **Flexible Fee Calculation:** Achieved via the **Strategy Pattern** (`PricingStrategy`), allowing dynamic calculation of parking fees based on vehicle type and duration without modifying checkout code.
- **Payment Processing:** Integrated cleanly via the `Payment` class handling transaction status and fee settlement during exit checkout.
- **Vehicle Exit & Release:** Releasing the spot (`remove_vehicle()`) and processing payment updates slot occupancy instantly.

### Satisfying Non-Functional Requirements
- **Thread Safety:** Implemented via fine-grained thread locks (`threading.Lock`) on individual `ParkingSpot` instances and thread-safe Singleton instantiation on `ParkingLot`, preventing race conditions during concurrent vehicle check-ins.
- **Extensibility:** Adheres to the Open/Closed Principle through abstract base classes (`Vehicle`, `PricingStrategy`), making it effortless to introduce new vehicle classes or pricing rules.

---

## 8. Concurrency, Edge Cases & Extensions

### 1. Concurrency & Race Conditions
- **Double Booking Prevention:** When two vehicles arrive simultaneously at different entry gates requesting the same spot type, multiple threads might attempt to claim a free spot.
- **Solution:** 
  - **Single Machine (In-Memory):** We use fine-grained reentrant locks (`threading.Lock`) inside `ParkingSpot.assign_vehicle()` combined with atomic compare-and-swap checks (`if self.is_free: ...`).
  - **Distributed Microservices:** In a distributed multi-instance deployment behind a load balancer, in-memory Python locks are insufficient. To guarantee data integrity across pods, we transition to data-tier locking:
    1. **Relational Database (ACID):** Use row-level locking via transactions (`SELECT * FROM parking_spots WHERE id = ? AND is_free = true FOR UPDATE`) so that concurrent checkout or entry threads queue up sequentially on the same row.
    2. **Redis Distributed Locks:** For ultra-low latency lookups, use Redis distributed locks (Redlock) or atomic Lua scripts to acquire exclusive lease on a spot key before committing state changes.

### 2. Edge Cases Handled
- **Parking Lot Full:** If `assign_spot()` iterates through all floors and finds zero matching available spots, it returns `None`, allowing the entry gate terminal to notify the driver and deny ticket generation.
- **Lost Tickets:** If a driver loses their ticket, a separate lookup flow identifies the entry timestamp via the vehicle's license plate (using ANPR logs) and calculates a flat penalty or duration-based fee.
- **Payment Gateway Failures:** If external payment processing fails (`PaymentStatus.FAILED`), the checkout transaction is rolled back, the ticket remains active, and the spot is not released until settlement succeeds.

### 3. Future Extensions
- **Electric Vehicle Charging:** Add a `ChargingParkingSpot` subclass containing power output metrics and energy metering.
- **Dynamic / Peak Pricing:** Introduce a `PeakHourPricingStrategy` implementing `PricingStrategy` that multiplies standard rates during high-demand hours.

