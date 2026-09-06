from fastapi import APIRouter

from backend.services.evaluation import load_cases, run_evaluation

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("/cases")
def evaluation_cases():
    return {"cases": load_cases()}


@router.post("/run")
def evaluate():
    return run_evaluation()
