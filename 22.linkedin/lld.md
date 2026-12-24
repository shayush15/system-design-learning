# LinkedIn — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class LinkedInService {
        +send_connection_request(from_id, to_id) ConnectionRequest
        +respond_connection(req_id, accept)
        +suggest_2nd_degree(user_id) list~Member~
        +post_job(recruiter_id, title, company) JobPosting
        +apply_job(user_id, job_id)
    }
```

## 2. Runnable Code Layout (`22.linkedin/src/`)
- [`src/enums.py`](src/enums.py), [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_linkedin.py`](src/test_linkedin.py)
