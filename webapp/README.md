# System Design & LLD Study Hub (FastAPI + React)

Interactive study reader with all **00–18 sections (133 topics)** on the left sidebar, live progress tracking, personal Markdown notes (persisted in SQLite), Mermaid diagrams, syntax-highlighted Python code tabs, and full-text search.

## Features
- **Full 00–18 Curriculum Sidebar:** Collapsible sections, `Creational / Structural / Behavioral / Additional Patterns` sub-groups, `Interview Questions` divider, live `completed/total` counters, status badges (`Full`, `Handbook`, `Starter`, `Outline`), and filter pills (`All`, `Ready`, `Done`, `Todo`).
- **Multi-Tab Problem Reader:** Parking Lot, Task Management System, and Rate Limiter display **Overview**, **HLD**, **LLD**, **Python Code** (file browser over `src/*.py`), and **My Notes**.
- **Handbook Auto-Extraction:** Clicking an OOP concept, SOLID principle, or Design Pattern opens the exact matching section from `handbook/`, with a **Full Chapter** tab right next to it.
- **Persistent Progress & Notes:** Mark topics complete, set confidence (`Needs Review`, `Solid`, `Mastered`), and save personal Markdown notes straight to `webapp/data/progress.db` (SQLite).
- **Zero Node.js Build Step:** Clean React 18 frontend served directly by FastAPI.

## Run Locally
```powershell
cd "G:\Prep\System Design\system-design-learning\webapp"
.\run.bat
```
Or manually:
```powershell
cd "G:\Prep\System Design\system-design-learning\webapp\backend"
..\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```
Open **http://localhost:8000** (API docs at **http://localhost:8000/docs**).
