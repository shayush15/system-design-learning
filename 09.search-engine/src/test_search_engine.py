import unittest
from concurrent.futures import ThreadPoolExecutor
from enums import QueryOperator
from index import InvertedIndex
from models import Document
from scoring import TfIdfScoring


class TestSearchEngine(unittest.TestCase):
    def test_and_or_queries_and_bm25_ranking(self):
        idx = InvertedIndex()
        idx.index_document(Document("1", "Python Asyncio", "FastAPI uses asyncio event loops."))
        idx.index_document(Document("2", "Python FastAPI", "FastAPI is a fast Python web framework."))
        idx.index_document(Document("3", "React Guide", "React hooks manage frontend state."))

        and_res = idx.search("python fastapi", operator=QueryOperator.AND)
        self.assertEqual([r.doc_id for r in and_res], ["2", "1"])

        or_res = idx.search("python react", operator=QueryOperator.OR)
        self.assertEqual(len(or_res), 3)

    def test_upsert_and_delete_update_postings(self):
        idx = InvertedIndex(scorer=TfIdfScoring())
        idx.index_document(Document("1", "Old Title", "legacy monolith"))
        self.assertEqual(len(idx.search("legacy")), 1)

        idx.index_document(Document("1", "New Title", "microservices kafka"))
        self.assertEqual(idx.search("legacy"), [])
        self.assertEqual(len(idx.search("kafka")), 1)

        self.assertTrue(idx.delete_document("1"))
        self.assertEqual(idx.search("kafka"), [])

    def test_concurrent_indexing_and_search(self):
        idx = InvertedIndex()

        def task(i: int):
            idx.index_document(Document(f"doc-{i}", f"Topic {i}", f"distributed system design shard {i % 3}"))
            return idx.search("distributed")

        with ThreadPoolExecutor(max_workers=10) as pool:
            res = list(pool.map(task, range(30)))
        self.assertTrue(all(isinstance(r, list) for r in res))
        self.assertEqual(len(idx.search("distributed", limit=50)), 30)


if __name__ == "__main__":
    unittest.main()
