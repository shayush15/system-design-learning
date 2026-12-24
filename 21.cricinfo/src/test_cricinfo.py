import unittest
from enums import ExtraType, MatchStatus
from models import BallEvent
from service import MatchService


class TestCricinfo(unittest.TestCase):
    def test_legal_balls_extras_and_all_out(self):
        svc = MatchService()
        svc.start_match("M1", "IND", "AUS")
        svc.record_ball("M1", BallEvent("A", "B", runs_off_bat=6))
        svc.record_ball("M1", BallEvent("A", "B", extra_type=ExtraType.WIDE, extra_runs=1))
        card = svc.record_ball("M1", BallEvent("A", "B", runs_off_bat=1))
        self.assertEqual(card.runs, 8)
        self.assertEqual(card.overs_display, "0.2")

        for _ in range(10):
            card = svc.record_ball("M1", BallEvent("A", "B", is_wicket=True))
        self.assertEqual(card.status, MatchStatus.COMPLETED)


if __name__ == "__main__":
    unittest.main()
