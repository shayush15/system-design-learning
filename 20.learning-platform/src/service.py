import threading
import uuid
from models import Course, Enrollment, Lesson


class LMSService:
    def __init__(self):
        self._lock = threading.Lock()
        self._courses: dict[str, Course] = {}
        self._enrollments: dict[tuple[str, str], Enrollment] = {}

    def create_course(self, title: str, instructor_id: str, lessons: list[Lesson]) -> Course:
        if not lessons:
            raise ValueError("Course must have at least one lesson")
        c = Course(title=title, instructor_id=instructor_id, lessons=list(lessons))
        with self._lock:
            self._courses[c.course_id] = c
        return c

    def enroll(self, student_id: str, course_id: str) -> Enrollment:
        with self._lock:
            if course_id not in self._courses:
                raise ValueError("Course not found")
            key = (student_id, course_id)
            if key not in self._enrollments:
                self._enrollments[key] = Enrollment(student_id=student_id, course_id=course_id)
            return self._enrollments[key]

    def complete_lesson(self, student_id: str, course_id: str, lesson_id: str) -> tuple[float, str | None]:
        with self._lock:
            course = self._courses[course_id]
            if not any(l.lesson_id == lesson_id for l in course.lessons):
                raise ValueError("Lesson does not belong to course")
            enr = self._enrollments.get((student_id, course_id))
            if not enr:
                raise PermissionError("Student not enrolled")
            enr.completed_lessons.add(lesson_id)
            pct = round((len(enr.completed_lessons) / len(course.lessons)) * 100, 1)
            if len(enr.completed_lessons) == len(course.lessons) and enr.certificate_id is None:
                enr.certificate_id = f"cert_{uuid.uuid4().hex[:8]}"
            return pct, enr.certificate_id
