
from fastapi import APIRouter, HTTPException

from processing.pipeline import run_pipeline


router = APIRouter(
    prefix="/api/pipeline",
    tags=["Pipeline"],
)


@router.post("/run")
def execute_pipeline():
    try:
        result = run_pipeline()
        return result

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except RuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while running the pipeline.",
        )
