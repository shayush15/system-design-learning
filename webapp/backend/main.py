"""FastAPI backend serving the 00-18 System Design & LLD study app + SQLite progress/notes."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from curriculum import SECTIONS, TOPIC_BY_SLUG, TOPICS, TopicDef
from curriculum_content import CUSTOM_NOTES, build_starter_markdown

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DB_PATH = DATA_DIR / "progress.db"

app = FastAPI(title="System Design & LLD Study Hub", version="1.0.0")


def _get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS topic_state (
                slug TEXT PRIMARY KEY,
                completed INTEGER NOT NULL DEFAULT 0,
                confidence TEXT NOT NULL DEFAULT 'review',
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


_init_db()


def _safe_read_text(relative_path: str) -> Optional[str]:
    target = (REPO_ROOT / relative_path).resolve()
    try:
        target.relative_to(REPO_ROOT.resolve())
    except ValueError:
        return None
    if not target.is_file():
        return None
    return target.read_text(encoding="utf-8")


def _extract_markdown_section(markdown: str, heading: str) -> Optional[str]:
    """Extracts a section from `heading` until the next heading of same or higher level."""
    target_level = len(heading) - len(heading.lstrip("#"))
    lines = markdown.splitlines()
    start_idx: Optional[int] = None
    for idx, line in enumerate(lines):
        if line.strip() == heading.strip():
            start_idx = idx
            break
    if start_idx is None:
        return None

    end_idx = len(lines)
    for idx in range(start_idx + 1, len(lines)):
        match = re.match(r"^(#{1,6})\s+", lines[idx])
        if match and len(match.group(1)) <= target_level:
            end_idx = idx
            break
    return "\n".join(lines[start_idx:end_idx]).strip()


def _topic_content_badge(topic: TopicDef) -> Literal["full", "handbook", "starter", "outline"]:
    if topic.problem_dir:
        return "full"
    if topic.handbook_file:
        return "handbook"
    if topic.slug in CUSTOM_NOTES:
        return "starter"
    return "outline"


def _load_all_states() -> dict[str, dict]:
    with _get_conn() as conn:
        rows = conn.execute("SELECT slug, completed, confidence, notes, updated_at FROM topic_state").fetchall()
    return {
        row["slug"]: {
            "completed": bool(row["completed"]),
            "confidence": row["confidence"],
            "has_notes": bool(row["notes"].strip()),
            "notes": row["notes"],
            "updated_at": row["updated_at"],
        }
        for row in rows
    }


def _list_problem_code_files(problem_dir: str) -> list[dict]:
    src_dir = (REPO_ROOT / problem_dir / "src").resolve()
    try:
        src_dir.relative_to(REPO_ROOT.resolve())
    except ValueError:
        return []
    if not src_dir.is_dir():
        return []

    files: list[dict] = []
    for path in sorted(src_dir.glob("*.py")):
        # Put tests & main at the bottom for nicer reading order.
        order = 2 if path.name.startswith("test_") else (1 if path.name == "main.py" else 0)
        files.append(
            {
                "name": path.name,
                "path": f"{problem_dir}/src/{path.name}",
                "content": path.read_text(encoding="utf-8"),
                "lines": sum(1 for _ in path.open(encoding="utf-8")),
                "_order": order,
            }
        )
    files.sort(key=lambda f: (f["_order"], f["name"]))
    for f in files:
        f.pop("_order", None)
    return files


class ProgressPayload(BaseModel):
    completed: bool
    confidence: Literal["review", "solid", "mastered"] = "review"


class NotesPayload(BaseModel):
    notes: str = Field(max_length=200_000)


@app.get("/api/curriculum")
def get_curriculum():
    states = _load_all_states()
    grouped: dict[str, list[dict]] = {s["id"]: [] for s in SECTIONS}

    for idx, topic in enumerate(TOPICS):
        st = states.get(topic.slug, {})
        grouped[topic.section_id].append(
            {
                "slug": topic.slug,
                "title": topic.title,
                "kind": topic.kind,
                "subgroup": topic.subgroup,
                "is_new": topic.is_new,
                "badge": _topic_content_badge(topic),
                "problem_dir": topic.problem_dir,
                "completed": st.get("completed", False),
                "confidence": st.get("confidence", "review"),
                "has_notes": st.get("has_notes", False),
                "tags": list(topic.tags),
                "index": idx,
            }
        )

    sections_out = []
    total_count = 0
    total_done = 0
    for sec in SECTIONS:
        items = grouped[sec["id"]]
        done_count = sum(1 for i in items if i["completed"])
        total_count += len(items)
        total_done += done_count
        sections_out.append(
            {
                "id": sec["id"],
                "title": sec["title"],
                "phase": sec["phase"],
                "completed": done_count,
                "total": len(items),
                "topics": items,
            }
        )

    return {
        "total": total_count,
        "completed": total_done,
        "sections": sections_out,
    }


@app.get("/api/topics/{slug}")
def get_topic(slug: str):
    topic = TOPIC_BY_SLUG.get(slug)
    if not topic:
        raise HTTPException(status_code=404, detail=f"Topic not found: {slug}")

    states = _load_all_states()
    st = states.get(slug, {"completed": False, "confidence": "review", "notes": "", "updated_at": None})

    tabs: list[dict] = []
    code_files: list[dict] = []

    if topic.problem_dir:
        overview_md = _safe_read_text(f"{topic.problem_dir}/README.md")
        hld_md = _safe_read_text(f"{topic.problem_dir}/hld.md")
        lld_md = _safe_read_text(f"{topic.problem_dir}/lld.md")
        code_files = _list_problem_code_files(topic.problem_dir)

        if overview_md:
            tabs.append({"id": "overview", "label": "Overview", "type": "markdown", "content": overview_md})
        if hld_md:
            tabs.append({"id": "hld", "label": "HLD", "type": "markdown", "content": hld_md})
        if lld_md:
            tabs.append({"id": "lld", "label": "LLD", "type": "markdown", "content": lld_md})
        if code_files:
            tabs.append({"id": "code", "label": f"Python Code ({len(code_files)})", "type": "code"})
    elif topic.handbook_file:
        full_md = _safe_read_text(topic.handbook_file) or ""
        if topic.handbook_heading:
            excerpt = _extract_markdown_section(full_md, topic.handbook_heading)
            if excerpt:
                tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": excerpt})
            if full_md:
                tabs.append({"id": "full_chapter", "label": "Full Chapter", "type": "markdown", "content": full_md})
        else:
            tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": full_md})
    else:
        starter = build_starter_markdown(topic)
        tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": starter})

    # Always provide a personal notes tab persisted in SQLite.
    tabs.append({"id": "my_notes", "label": "My Notes", "type": "editor"})

    idx = next(i for i, t in enumerate(TOPICS) if t.slug == slug)
    prev_topic = {"slug": TOPICS[idx - 1].slug, "title": TOPICS[idx - 1].title} if idx > 0 else None
    next_topic = {"slug": TOPICS[idx + 1].slug, "title": TOPICS[idx + 1].title} if idx + 1 < len(TOPICS) else None

    return {
        "slug": topic.slug,
        "title": topic.title,
        "section_id": topic.section_id,
        "section_title": topic.section_title,
        "subgroup": topic.subgroup,
        "kind": topic.kind,
        "phase": topic.phase,
        "badge": _topic_content_badge(topic),
        "summary": topic.summary,
        "tags": list(topic.tags),
        "reference_url": topic.reference_url,
        "problem_dir": topic.problem_dir,
        "handbook_file": topic.handbook_file,
        "completed": st["completed"],
        "confidence": st["confidence"],
        "notes": st["notes"],
        "updated_at": st["updated_at"],
        "tabs": tabs,
        "code_files": code_files,
        "prev_topic": prev_topic,
        "next_topic": next_topic,
    }


@app.put("/api/topics/{slug}/progress")
def update_progress(slug: str, payload: ProgressPayload):
    if slug not in TOPIC_BY_SLUG:
        raise HTTPException(status_code=404, detail=f"Topic not found: {slug}")
    now = datetime.now(timezone.utc).isoformat()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO topic_state (slug, completed, confidence, notes, updated_at)
            VALUES (?, ?, ?, '', ?)
            ON CONFLICT(slug) DO UPDATE SET
                completed = excluded.completed,
                confidence = excluded.confidence,
                updated_at = excluded.updated_at
            """,
            (slug, int(payload.completed), payload.confidence, now),
        )
        conn.commit()
    return {"slug": slug, "completed": payload.completed, "confidence": payload.confidence, "updated_at": now}


