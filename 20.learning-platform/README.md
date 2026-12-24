# 20. Learning Platform (LMS)

High-Level Design (HLD), Low-Level Design (LLD), and runnable, thread-safe Python code for a **Learning Platform** (Udemy / Coursera style) supporting Courses, Sections, Lessons, Enrollments, Progress tracking, Quizzes, and Certificates.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (HLS video CDN + signed URLs, idempotent enrollment, progress heartbeats, certificate generation)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, Composite course structure, Enrollment invariants)
- `src/` — Runnable Python 3.10+ implementation + tests (`models.py`, `service.py`, `main.py`, `test_lms.py`)

## Run Locally
```bash
cd "20.learning-platform/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
