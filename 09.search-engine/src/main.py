from enums import QueryOperator
from index import InvertedIndex
from models import Document


def run_demo() -> None:
    print("=== Simple Search Engine (BM25) Simulation ===")
    idx = InvertedIndex()
    idx.index_document(Document("d1", "Distributed Locking", "Use Redis Lua or Postgres FOR UPDATE SKIP LOCKED for safe locks."))
    idx.index_document(Document("d2", "Rate Limiter Guide", "Token bucket and sliding window counter implemented with Redis Lua scripts."))
    idx.index_document(Document("d3", "React Hooks", "Debounce search queries with AbortController in React."))

    for res in idx.search("redis lua", operator=QueryOperator.AND):
        print(f"[{res.score}] {res.doc_id}: {res.title} -> {res.snippet}")


if __name__ == "__main__":
    run_demo()
