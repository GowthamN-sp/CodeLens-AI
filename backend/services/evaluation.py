import json
import time
from datetime import datetime, timezone

from backend.config import EVALUATION_FILE, EMBEDDING_MODEL_NAME, EMBEDDING_PROVIDER, VECTOR_STORE
from backend.services.retrieval import query_documents


def load_cases() -> list[dict]:
    if not EVALUATION_FILE.exists():
        return []
    return json.loads(EVALUATION_FILE.read_text(encoding="utf-8"))


def run_evaluation() -> dict:
    cases = load_cases()
    results = []
    passed = 0
    reciprocal_ranks = []
    total_started = time.perf_counter()

    for case in cases:
        started = time.perf_counter()
        chunks = query_documents(case["question"], case["doc_type"], n_results=3)
        retrieved = list(dict.fromkeys(chunk["source"] for chunk in chunks))
        expected = case["expected_sources"]
        rank = next((i + 1 for i, chunk in enumerate(chunks) if chunk["source"] in expected), None)
        is_pass = rank is not None
        reciprocal_ranks.append(1 / rank if rank else 0)
        passed += int(is_pass)
        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "expected_sources": expected,
                "retrieved_sources": retrieved,
                "pass": is_pass,
                "first_relevant_rank": rank,
                "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            }
        )

    total_ms = round((time.perf_counter() - total_started) * 1000, 1)
    return {
        "total_cases": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "accuracy": round((passed / len(cases)) * 100, 1) if cases else 0,
        "total_ms": total_ms,
        "results": results,
        "report_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "top_k": 3,
        "hit_at_k": passed / len(cases) if cases else None,
        "mrr": sum(reciprocal_ranks) / len(cases) if cases else None,
        "mean_retrieval_ms": round(sum(r["latency_ms"] for r in results) / len(results), 1) if results else None,
        "end_to_end_ms": None,
        "configuration": {"embedding_provider": EMBEDDING_PROVIDER, "embedding_model": EMBEDDING_MODEL_NAME,
                          "vector_store": VECTOR_STORE},
    }
