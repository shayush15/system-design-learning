# In-Memory File System — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class FileSystem {
        -DirectoryNode _root
        +mkdir(path)
        +ls(path) list~str~
        +add_content_to_file(path, content)
        +read_content_from_file(path) str
        +delete(path)
    }
    class FSNode { <<abstract>> +str name }
    class DirectoryNode { +dict~str, FSNode~ children }
    class FileNode { +str content }
    FSNode <|-- DirectoryNode
    FSNode <|-- FileNode
    DirectoryNode *-- FSNode
```

## 2. Runnable Code Layout (`41.in-memory-file-system/src/`)
- [`src/nodes.py`](src/nodes.py), [`src/filesystem.py`](src/filesystem.py), [`src/main.py`](src/main.py), [`src/test_fs.py`](src/test_fs.py)
