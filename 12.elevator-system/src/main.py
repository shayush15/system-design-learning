from car import ElevatorCar
from dispatcher import ElevatorDispatcher
from enums import Direction
from observers import ConsoleDisplayObserver
from strategies import LookStrategy, NearestCarStrategy


def main() -> None:
    obs = ConsoleDisplayObserver()
    car1 = ElevatorCar("CAR-1", min_floor=0, max_floor=15, initial_floor=2)
    car2 = ElevatorCar("CAR-2", min_floor=0, max_floor=15, initial_floor=10)
    car1.add_observer(obs)
    car2.add_observer(obs)

    dispatcher = ElevatorDispatcher([car1, car2], strategy=LookStrategy())
    print("[1] External request: Floor 5 UP")
    assigned1 = dispatcher.request_external(5, Direction.UP)
    print(f"    -> Assigned to {assigned1}")

    print("[2] Internal request on CAR-1: Floor 9")
    dispatcher.request_internal("CAR-1", 9)

    print("[3] External request: Floor 8 DOWN")
    assigned2 = dispatcher.request_external(8, Direction.DOWN)
    print(f"    -> Assigned to {assigned2}")

    print("[4] Stepping simulation until idle:")
    ticks = dispatcher.run_until_idle()
    print(f"[5] Simulation finished in {ticks} ticks.")

    dispatcher.set_strategy(NearestCarStrategy())
    dispatcher.set_maintenance("CAR-2", True)
    assigned3 = dispatcher.request_external(12, Direction.UP)
    print(f"[6] With CAR-2 in maintenance, Floor 12 UP assigned to {assigned3}")


if __name__ == "__main__":
    main()
