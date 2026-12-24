from dataclasses import dataclass, field
from enums import ExtraType, MatchStatus


@dataclass(frozen=True)
class BallEvent:
    striker: str
    bowler: str
    runs_off_bat: int = 0
    extra_type: ExtraType = ExtraType.NONE
    extra_runs: int = 0
    is_wicket: bool = False
    commentary: str = ""

    @property
    def is_legal_delivery(self) -> bool:
        return self.extra_type not in (ExtraType.WIDE, ExtraType.NO_BALL)

    @property
    def total_runs(self) -> int:
        return self.runs_off_bat + self.extra_runs


@dataclass
class MatchScorecard:
    match_id: str
    batting_team: str
    bowling_team: str
    runs: int = 0
    wickets: int = 0
    legal_balls: int = 0
    status: MatchStatus = MatchStatus.LIVE
    ball_log: list[BallEvent] = field(default_factory=list)

    @property
    def overs_display(self) -> str:
        overs, balls = divmod(self.legal_balls, 6)
        return f"{overs}.{balls}"
