import threading
from enums import SlotType
from models_vehicle import Vehicle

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