@app.put("/api/topics/{slug}/notes")
def update_notes(slug: str, payload: NotesPayload):
    if slug not in TOPIC_BY_SLUG:
        raise HTTPException(status_code=404, detail=f"Topic not found: {slug}")
    now = datetime.now(timezone.utc).isoformat()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO topic_state (slug, completed, confidence, notes, updated_at)
            VALUES (?, 0, 'review', ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (slug, payload.notes, now),
        )
        conn.commit()
    return {"slug": slug, "notes": payload.notes, "updated_at": now}


@app.get("/api/search")
def search_topics(q: str = Query(default="", max_length=120)):
    query = q.strip().lower()
    if not query:
        return {"results": []}

    states = _load_all_states()
    results = []
    for topic in TOPICS:
        haystack = " ".join(
            [
                topic.title,
                topic.section_title,
                topic.subgroup or "",
                topic.summary,
                " ".join(topic.tags),
                states.get(topic.slug, {}).get("notes", ""),
            ]
        ).lower()
        score = 0
        if query in topic.title.lower():
            score = 3
        elif query in " ".join(topic.tags).lower() or query in (topic.subgroup or "").lower():
            score = 2
        elif query in haystack:
            score = 1
        elif topic.problem_dir:
            hld_text = (_safe_read_text(f"{topic.problem_dir}/hld.md") or "").lower()
            lld_text = (_safe_read_text(f"{topic.problem_dir}/lld.md") or "").lower()
            if query in hld_text or query in lld_text:
                score = 1
        if score > 0:
            results.append(
                {
                    "slug": topic.slug,
                    "title": topic.title,
                    "section_title": topic.section_title,
                    "subgroup": topic.subgroup,
                    "badge": _topic_content_badge(topic),
                    "completed": states.get(topic.slug, {}).get("completed", False),
                    "_score": score,
                }
            )
    results.sort(key=lambda r: (-r["_score"], r["title"]))
    for r in results:
        r.pop("_score", None)
    return {"results": results[:30]}


@app.get("/api/health")
def health():
    return {"status": "ok", "topics": len(TOPICS), "sections": len(SECTIONS)}


if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
