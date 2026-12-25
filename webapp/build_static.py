"""Zero-dependency static site builder for Cloudflare Pages, Vercel, and GitHub Pages.

Generates `webapp/dist/` from the repo's Markdown/Python files and `curriculum.py`.
Uses Python stdlib only so CI/CD platforms don't need to install FastAPI.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

WEBAPP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = WEBAPP_DIR / "backend"
FRONTEND_DIR = WEBAPP_DIR / "frontend"
REPO_ROOT = WEBAPP_DIR.parent
DIST_DIR = WEBAPP_DIR / "dist"

sys.path.insert(0, str(BACKEND_DIR))

from curriculum import SECTIONS, TOPICS, TopicDef  # noqa: E402
from curriculum_content import CUSTOM_NOTES, build_starter_markdown  # noqa: E402


def _safe_read_text(relative_path: str) -> str | None:
    target = (REPO_ROOT / relative_path).resolve()
    try:
        target.relative_to(REPO_ROOT.resolve())
    except ValueError:
        return None
    if not target.is_file():
        return None
    return target.read_text(encoding="utf-8")


def _extract_markdown_section(markdown: str, heading: str) -> str | None:
    target_level = len(heading) - len(heading.lstrip("#"))
    lines = markdown.splitlines()
    start_idx = None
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


def _badge(topic: TopicDef) -> str:
    if topic.problem_dir:
        return "full"
    if topic.handbook_file:
        return "handbook"
    if topic.slug in CUSTOM_NOTES:
        return "starter"
    return "outline"


def _list_code_files(problem_dir: str) -> list[dict]:
    src_dir = (REPO_ROOT / problem_dir / "src").resolve()
    if not src_dir.is_dir():
        return []
    files = []
    for path in sorted(src_dir.glob("*.py")):
        order = 2 if path.name.startswith("test_") else (1 if path.name == "main.py" else 0)
        text = path.read_text(encoding="utf-8")
        files.append(
            {
                "name": path.name,
                "path": f"{problem_dir}/src/{path.name}",
                "content": text,
                "lines": len(text.splitlines()),
                "_order": order,
            }
        )
    files.sort(key=lambda f: (f["_order"], f["name"]))
    for f in files:
        f.pop("_order", None)
    return files


def build() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "api" / "topics").mkdir(parents=True, exist_ok=True)

    shutil.copy2(FRONTEND_DIR / "app.js", DIST_DIR / "app.js")
    shutil.copy2(FRONTEND_DIR / "styles.css", DIST_DIR / "styles.css")
    if (FRONTEND_DIR / "favicon.svg").is_file():
        shutil.copy2(FRONTEND_DIR / "favicon.svg", DIST_DIR / "favicon.svg")
    if (FRONTEND_DIR / "auth-config.js").is_file():
        shutil.copy2(FRONTEND_DIR / "auth-config.js", DIST_DIR / "auth-config.js")

    index_html = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    index_html = index_html.replace('href="/static/styles.css"', 'href="./styles.css"')
    index_html = index_html.replace('href="/static/favicon.svg"', 'href="./favicon.svg"')
    index_html = index_html.replace('src="/static/auth-config.js"', 'src="./auth-config.js"')
    index_html = index_html.replace('src="/static/app.js"', 'src="./app.js"')
    index_html = index_html.replace(
        '<script type="module" src="./app.js"></script>',
        '<script>window.__STATIC_MODE__ = true;</script>\n  <script type="module" src="./app.js"></script>',
    )
    (DIST_DIR / "index.html").write_text(index_html, encoding="utf-8")

    grouped: dict[str, list[dict]] = {s["id"]: [] for s in SECTIONS}
    for idx, topic in enumerate(TOPICS):
        grouped[topic.section_id].append(
            {
                "slug": topic.slug,
                "title": topic.title,
                "kind": topic.kind,
                "subgroup": topic.subgroup,
                "is_new": topic.is_new,
                "badge": _badge(topic),
                "problem_dir": topic.problem_dir,
                "completed": False,
                "confidence": "review",
                "has_notes": False,
                "tags": list(topic.tags),
                "index": idx,
            }
        )

    curriculum_payload = {
        "total": len(TOPICS),
        "completed": 0,
        "sections": [
            {
                "id": sec["id"],
                "title": sec["title"],
                "phase": sec["phase"],
                "completed": 0,
                "total": len(grouped[sec["id"]]),
                "topics": grouped[sec["id"]],
            }
            for sec in SECTIONS
        ],
    }
    (DIST_DIR / "api" / "curriculum.json").write_text(
        json.dumps(curriculum_payload, ensure_ascii=False), encoding="utf-8"
    )

    search_index: list[dict] = []
    for idx, topic in enumerate(TOPICS):
        tabs: list[dict] = []
        code_files: list[dict] = []
        searchable_chunks = [topic.title, topic.section_title, topic.subgroup or "", topic.summary]

        if topic.problem_dir:
            overview_md = _safe_read_text(f"{topic.problem_dir}/README.md")
            hld_md = _safe_read_text(f"{topic.problem_dir}/hld.md")
            lld_md = _safe_read_text(f"{topic.problem_dir}/lld.md")
            code_files = _list_code_files(topic.problem_dir)
            if overview_md:
                tabs.append({"id": "overview", "label": "Overview", "type": "markdown", "content": overview_md})
            if hld_md:
                tabs.append({"id": "hld", "label": "HLD", "type": "markdown", "content": hld_md})
                searchable_chunks.append(hld_md[:4000])
            if lld_md:
                tabs.append({"id": "lld", "label": "LLD", "type": "markdown", "content": lld_md})
                searchable_chunks.append(lld_md[:4000])
            if code_files:
                tabs.append({"id": "code", "label": f"Python Code ({len(code_files)})", "type": "code"})
        elif topic.handbook_file:
            full_md = _safe_read_text(topic.handbook_file) or ""
            if topic.handbook_heading:
                excerpt = _extract_markdown_section(full_md, topic.handbook_heading)
                if excerpt:
                    tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": excerpt})
                    searchable_chunks.append(excerpt)
                if full_md:
                    tabs.append({"id": "full_chapter", "label": "Full Chapter", "type": "markdown", "content": full_md})
            else:
                tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": full_md})
                searchable_chunks.append(full_md[:4000])
        else:
            starter = build_starter_markdown(topic)
            tabs.append({"id": "notes", "label": "Study Notes", "type": "markdown", "content": starter})

        tabs.append({"id": "my_notes", "label": "My Notes", "type": "editor"})

        prev_topic = {"slug": TOPICS[idx - 1].slug, "title": TOPICS[idx - 1].title} if idx > 0 else None
        next_topic = {"slug": TOPICS[idx + 1].slug, "title": TOPICS[idx + 1].title} if idx + 1 < len(TOPICS) else None

        topic_payload = {
            "slug": topic.slug,
            "title": topic.title,
            "section_id": topic.section_id,
            "section_title": topic.section_title,
            "subgroup": topic.subgroup,
            "kind": topic.kind,
            "phase": topic.phase,
            "badge": _badge(topic),
            "summary": topic.summary,
            "tags": list(topic.tags),
            "reference_url": topic.reference_url,
            "problem_dir": topic.problem_dir,
            "handbook_file": topic.handbook_file,
            "completed": False,
            "confidence": "review",
            "notes": "",
            "updated_at": None,
            "tabs": tabs,
            "code_files": code_files,
            "prev_topic": prev_topic,
            "next_topic": next_topic,
        }
        (DIST_DIR / "api" / "topics" / f"{topic.slug}.json").write_text(
            json.dumps(topic_payload, ensure_ascii=False), encoding="utf-8"
        )

        search_index.append(
            {
                "slug": topic.slug,
                "title": topic.title,
                "section_title": topic.section_title,
                "subgroup": topic.subgroup,
                "badge": _badge(topic),
                "tags_text": " ".join(topic.tags).lower(),
                "body_text": " ".join(searchable_chunks).lower(),
            }
        )

    (DIST_DIR / "api" / "search-index.json").write_text(
        json.dumps(search_index, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Built static site at {DIST_DIR} ({len(TOPICS)} topics)")


if __name__ == "__main__":
    build()
