
from sqlalchemy import text
from backend.database import engine


def create_tables():

    with engine.begin() as connection:

        # Create the recommendations table if it does not exist.
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS recommendations (
                recommendation_id VARCHAR(64) PRIMARY KEY,

                rule_id VARCHAR(100),
                rule_version VARCHAR(20),

                category VARCHAR(100),
                target VARCHAR(255),
                resource_id VARCHAR(255),
                service VARCHAR(100),
                recommendation_type VARCHAR(150),

                title TEXT,
                current_state TEXT,
                proposed_action TEXT,
                rationale TEXT,

                monthly_saving DOUBLE PRECISION,
                currency VARCHAR(10),

                performance_impact VARCHAR(20),
                impact_note TEXT,
                confidence DOUBLE PRECISION,

                evidence JSONB,

                status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
                decision_at TIMESTAMPTZ,
                rejection_reason TEXT,

                generated_at TIMESTAMPTZ,

                priority_score DOUBLE PRECISION,
                priority VARCHAR(20),
                priority_rank INTEGER
            );
        """))

        # Add newer columns to an existing table.
        columns = {
            "rule_id": "VARCHAR(100)",
            "rule_version": "VARCHAR(20)",
            "category": "VARCHAR(100)",
            "target": "VARCHAR(255)",
            "resource_id": "VARCHAR(255)",
            "service": "VARCHAR(100)",
            "recommendation_type": "VARCHAR(150)",
            "title": "TEXT",
            "current_state": "TEXT",
            "proposed_action": "TEXT",
            "rationale": "TEXT",
            "monthly_saving": "DOUBLE PRECISION",
            "currency": "VARCHAR(10)",
            "performance_impact": "VARCHAR(20)",
            "impact_note": "TEXT",
            "confidence": "DOUBLE PRECISION",
            "evidence": "JSONB",
            "decision_at": "TIMESTAMPTZ",
            "rejection_reason": "TEXT",
            "generated_at": "TIMESTAMPTZ",
            "priority_score": "DOUBLE PRECISION",
            "priority": "VARCHAR(20)",
            "priority_rank": "INTEGER"
        }

        for column, data_type in columns.items():
            connection.execute(text(f"""
                ALTER TABLE recommendations
                ADD COLUMN IF NOT EXISTS {column} {data_type};
            """))

        # Indexes for common API filters.
        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_recommendations_status
            ON recommendations(status);
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_recommendations_priority
            ON recommendations(priority);
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_recommendations_rank
            ON recommendations(priority_rank);
        """))

    print("Recommendations table is ready!")


if __name__ == "__main__":
    create_tables()
