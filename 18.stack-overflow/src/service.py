import threading
from enums import VoteType
from models import Answer, Comment, Question, User, VotablePost


class StackOverflowService:
    def __init__(self):
        self._lock = threading.Lock()
        self._users: dict[str, User] = {}
        self._questions: dict[str, Question] = {}
        self._posts: dict[str, VotablePost] = {}

    def register_user(self, name: str) -> User:
        u = User(name=name)
        with self._lock:
            self._users[u.user_id] = u
        return u

    def ask_question(self, user_id: str, title: str, body: str, tags: list[str]) -> Question:
        with self._lock:
            author = self._users[user_id]
            q = Question(author=author, title=title, body=body, tags=tags)
            self._questions[q.question_id if hasattr(q, "question_id") else q.post_id] = q
            self._posts[q.post_id] = q
            return q

    def add_answer(self, user_id: str, question_id: str, body: str) -> Answer:
        with self._lock:
            author = self._users[user_id]
            q = self._questions[question_id]
            ans = Answer(author=author, body=body)
            q.answers.append(ans)
            self._posts[ans.post_id] = ans
            return ans

    def add_comment(self, user_id: str, post_id: str, body: str) -> Comment:
        with self._lock:
            author = self._users[user_id]
            post = self._posts[post_id]
        return post.add_comment(author, body)

    def vote_post(self, user_id: str, post_id: str, vote_type: VoteType) -> int:
        with self._lock:
            voter = self._users[user_id]
            post = self._posts[post_id]
        new_score, rep_delta = post.apply_vote(voter, vote_type)
        with self._lock:
            post.author.reputation = max(1, post.author.reputation + rep_delta)
        return new_score

    def accept_answer(self, user_id: str, question_id: str, answer_id: str) -> None:
        with self._lock:
            q = self._questions[question_id]
            if q.author.user_id != user_id:
                raise PermissionError("Only question author can accept an answer")
            target = next((a for a in q.answers if a.post_id == answer_id), None)
            if not target:
                raise ValueError("Answer does not belong to question")
            for a in q.answers:
                a.is_accepted = (a.post_id == answer_id)
            q.accepted_answer_id = answer_id
            target.author.reputation += 15

    def search(self, query: str = "", tag: str | None = None) -> list[Question]:
        q_lower = query.strip().lower()
        t_lower = tag.strip().lower() if tag else None
        with self._lock:
            candidates = list(self._questions.values())
        res = []
        for q in candidates:
            if t_lower and t_lower not in q.tags:
                continue
            if q_lower and q_lower not in q.title.lower() and q_lower not in q.body.lower():
                continue
            res.append(q)
        res.sort(key=lambda x: x.vote_score, reverse=True)
        return res
