from enums import SlotType, PaymentType
from models_vehicle import Car, Bike
from models_slot import ParkingSlot
from observers import DisplayBoard, ParkingFloor
from pricing import HourlyPricingStrategy
from parking_lot_service import ParkingLot

class ParkingLotManager:
    def __init__(self):
        self.parking_lot = ParkingLot()
        self.display_board = DisplayBoard("Main-Entrance-Board")
        self.parking_lot.slot_publisher.add_observer(self.display_board)

    def setup_parking(self):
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
