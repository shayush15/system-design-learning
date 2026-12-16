import threading
from abc import ABC, abstractmethod
from enums import SlotType
from models_slot import ParkingSlot
from models_vehicle import Vehicle

class SlotObserver(ABC):
    @abstractmethod
    def update(self, floor_number: int, slot_type: SlotType, free_count: int):
        pass

class SlotPublisher:
    def __init__(self):
        self._observers = []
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
        self.publisher.initialize_slots(self.floor_number, self.slots)

    def find_empty_slot(self, vehicle: Vehicle, slot_type: SlotType):
        for slot in self.slots:
            if slot.is_empty and slot.type == slot_type:
                slot.assign_vehicle(vehicle)
                self.publisher.update_availability(self.floor_number, slot_type, -1)
                return slot
        return None

    def release_slot(self, slot: ParkingSlot):
        slot_type = slot.type
        slot.remove_vehicle()
        self.publisher.update_availability(self.floor_number, slot_type, 1)
