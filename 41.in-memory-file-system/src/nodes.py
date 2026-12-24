from abc import ABC


class FSNode(ABC):
    def __init__(self, name: str):
        self.name = name


class FileNode(FSNode):
    def __init__(self, name: str, content: str = ""):
        super().__init__(name)
        self.content = content


class DirectoryNode(FSNode):
    def __init__(self, name: str):
        super().__init__(name)
        self.children: dict[str, FSNode] = {}
