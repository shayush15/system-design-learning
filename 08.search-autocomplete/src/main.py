from models import AutocompleteQuery
from service import AutocompleteService


def run_demo() -> None:
    print("=== Search Autocomplete Simulation ===")
    svc = AutocompleteService(cache_size=5)
    svc.seed_corpus(
        {
            "system design interview": 120,
            "system design primer": 95,
            "system call": 40,
            "systems programming": 35,
            "python fastapi": 80,
            "python asyncio": 60,
        }
    )

    res = svc.suggest(AutocompleteQuery(raw_prefix="  System   ", limit=3))
    print("Prefix '  System   ':", [(s.term, s.frequency, s.match_type.value) for s in res])

    # Trending spike shifts rankings
    svc.record_query("system call", count=200)
    res2 = svc.suggest(AutocompleteQuery(raw_prefix="sys", limit=3))
    print("After trending 'system call':", [(s.term, s.frequency) for s in res2])

    # Typo fallback
    typo = svc.suggest(AutocompleteQuery(raw_prefix="pytohn", limit=2))
    print("Typo 'pytohn':", [(s.term, s.frequency, s.match_type.value) for s in typo])


if __name__ == "__main__":
    run_demo()
