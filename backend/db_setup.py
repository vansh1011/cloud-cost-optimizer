
from sqlalchemy import text
from backend.database import engine


def create_tables():

    with engine.begin() as connection:

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS recommendations (

                recommendation_id VARCHAR(64) PRIMARY KEY,

                resource_id VARCHAR(255),
                service VARCHAR(100),
                category VARCHAR(100),
                recommendation_type VARCHAR(150),

                title TEXT,
                description TEXT,

                total_cost DOUBLE PRECISION,
                estimated_savings_observed_period DOUBLE PRECISION,
                estimated_optimized_cost DOUBLE PRECISION,
                currency VARCHAR(10),

                confidence_score DOUBLE PRECISION,
                performance_impact VARCHAR(20),
                performance_reason TEXT,

                priority_score DOUBLE PRECISION,
                priority VARCHAR(20),
                priority_rank INTEGER,

                status VARCHAR(20) DEFAULT 'PENDING',
                rule_version VARCHAR(20),

                generated_at TIMESTAMPTZ
            );
        """))

        connection.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_recommendations_status
            ON recommendations(status);
        """))

    print("Recommendations table created successfully!")


if __name__ == "__main__":
    create_tables()
