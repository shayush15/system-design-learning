import threading
from collections import Counter
from enums import ConnectionStatus
from models import ConnectionRequest, JobPosting, Member


class LinkedInService:
    def __init__(self):
        self._lock = threading.Lock()
        self._members: dict[str, Member] = {}
        self._requests: dict[str, ConnectionRequest] = {}
        self._jobs: dict[str, JobPosting] = {}

    def register_member(self, name: str, headline: str) -> Member:
        m = Member(name=name, headline=headline)
        with self._lock:
            self._members[m.member_id] = m
        return m

    def send_connection(self, from_id: str, to_id: str) -> ConnectionRequest:
        if from_id == to_id:
            raise ValueError("Cannot connect with yourself")
        with self._lock:
            sender = self._members[from_id]
            if to_id in sender.connections:
                raise ValueError("Already connected")
            req = ConnectionRequest(from_id=from_id, to_id=to_id)
            self._requests[req.request_id] = req
            return req

    def respond_connection(self, request_id: str, accept: bool) -> ConnectionRequest:
        with self._lock:
            req = self._requests[request_id]
            if req.status != ConnectionStatus.PENDING:
                raise ValueError("Request already processed")
            if accept:
                req.status = ConnectionStatus.ACCEPTED
                self._members[req.from_id].connections.add(req.to_id)
                self._members[req.to_id].connections.add(req.from_id)
            else:
                req.status = ConnectionStatus.REJECTED
            return req

    def suggest_2nd_degree(self, member_id: str) -> list[Member]:
        with self._lock:
            me = self._members[member_id]
            mutual_counts: Counter[str] = Counter()
            for friend_id in me.connections:
                for fof_id in self._members[friend_id].connections:
                    if fof_id != member_id and fof_id not in me.connections:
                        mutual_counts[fof_id] += 1
            return [self._members[mid] for mid, _ in mutual_counts.most_common()]

    def post_job(self, recruiter_id: str, title: str, company: str) -> JobPosting:
        with self._lock:
            job = JobPosting(recruiter_id=recruiter_id, title=title, company=company)
            self._jobs[job.job_id] = job
            return job

    def apply_job(self, member_id: str, job_id: str) -> bool:
        with self._lock:
            job = self._jobs[job_id]
            if member_id in job.applicants:
                return False
            job.applicants.add(member_id)
            return True
