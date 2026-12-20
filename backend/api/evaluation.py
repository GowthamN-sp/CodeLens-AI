from fastapi import APIRouter, HTTPException

from backend.config import DEMO_MODE, BASE_DIR
import json
from backend.services.evaluation import load_cases, run_evaluation

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("/report")
def report():
    path = BASE_DIR / "evaluation" / "report.json"
    return {"report": json.loads(path.read_text(encoding="utf-8")) if path.exists() else None}


@router.get("/cases")
def evaluation_cases():
    return {"cases": load_cases()}


@router.post("/run")
def evaluate():
    if DEMO_MODE:
        raise HTTPException(status_code=403, detail="Evaluation execution is disabled in the public demo.")
    return run_evaluation()
