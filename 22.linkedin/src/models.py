import uuid
from dataclasses import dataclass, field
from enums import ConnectionStatus


@dataclass
class Member:
    name: str
    headline: str
    member_id: str = field(default_factory=lambda: f"mem_{uuid.uuid4().hex[:8]}")
    connections: set[str] = field(default_factory=set)


@dataclass
class ConnectionRequest:
    from_id: str
    to_id: str
    request_id: str = field(default_factory=lambda: f"req_{uuid.uuid4().hex[:8]}")
    status: ConnectionStatus = ConnectionStatus.PENDING


@dataclass
class JobPosting:
    recruiter_id: str
    title: str
    company: str
    job_id: str = field(default_factory=lambda: f"job_{uuid.uuid4().hex[:8]}")
    applicants: set[str] = field(default_factory=set)
