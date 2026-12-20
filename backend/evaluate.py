"""Export a report from a real retrieval run; never calls the generation provider."""
import json
from backend.config import BASE_DIR, DEMO_MODE
from backend.services.evaluation import run_evaluation


def main():
    if DEMO_MODE:
        raise RuntimeError("Export evaluation locally with DEMO_MODE=false.")
    report = run_evaluation()
    path = BASE_DIR / "evaluation" / "report.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote measured retrieval report: {report['passed']}/{report['total_cases']} cases passed.")


if __name__ == "__main__":
    main()
