import unittest

from linkshelf.dedupe import find_duplicates


class DedupeTests(unittest.TestCase):
    def test_finds_duplicates(self):
        urls = ["https://example.com/a", "example.com/a/", "https://example.com/b"]
        self.assertEqual(find_duplicates(urls), ["https://example.com/a"])

    def test_no_duplicates(self):
        self.assertEqual(find_duplicates(["https://example.com/a"]), [])


if __name__ == "__main__":
    unittest.main()
