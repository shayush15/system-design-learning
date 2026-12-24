import threading
from nodes import DirectoryNode, FSNode, FileNode


class FileSystem:
    """Thread-safe Composite-pattern in-memory file system."""

    def __init__(self):
        self._lock = threading.Lock()
        self._root = DirectoryNode("/")

    def _parts(self, path: str) -> list[str]:
        if not path.startswith("/"):
            raise ValueError(f"Path must be absolute: {path}")
        return [p for p in path.split("/") if p]

    def _traverse(self, parts: list[str], create_dirs: bool = False) -> FSNode:
        curr: FSNode = self._root
        for part in parts:
            if not isinstance(curr, DirectoryNode):
                raise NotADirectoryError(f"{curr.name} is a file, not a directory")
            nxt = curr.children.get(part)
            if nxt is None:
                if not create_dirs:
                    raise FileNotFoundError(f"Missing path segment: {part}")
                nxt = DirectoryNode(part)
                curr.children[part] = nxt
            curr = nxt
        return curr

    def mkdir(self, path: str) -> None:
        parts = self._parts(path)
        with self._lock:
            self._traverse(parts, create_dirs=True)

    def ls(self, path: str) -> list[str]:
        parts = self._parts(path)
        with self._lock:
            node = self._traverse(parts, create_dirs=False)
            if isinstance(node, FileNode):
                return [node.name]
            return sorted(node.children.keys())

    def add_content_to_file(self, file_path: str, content: str) -> None:
        parts = self._parts(file_path)
        if not parts:
            raise ValueError("Cannot write content to root directory")
        with self._lock:
            parent = self._traverse(parts[:-1], create_dirs=True)
            if not isinstance(parent, DirectoryNode):
                raise NotADirectoryError(f"{parent.name} is not a directory")
            fname = parts[-1]
            node = parent.children.get(fname)
            if node is None:
                parent.children[fname] = FileNode(fname, content)
            elif isinstance(node, FileNode):
                node.content += content
            else:
                raise IsADirectoryError(f"{file_path} is a directory")

    def read_content_from_file(self, file_path: str) -> str:
        parts = self._parts(file_path)
        with self._lock:
            node = self._traverse(parts, create_dirs=False)
            if not isinstance(node, FileNode):
                raise IsADirectoryError(f"{file_path} is a directory")
            return node.content

    def delete(self, path: str) -> None:
        parts = self._parts(path)
        if not parts:
            raise ValueError("Cannot delete root directory")
        with self._lock:
            parent = self._traverse(parts[:-1], create_dirs=False)
            if not isinstance(parent, DirectoryNode) or parts[-1] not in parent.children:
                raise FileNotFoundError(path)
            del parent.children[parts[-1]]
