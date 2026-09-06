import json
import time

from backend.config import EVALUATION_FILE
from backend.services.retrieval import query_documents


def load_cases() -> list[dict]:
    if not EVALUATION_FILE.exists():
        return []
    return json.loads(EVALUATION_FILE.read_text(encoding="utf-8"))


def run_evaluation() -> dict:
    cases = load_cases()
    results = []
    passed = 0
    total_started = time.perf_counter()

    for case in cases:
        started = time.perf_counter()
        chunks = query_documents(case["question"], case["doc_type"], n_results=3)
        retrieved = list(dict.fromkeys(chunk["source"] for chunk in chunks))
        expected = case["expected_sources"]
        is_pass = any(src in expected for src in retrieved)
        passed += int(is_pass)
        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "expected_sources": expected,
                "retrieved_sources": retrieved,
                "pass": is_pass,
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
    }
