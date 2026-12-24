from controller import IntersectionController
from enums import DirectionAxis
from models import PhaseConfig
from observers import ConsoleSignalObserver


def main() -> None:
    obs = ConsoleSignalObserver()
    cfg = PhaseConfig(
        ns_green_sec=5,
        ew_green_sec=5,
        yellow_sec=2,
        pedestrian_walk_sec=3,
    )
    ctrl = IntersectionController("INT-MG-ROAD", config=cfg, observers=[obs])

    print("[1] Pedestrian presses crosswalk button during NS_GREEN")
    ctrl.request_pedestrian_walk()

    print("[2] Advancing 11 seconds (NS_GREEN -> NS_YELLOW -> PEDESTRIAN_WALK -> EW_GREEN):")
    ctrl.tick(11)

    print("[3] Ambulance approaching from NORTH_SOUTH during EW_GREEN -> safe yellow clearance:")
    ctrl.trigger_emergency(DirectionAxis.NORTH_SOUTH)
    ctrl.tick(2)

    print("[4] Ambulance cleared intersection -> resuming normal cycle:")
    ctrl.clear_emergency()
    ctrl.tick(3)


if __name__ == "__main__":
    main()
