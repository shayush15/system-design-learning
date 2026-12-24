# Learning Platform (LMS) — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class LMSService {
        -dict~str, Course~ _courses
        -dict~tuple, Enrollment~ _enrollments
        +enroll(student_id, course_id) Enrollment
        +complete_lesson(student_id, course_id, lesson_id) float
    }
    class Course {
        +str course_id
        +list~Lesson~ lessons
    }
    class Enrollment {
        +set~str~ completed_lesson_ids
        +bool certificate_issued
    }
    LMSService o-- Course
    LMSService o-- Enrollment
```

## 2. Runnable Code Layout (`20.learning-platform/src/`)
- [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_lms.py`](src/test_lms.py)
