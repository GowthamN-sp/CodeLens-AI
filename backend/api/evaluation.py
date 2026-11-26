from fastapi import APIRouter, HTTPException

from backend.config import DEMO_MODE
from backend.services.evaluation import load_cases, run_evaluation

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("/cases")
def evaluation_cases():
    return {"cases": load_cases()}


@router.post("/run")
def evaluate():
    if DEMO_MODE:
        raise HTTPException(status_code=403, detail="Evaluation execution is disabled in the public demo.")
    return run_evaluation()
