import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Lesson:
    title: str
    duration_minutes: int
    lesson_id: str = field(default_factory=lambda: f"lsn_{uuid.uuid4().hex[:8]}")


@dataclass
class Course:
    title: str
    instructor_id: str
    course_id: str = field(default_factory=lambda: f"crs_{uuid.uuid4().hex[:8]}")
    lessons: list[Lesson] = field(default_factory=list)


@dataclass
class Enrollment:
    student_id: str
    course_id: str
    completed_lessons: set[str] = field(default_factory=set)
    certificate_id: str | None = None
