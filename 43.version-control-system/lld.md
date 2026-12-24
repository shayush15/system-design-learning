# Version Control System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class Repository {
        -dict~str, str~ _blobs
        -dict~str, Commit~ _commits
        -dict~str, str~ _branches
        -str _head_branch
        +add(path, content) str
        +commit(message, author) Commit
        +create_branch(name)
        +checkout(branch)
        +log() list~Commit~
    }
```

## 2. Runnable Code Layout (`43.version-control-system/src/`)
- [`src/models.py`](src/models.py), [`src/vcs.py`](src/vcs.py), [`src/main.py`](src/main.py), [`src/test_vcs.py`](src/test_vcs.py)
