import threading
from abc import ABC, abstractmethod
from enums import MatchStatus
from models import BallEvent, MatchScorecard


class ScoreObserver(ABC):
    @abstractmethod
    def on_ball(self, scorecard: MatchScorecard, event: BallEvent) -> None:
        pass


class MatchService:
    def __init__(self):
        self._lock = threading.Lock()
        self._matches: dict[str, MatchScorecard] = {}
        self._observers: list[ScoreObserver] = []

    def add_observer(self, observer: ScoreObserver) -> None:
        with self._lock:
            self._observers.append(observer)

    def start_match(self, match_id: str, batting_team: str, bowling_team: str) -> MatchScorecard:
        card = MatchScorecard(match_id=match_id, batting_team=batting_team, bowling_team=bowling_team)
        with self._lock:
            self._matches[match_id] = card
        return card

    def record_ball(self, match_id: str, event: BallEvent) -> MatchScorecard:
        with self._lock:
            card = self._matches[match_id]
            if card.status != MatchStatus.LIVE:
                raise ValueError("Match is not LIVE")
            if card.wickets >= 10:
                raise ValueError("All out")
            card.runs += event.total_runs
            if event.is_wicket:
                card.wickets += 1
                if card.wickets >= 10:
                    card.status = MatchStatus.COMPLETED
            if event.is_legal_delivery:
                card.legal_balls += 1
            card.ball_log.append(event)
            observers = list(self._observers)
        for obs in observers:
            obs.on_ball(card, event)
        return card
