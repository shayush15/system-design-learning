from filesystem import FileSystem


def run_demo() -> None:
    print("=== In-Memory File System Simulation ===")
    fs = FileSystem()
    fs.mkdir("/a/b/c")
    fs.add_content_to_file("/a/b/notes.txt", "Hello ")
    fs.add_content_to_file("/a/b/notes.txt", "World!")
    print("ls /a/b:", fs.ls("/a/b"))
    print("cat /a/b/notes.txt:", fs.read_content_from_file("/a/b/notes.txt"))


if __name__ == "__main__":
    run_demo()
