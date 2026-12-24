
from sqlalchemy import text
from backend.database import engine


def update_recommendation_status(
    recommendation_id,
    status,
    rejection_reason=None
):

    if status not in ["ACCEPTED", "REJECTED"]:
        raise ValueError("Invalid recommendation status")

    if status == "REJECTED":
        if not rejection_reason or not rejection_reason.strip():
            raise ValueError(
                "A rejection reason is required."
            )

        rejection_reason = rejection_reason.strip()

    else:
        rejection_reason = None

    query = text("""
        UPDATE recommendations
        SET
            status = :status,
            decision_at = CURRENT_TIMESTAMP,
            rejection_reason = :rejection_reason
        WHERE recommendation_id = :recommendation_id
          AND status = 'PENDING'
        RETURNING recommendation_id, status, decision_at,
                  rejection_reason;
    """)

    with engine.begin() as connection:
        result = connection.execute(
            query,
            {
                "recommendation_id": recommendation_id,
                "status": status,
                "rejection_reason": rejection_reason
            }
        )

        row = result.fetchone()

        if row is None:
            return None

        return dict(row._mapping)
