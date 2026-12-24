
from sqlalchemy import text
from backend.database import engine


def get_recommendations(status=None, priority=None):

    query = """
        SELECT *
        FROM recommendations
        WHERE
            (CAST(:status AS VARCHAR) IS NULL OR status = :status)
            AND
            (CAST(:priority AS VARCHAR) IS NULL OR priority = :priority)
        ORDER BY priority_rank ASC;
    """

    with engine.connect() as connection:
        result = connection.execute(
            text(query),
            {
                "status": status,
                "priority": priority
            }
        )

        return [
            dict(row._mapping)
            for row in result
        ]


def get_recommendation_by_id(recommendation_id):

    query = text("""
        SELECT *
        FROM recommendations
        WHERE recommendation_id = :recommendation_id;
    """)

    with engine.connect() as connection:
        result = connection.execute(
            query,
            {"recommendation_id": recommendation_id}
        )

        row = result.fetchone()

        if row is None:
            return None

        return dict(row._mapping)


def get_recommendation_statistics():

    query = text("""
        SELECT
            COUNT(*) AS total_recommendations,

            COUNT(*) FILTER (
                WHERE status = 'PENDING'
            ) AS pending_recommendations,

            COUNT(*) FILTER (
                WHERE status = 'ACCEPTED'
            ) AS accepted_recommendations,

            COUNT(*) FILTER (
                WHERE status = 'REJECTED'
            ) AS rejected_recommendations,

            COUNT(*) FILTER (
                WHERE priority = 'HIGH'
            ) AS high_priority_recommendations,

            COALESCE(
                SUM(monthly_saving),
                0
            ) AS total_estimated_savings

        FROM recommendations;
    """)

    with engine.connect() as connection:
        result = connection.execute(query)
        return dict(result.fetchone()._mapping)
