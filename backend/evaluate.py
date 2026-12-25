"""Hit rate@5. Edit CASES to match your PDFs, then:
docker compose exec api python evaluate.py"""
from rag import hybrid_search, rerank

CASES = [("How many casual leaves do I get?", "leave_policy.pdf", 2)]

for label, use_rerank in (("hybrid", False), ("hybrid+rerank", True)):
    hits = 0
    for q, name, page in CASES:
        docs = hybrid_search(q, "admin")
        docs = rerank(q, docs) if use_rerank else docs[:5]
        hits += any(d["name"] == name and d["page"] == page for d in docs)
    print(label, f"{hits}/{len(CASES)}")
