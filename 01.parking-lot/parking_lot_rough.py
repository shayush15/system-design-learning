"""
Archival scratchpad draft.
NOTE: The canonical, fixed, thread-safe, tested implementation lives in ./src/.

FR:
1. PARKING_SLOT allocation for different VEHICLES on multifloor, multi-entry and multi-exit parking
2. Generate TICKET on entry
3. On exit calculate fee according to PRICING_STRATEGY and process PAYMENT
4. Show available slots per floor on DISPLAY_BOARD using Observer Pattern with Publisher & Subscriptions
------
NFR:
1. Thread safe slot allocation to avoid double allocation
2. Extensible design - easily add new vehicles or payment strategies
------
ENTITIES:                                       ENUMS:
ParkingSlot <- ParkingFloor <- ParkingLot       SlotType (CAR, BIKE, TRUCK)
Vehicle                                         VehicleType (CAR, BIKE, TRUCK)
Payment                                         PaymentType (CARD, CASH, UPI), PaymentStatus (PENDING, SUCCESS, FAILED)
PricingStrategy                                 
ParkingTicket                                   TicketStatus (ACTIVE, PAID)
DisplayBoard                                    Observer Subscriber
SlotPublisher                                   Publisher managing slot availability dict
"""

from abc import ABC, abstractmethod
from enum import Enum
import uuid
from datetime import datetime
import threading


class SlotType(Enum):
    BIKE = 1
    CAR = 2
    TRUCK = 3


class VehicleType(Enum):
    BIKE = 1
    CAR = 2
    TRUCK = 3


class PaymentType(Enum):
    CASH = 1
    CARD = 2
    UPI = 3


class PaymentStatus(Enum):
    PENDING = 1
    SUCCESS = 2
    FAILED = 3


class TicketStatus(Enum):
    ACTIVE = 1
    PAID = 2


class Vehicle(ABC):
    def __init__(self, number_plate: str, vehicle_type: VehicleType):
        self.number_plate = number_plate
        self.vehicle_type = vehicle_type

class Bike(Vehicle):
    def __init__(self, number_plate: str):
        super().__init__(number_plate, VehicleType.BIKE)

class Car(Vehicle):
    def __init__(self, number_plate: str):
        super().__init__(number_plate, VehicleType.CAR)
        
class Truck(Vehicle):
    def __init__(self, number_plate: str):
        super().__init__(number_plate, VehicleType.TRUCK)


class Payment:
    def __init__(self, amount: int, method: PaymentType):
        self.amount = amount
        self.method = method
        self.payment_id = str(uuid.uuid4())
        self.timestamp = datetime.now()
        self.status = PaymentStatus.PENDING

    def process_payment(self):
        self.status = PaymentStatus.SUCCESS
        print(f"Payment processed of amount {self.amount} using {self.method.name}")
        return True


class PricingStrategy(ABC):
    @abstractmethod
    def calculate_fee(self, ticket: 'ParkingTicket'):
        pass

class HourlyPricingStrategy(PricingStrategy):
    def calculate_fee(self, ticket):
        duration_hours = (datetime.now() - ticket.entry_time).total_seconds() / 3600
        rate_per_hour = 10.0
        return max(1.0, duration_hours * rate_per_hour)

class DailyPricingStrategy(PricingStrategy):
    def calculate_fee(self, ticket):
        duration_days = (datetime.now() - ticket.entry_time).total_seconds() / (3600 * 24)
        daily_rate = 200.0
        return max(1.0, duration_days * daily_rate)


class ParkingTicket:
    def __init__(self, vehicle: Vehicle, slot: 'ParkingSlot', floor_number: int):
        self.ticket_id = str(uuid.uuid4())
        self.slot = slot
        self.floor_number = floor_number
        self.vehicle = vehicle
        self.entry_time = datetime.now()
        self.exit_time = None
        self.status = TicketStatus.ACTIVE
        self.payment = None


class ParkingSlot:
    def __init__(self, slot_id: int, slot_type: SlotType):
        self.slot_id = slot_id
        self.type = slot_type
        self.is_empty = True
        self.vehicle = None
        self._lock = threading.Lock()

    def assign_vehicle(self, vehicle: Vehicle):
        with self._lock:
            self.vehicle = vehicle
            self.is_empty = False

    def remove_vehicle(self):
        with self._lock:
            self.vehicle = None
            self.is_empty = True


# --- Separate Publisher & Observer Pattern ---
class SlotObserver(ABC):
    @abstractmethod
    def update(self, floor_number: int, slot_type: SlotType, free_count: int):
        pass


