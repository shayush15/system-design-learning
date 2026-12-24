from enums import ExtraType
from models import BallEvent
from service import MatchService, ScoreObserver


class ConsoleBoard(ScoreObserver):
    def on_ball(self, scorecard, event):
        print(f"{scorecard.batting_team}: {scorecard.runs}/{scorecard.wickets} ({scorecard.overs_display} ov) - {event.commentary}")


def run_demo() -> None:
    print("=== Cricinfo Live Match Simulation ===")
    svc = MatchService()
    svc.add_observer(ConsoleBoard())
    svc.start_match("IND-AUS-1", "IND", "AUS")
    svc.record_ball("IND-AUS-1", BallEvent("Kohli", "Starc", runs_off_bat=4, commentary="Crisp cover drive!"))
    svc.record_ball("IND-AUS-1", BallEvent("Kohli", "Starc", extra_type=ExtraType.WIDE, extra_runs=1, commentary="Wide down leg"))
    svc.record_ball("IND-AUS-1", BallEvent("Kohli", "Starc", is_wicket=True, commentary="Caught behind!"))


if __name__ == "__main__":
    run_demo()
