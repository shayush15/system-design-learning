import unittest
from filesystem import FileSystem


class TestFileSystem(unittest.TestCase):
    def test_mkdir_ls_append_read_and_delete(self):
        fs = FileSystem()
        fs.mkdir("/docs/lld")
        fs.add_content_to_file("/docs/lld/readme.md", "Part 1 ")
        fs.add_content_to_file("/docs/lld/readme.md", "Part 2")

        self.assertEqual(fs.ls("/docs/lld"), ["readme.md"])
        self.assertEqual(fs.ls("/docs/lld/readme.md"), ["readme.md"])
        self.assertEqual(fs.read_content_from_file("/docs/lld/readme.md"), "Part 1 Part 2")

        fs.delete("/docs/lld/readme.md")
        self.assertEqual(fs.ls("/docs/lld"), [])


if __name__ == "__main__":
    unittest.main()
