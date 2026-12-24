from abc import ABC
from enums import VehicleType


class Vehicle(ABC):
    def __init__(self, license_plate: str, vehicle_type: VehicleType):
        if not license_plate or not license_plate.strip():
            raise ValueError("license_plate must be non-empty")
        self.license_plate = license_plate.strip().upper()
        self.vehicle_type = vehicle_type

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(plate={self.license_plate!r})"


class Motorcycle(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.MOTORCYCLE)


class Car(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.CAR)


class ElectricCar(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.ELECTRIC_CAR)


class Van(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.VAN)


class Truck(Vehicle):
    def __init__(self, license_plate: str):
        super().__init__(license_plate, VehicleType.TRUCK)


class VehicleFactory:
    _CREATORS: dict[VehicleType, type[Vehicle]] = {
        VehicleType.MOTORCYCLE: Motorcycle,
        VehicleType.CAR: Car,
        VehicleType.ELECTRIC_CAR: ElectricCar,
        VehicleType.VAN: Van,
        VehicleType.TRUCK: Truck,
    }

    @classmethod
    def create(cls, vehicle_type: VehicleType, license_plate: str) -> Vehicle:
        vehicle_cls = cls._CREATORS.get(vehicle_type)
        if not vehicle_cls:
            raise ValueError(f"Unsupported vehicle type: {vehicle_type}")
        return vehicle_cls(license_plate)
