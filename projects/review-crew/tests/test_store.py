import unittest

from linkshelf.store import Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def test_add_and_list(self):
        first = self.store.add("https://example.com/a", "A", ["docs"])
        second = self.store.add("https://example.com/b", "B", ["docs"])
        ids = [row[0] for row in self.store.listRecent()]
        self.assertEqual(ids, [second, first])

    def test_search(self):
        self.store.add("https://example.com/python", "Python notes", ["docs"])
        self.assertIsNotNone(self.store.search("python"))

    def test_tags_do_not_leak_between_calls(self):
        self.store.add("https://example.com/long-read", "[later] Long read")
        plain = self.store.add("https://example.com/plain", "Plain page")
        self.assertEqual(self.store.tags_for(plain), [])

    def test_tag_counts(self):
        self.store.add("https://example.com/a", "A", ["docs", "python"])
        self.store.add("https://example.com/b", "B", ["docs"])
        self.assertEqual(self.store.tag_counts(), {"docs": 2, "python": 1})


if __name__ == "__main__":
    unittest.main()
