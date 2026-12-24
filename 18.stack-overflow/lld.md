# Stack Overflow — Low-Level Design (LLD)

## 1. UML Class Diagram

```mermaid
classDiagram
    direction LR
    class StackOverflowService {
        -dict~str, User~ _users
        -dict~str, Question~ _questions
        +ask_question(user_id, title, body, tags) Question
        +add_answer(user_id, q_id, body) Answer
        +vote_post(user_id, post_id, VoteType) int
        +accept_answer(user_id, q_id, a_id)
        +search(query, tag) list~Question~
    }
    class VotablePost {
        <<abstract>>
        +str post_id
        +User author
        +int vote_score
        +apply_vote(user_id, VoteType) int
    }
    class Question
    class Answer
    VotablePost <|-- Question
    VotablePost <|-- Answer
    Question *-- Answer : contains
```

## 2. Runnable Code Layout (`18.stack-overflow/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_stack_overflow.py`](src/test_stack_overflow.py)
