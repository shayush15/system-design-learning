import unittest
from concurrent.futures import ThreadPoolExecutor
from enums import MatchType, NormalizationMode
from models import AutocompleteQuery
from service import AutocompleteService


class TestSearchAutocomplete(unittest.TestCase):
    def test_ranking_and_lexicographical_tie_break(self):
        svc = AutocompleteService(cache_size=5)
        svc.seed_corpus({"apple": 10, "apricot": 10, "application": 20, "banana": 50})
        res = svc.suggest(AutocompleteQuery("ap", limit=3))
        self.assertEqual([s.term for s in res], ["application", "apple", "apricot"])
        self.assertTrue(all(s.match_type == MatchType.EXACT_PREFIX for s in res))

    def test_normalization_and_fuzzy_fallback(self):
        svc = AutocompleteService(cache_size=5)
        svc.seed_corpus({"System Design!": 50, "python fastapi": 30}, mode=NormalizationMode.STRICT_ALNUM)
        res = svc.suggest(AutocompleteQuery("  SYSTEm  ", limit=2, mode=NormalizationMode.STRICT_ALNUM))
        self.assertEqual(res[0].term, "system design")

        typo = svc.suggest(AutocompleteQuery("pytohn", limit=2))
        self.assertEqual(typo[0].term, "python fastapi")
        self.assertEqual(typo[0].match_type, MatchType.FUZZY)

    def test_snapshot_swap_replaces_corpus_atomically(self):
        svc = AutocompleteService(cache_size=5)
        svc.seed_corpus({"old query": 100})
        svc.rebuild_snapshot({"new query": 42})
        self.assertEqual(svc.suggest(AutocompleteQuery("old", enable_fuzzy_fallback=False)), [])
        self.assertEqual(svc.suggest(AutocompleteQuery("new"))[0].term, "new query")

    def test_concurrent_updates_and_reads(self):
        svc = AutocompleteService(cache_size=5)

        def worker(i: int):
            svc.record_query(f"query {i % 5}", count=1)
            return svc.suggest(AutocompleteQuery("que", limit=5))

        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(worker, range(60)))
        self.assertTrue(all(len(r) >= 1 for r in results))
        total = sum(s.frequency for s in svc.suggest(AutocompleteQuery("query", limit=5)))
        self.assertEqual(total, 60)


if __name__ == "__main__":
    unittest.main()
