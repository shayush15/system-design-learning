import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enums import VoteType


@dataclass
class User:
    name: str
    user_id: str = field(default_factory=lambda: f"usr_{uuid.uuid4().hex[:8]}")
    reputation: int = 1


@dataclass(frozen=True)
class Comment:
    author: User
    body: str
    comment_id: str = field(default_factory=lambda: f"cmt_{uuid.uuid4().hex[:8]}")
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class VotablePost:
    def __init__(self, author: User, body: str, post_id: str):
        self.post_id = post_id
        self.author = author
        self.body = body
        self.created_at = datetime.now(timezone.utc)
        self._votes: dict[str, VoteType] = {}
        self._comments: list[Comment] = []
        self.lock = threading.Lock()

    @property
    def vote_score(self) -> int:
        with self.lock:
            return sum(v.value for v in self._votes.values())

    def apply_vote(self, voter: User, vote_type: VoteType) -> tuple[int, int]:
        """Returns (new_score, reputation_delta_for_author)."""
        if voter.user_id == self.author.user_id:
            raise ValueError("Cannot vote on your own post")
        with self.lock:
            prev = self._votes.get(voter.user_id)
            if prev == vote_type:
                # Toggle off
                del self._votes[voter.user_id]
                delta_rep = -10 if vote_type == VoteType.UP else 2
            elif prev is None:
                self._votes[voter.user_id] = vote_type
                delta_rep = 10 if vote_type == VoteType.UP else -2
            else:
                self._votes[voter.user_id] = vote_type
                delta_rep = 12 if vote_type == VoteType.UP else -12
            return sum(v.value for v in self._votes.values()), delta_rep

    def add_comment(self, author: User, body: str) -> Comment:
        c = Comment(author=author, body=body)
        with self.lock:
            self._comments.append(c)
        return c


class Answer(VotablePost):
    def __init__(self, author: User, body: str):
        super().__init__(author, body, f"ans_{uuid.uuid4().hex[:8]}")
        self.is_accepted = False


class Question(VotablePost):
    def __init__(self, author: User, title: str, body: str, tags: list[str]):
        super().__init__(author, body, f"que_{uuid.uuid4().hex[:8]}")
        self.title = title
        self.tags = {t.strip().lower() for t in tags if t.strip()}
        self.answers: list[Answer] = []
        self.accepted_answer_id: str | None = None
