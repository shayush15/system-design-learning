# Splitwise — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class SplitwiseService {
        +add_expense(group_id, paid_by, amount, SplitStrategy, participants) Expense
        +get_balances(group_id) dict
        +simplify_debts(group_id) list~Transaction~
    }
    class SplitStrategy {
        <<interface>>
        +compute_splits(Decimal amount, participants, values) dict~str, Decimal~
    }
    SplitStrategy <|.. EqualSplitStrategy
    SplitStrategy <|.. ExactSplitStrategy
    SplitStrategy <|.. PercentSplitStrategy
```

## 2. Runnable Code Layout (`27.splitwise/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/splits.py`](src/splits.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_splitwise.py`](src/test_splitwise.py)
