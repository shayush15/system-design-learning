import hashlib
import json
import threading
from models import Commit


class Repository:
    """Content-addressable Mini-Git repository with immutable commit DAG and branches."""

    def __init__(self):
        self._lock = threading.Lock()
        self._blobs: dict[str, str] = {}
        self._commits: dict[str, Commit] = {}
        self._branches: dict[str, str | None] = {"main": None}
        self._head_branch: str = "main"
        self._staging: dict[str, str] = {}  # path -> blob_hash
        self._working_tree: dict[str, str] = {}  # path -> content

    def _hash_text(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

    def add(self, path: str, content: str) -> str:
        blob_id = self._hash_text(content)
        with self._lock:
            self._blobs[blob_id] = content
            self._staging[path] = blob_id
            self._working_tree[path] = content
        return blob_id

    def commit(self, message: str, author: str = "dev") -> Commit:
        if not message.strip():
            raise ValueError("Commit message required")
        with self._lock:
            if not self._staging:
                raise ValueError("Nothing staged to commit")
            parent_id = self._branches[self._head_branch]
            base_tree = dict(self._commits[parent_id].tree) if parent_id else {}
            base_tree.update(self._staging)

            raw = json.dumps({"parent": parent_id, "tree": base_tree, "msg": message}, sort_keys=True)
            cid = self._hash_text(raw)
            commit = Commit(commit_id=cid, message=message, author=author, parent_id=parent_id, tree=base_tree)
            self._commits[cid] = commit
            self._branches[self._head_branch] = cid
            self._staging.clear()
            return commit

    def create_branch(self, name: str) -> None:
        with self._lock:
            if name in self._branches:
                raise ValueError(f"Branch already exists: {name}")
            self._branches[name] = self._branches[self._head_branch]

    def checkout(self, branch_name: str) -> None:
        with self._lock:
            if branch_name not in self._branches:
                raise ValueError(f"Unknown branch: {branch_name}")
            self._head_branch = branch_name
            cid = self._branches[branch_name]
            self._working_tree = (
                {p: self._blobs[bid] for p, bid in self._commits[cid].tree.items()} if cid else {}
            )
            self._staging.clear()

    def read_file(self, path: str) -> str:
        with self._lock:
            if path not in self._working_tree:
                raise FileNotFoundError(path)
            return self._working_tree[path]

    def log(self) -> list[Commit]:
        with self._lock:
            history: list[Commit] = []
            cid = self._branches[self._head_branch]
            while cid is not None:
                c = self._commits[cid]
                history.append(c)
                cid = c.parent_id
            return history
