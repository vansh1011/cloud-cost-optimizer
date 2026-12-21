
from fastapi import APIRouter, HTTPException, Query

from backend.recommendation_repository import (
    get_recommendations,
    get_recommendation_by_id,
    get_recommendation_statistics
)


router = APIRouter(
    prefix="/api/recommendations",
    tags=["Recommendations"]
)


@router.get("/")
def list_recommendations(
    status: str | None = Query(default=None),
    priority: str | None = Query(default=None)
):

    return get_recommendations(
        status=status,
        priority=priority
    )


@router.get("/statistics")
def recommendation_statistics():

    return get_recommendation_statistics()


@router.get("/{recommendation_id}")
def recommendation_details(recommendation_id: str):

    recommendation = get_recommendation_by_id(
        recommendation_id
    )

    if recommendation is None:
        raise HTTPException(
            status_code=404,
            detail="Recommendation not found"
        )

    return recommendation
