
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.recommendation_service import (
    update_recommendation_status
)


router = APIRouter(
    prefix="/api/recommendations",
    tags=["Recommendation Decisions"]
)


class DecisionRequest(BaseModel):
    rejection_reason: str | None = None


@router.patch("/{recommendation_id}/accept")
def accept_recommendation(recommendation_id: str):

    result = update_recommendation_status(
        recommendation_id=recommendation_id,
        status="ACCEPTED"
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Recommendation not found or already decided"
        )

    return {
        "message": "Recommendation accepted successfully",
        "recommendation": result
    }


@router.patch("/{recommendation_id}/reject")
def reject_recommendation(
    recommendation_id: str,
    request: DecisionRequest
):

    try:
        result = update_recommendation_status(
            recommendation_id=recommendation_id,
            status="REJECTED",
            rejection_reason=request.rejection_reason
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Recommendation not found or already decided"
        )

    return {
        "message": "Recommendation rejected successfully",
        "recommendation": result
    }
