from abc import ABC, abstractmethod
from typing import List

from models import IntersectionSnapshot


class SignalObserver(ABC):
    """Observer notified on signal phase transitions and sensor events."""

    @abstractmethod
    def on_signal_change(self, snapshot: IntersectionSnapshot) -> None:
        pass


class ConsoleSignalObserver(SignalObserver):
    def on_signal_change(self, snapshot: IntersectionSnapshot) -> None:
        print(
            f"  [Signal] {snapshot.intersection_id} | {snapshot.phase.value:<18} | "
            f"NS={snapshot.ns_signal.value:<6} EW={snapshot.ew_signal.value:<6} "
            f"PED={snapshot.ped_signal.value}"
        )


class RecordingSignalObserver(SignalObserver):
    def __init__(self) -> None:
        self.history: List[IntersectionSnapshot] = []

    def on_signal_change(self, snapshot: IntersectionSnapshot) -> None:
        self.history.append(snapshot)