class SlotPublisher:
    def __init__(self):
        self._observers = []
        # Dict to maintain immediate lookups: {(floor_number, slot_type): free_count}
        self._availability_map = {}
        self._lock = threading.Lock()

    def add_observer(self, observer: SlotObserver):
        with self._lock:
            self._observers.append(observer)

    def initialize_slots(self, floor_number: int, slots: list):
        with self._lock:
            for slot_type in SlotType:
                count = sum(1 for s in slots if s.is_empty and s.type == slot_type)
                self._availability_map[(floor_number, slot_type)] = count

    def update_availability(self, floor_number: int, slot_type: SlotType, delta: int):
        with self._lock:
            key = (floor_number, slot_type)
            current = self._availability_map.get(key, 0)
            new_count = max(0, current + delta)
            self._availability_map[key] = new_count
            
            # Notify all subscribers
            for obs in self._observers:
                obs.update(floor_number, slot_type, new_count)

    def get_free_count(self, floor_number: int, slot_type: SlotType) -> int:
        with self._lock:
            return self._availability_map.get((floor_number, slot_type), 0)


class DisplayBoard(SlotObserver):
    def __init__(self, board_id: str):
        self.board_id = board_id

    def update(self, floor_number: int, slot_type: SlotType, free_count: int):
        print(f"[Display Board {self.board_id}] Floor {floor_number} -> {slot_type.name} Free Slots: {free_count}")


class ParkingFloor:
    def __init__(self, floor_number: int, publisher: SlotPublisher):
        self.floor_number = floor_number
        self.slots = []
        self.publisher = publisher

    def add_slot(self, slot: ParkingSlot):
        self.slots.append(slot)
        # Re-initialize counts in publisher
        self.publisher.initialize_slots(self.floor_number, self.slots)

    def find_empty_slot(self, vehicle: Vehicle, slot_type: SlotType):
        for slot in self.slots:
            if slot.is_empty and slot.type == slot_type:
                slot.assign_vehicle(vehicle)
                # Decrement free count via publisher (-1)
                self.publisher.update_availability(self.floor_number, slot_type, -1)
                return slot
        return None

    def release_slot(self, slot: ParkingSlot):
        slot_type = slot.type
        slot.remove_vehicle()
        # Increment free count via publisher (+1)
        self.publisher.update_availability(self.floor_number, slot_type, 1)


class ParkingLot:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.floors = {}
            self.active_tickets = {}
            self.slot_publisher = SlotPublisher()
            self._initialized = True

    def add_floors(self, floor: ParkingFloor):
        self.floors[floor.floor_number] = floor

    def assign_slot(self, vehicle: Vehicle, slot_type: SlotType):
        for floor in self.floors.values():
            slot = floor.find_empty_slot(vehicle, slot_type)
            if slot:
                ticket = ParkingTicket(vehicle, slot, floor.floor_number)
                self.active_tickets[ticket.ticket_id] = ticket
                return ticket
        return None

    def checkout(self, ticket_id: str, payment_type: PaymentType, pricing_strategy: PricingStrategy):
        current_time = datetime.now()
        ticket = self.active_tickets.get(ticket_id)
        if not ticket or ticket.status == TicketStatus.PAID:
            raise ValueError("Invalid or already paid ticket")
        
        amount = pricing_strategy.calculate_fee(ticket)
        payment = Payment(amount, payment_type)
        if payment.process_payment():
            ticket.exit_time = current_time
            ticket.status = TicketStatus.PAID
            ticket.payment = payment
            
            # Direct O(1) lookup using ticket's floor number
            floor = self.floors.get(ticket.floor_number)
            if floor:
                floor.release_slot(ticket.slot)

            del self.active_tickets[ticket_id]
            return amount
        else:
            raise RuntimeError("Payment failed")


class ParkingLotManager:
    def __init__(self):
        self.parking_lot = ParkingLot()
        self.display_board = DisplayBoard("Main-Entrance-Board")
        self.parking_lot.slot_publisher.add_observer(self.display_board)

    def setup_parking(self):
        # Setup 3 floors
        for f_num in range(1, 4):
            floor = ParkingFloor(f_num, self.parking_lot.slot_publisher)
            floor.add_slot(ParkingSlot(f_num * 100 + 1, SlotType.CAR))
            floor.add_slot(ParkingSlot(f_num * 100 + 2, SlotType.BIKE))
            self.parking_lot.add_floors(floor)

    def simulate(self):
        self.setup_parking()
        
        print("--- SIMULATION START ---")
        car1 = Car("KA-01-1111")
        car2 = Car("KA-02-2222")
        bike1 = Bike("KA-03-3333")

        # Park 2 cars and 1 bike
        t1 = self.parking_lot.assign_slot(car1, SlotType.CAR)
        print(f"Parked Car 1 -> Ticket ID: {t1.ticket_id}")

        t2 = self.parking_lot.assign_slot(car2, SlotType.CAR)
        print(f"Parked Car 2 -> Ticket ID: {t2.ticket_id}")

        t3 = self.parking_lot.assign_slot(bike1, SlotType.BIKE)
        print(f"Parked Bike 1 -> Ticket ID: {t3.ticket_id}")

        print("\n--- CHECKOUT ---")
        fee = self.parking_lot.checkout(t1.ticket_id, PaymentType.UPI, HourlyPricingStrategy())
        print(f"Car 1 checked out successfully. Fee: {fee}")
        print("--- SIMULATION END ---")


if __name__ == "__main__":
    manager = ParkingLotManager()
    manager.simulate()

