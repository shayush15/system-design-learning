from models import Lesson
from service import LMSService


def run_demo() -> None:
    print("=== Learning Platform Simulation ===")
    svc = LMSService()
    l1 = Lesson("Intro to CAP", 10)
    l2 = Lesson("Redis Lua Atomicity", 20)
    course = svc.create_course("Senior System Design", "inst_1", [l1, l2])
    svc.enroll("stu_1", course.course_id)
    print("After L1:", svc.complete_lesson("stu_1", course.course_id, l1.lesson_id))
    print("After L2:", svc.complete_lesson("stu_1", course.course_id, l2.lesson_id))


if __name__ == "__main__":
    run_demo()
