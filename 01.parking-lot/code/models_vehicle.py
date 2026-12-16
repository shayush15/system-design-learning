from abc import ABC
from enums import VehicleType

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
