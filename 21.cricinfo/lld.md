# Cricinfo — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class MatchService {
        +record_ball(match_id, BallEvent) MatchScorecard
        +add_observer(ScoreObserver)
    }
    class MatchScorecard {
        +int runs
        +int wickets
        +int legal_balls
        +str overs_display()
    }
    class ScoreObserver {
        <<interface>>
        +on_ball(match_id, BallEvent, MatchScorecard)
    }
    MatchService --> ScoreObserver : notifies
    MatchService o-- MatchScorecard : updates
```

## 2. Runnable Code Layout (`21.cricinfo/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_cricinfo.py`](src/test_cricinfo.py)
