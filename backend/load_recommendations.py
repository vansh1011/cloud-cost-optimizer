
from pyspark.sql import functions as F
from sqlalchemy import text

from processing.spark_session import get_spark_session
from backend.database import engine


def load_recommendations():

    spark = get_spark_session()

    # Step 1: Read ranked recommendations from Parquet
    df = spark.read.parquet(
        "data/processed/ranked_recommendations"
    )

    # Step 2: Select columns that exist in our PostgreSQL table
    df = df.select(
        "recommendation_id",
        "resource_id",
        "service",
        "category",
        "recommendation_type",
        "title",
        "description",
        "total_cost",
        "estimated_savings_observed_period",
        "estimated_optimized_cost",
        "currency",
        "confidence_score",
        "performance_impact",
        "performance_reason",
        "priority_score",
        "priority",
        "priority_rank",
        "status",
        "rule_version",
        "generated_at"
    )

    # Step 3: Convert Spark rows into dictionaries
    records = [
        row.asDict(recursive=True)
        for row in df.collect()
    ]

    if not records:
        print("No recommendations found to load.")
        return

    # Step 4: Insert or update records in PostgreSQL
    insert_query = text("""
        INSERT INTO recommendations (
            recommendation_id,
            resource_id,
            service,
            category,
            recommendation_type,
            title,
            description,
            total_cost,
            estimated_savings_observed_period,
            estimated_optimized_cost,
            currency,
            confidence_score,
            performance_impact,
            performance_reason,
            priority_score,
            priority,
            priority_rank,
            status,
            rule_version,
            generated_at
        )
        VALUES (
            :recommendation_id,
            :resource_id,
            :service,
            :category,
            :recommendation_type,
            :title,
            :description,
            :total_cost,
            :estimated_savings_observed_period,
            :estimated_optimized_cost,
            :currency,
            :confidence_score,
            :performance_impact,
            :performance_reason,
            :priority_score,
            :priority,
            :priority_rank,
            :status,
            :rule_version,
            :generated_at
        )
        ON CONFLICT (recommendation_id)
        DO UPDATE SET
            resource_id = EXCLUDED.resource_id,
            service = EXCLUDED.service,
            category = EXCLUDED.category,
            recommendation_type = EXCLUDED.recommendation_type,
            title = EXCLUDED.title,
            description = EXCLUDED.description,
            total_cost = EXCLUDED.total_cost,
            estimated_savings_observed_period =
                EXCLUDED.estimated_savings_observed_period,
            estimated_optimized_cost = EXCLUDED.estimated_optimized_cost,
            currency = EXCLUDED.currency,
            confidence_score = EXCLUDED.confidence_score,
            performance_impact = EXCLUDED.performance_impact,
            performance_reason = EXCLUDED.performance_reason,
            priority_score = EXCLUDED.priority_score,
            priority = EXCLUDED.priority,
            priority_rank = EXCLUDED.priority_rank,
            rule_version = EXCLUDED.rule_version,
            generated_at = EXCLUDED.generated_at;
    """)

    with engine.begin() as connection:
        connection.execute(insert_query, records)

    print(f"Successfully loaded {len(records)} recommendations!")

    # Step 5: Verify the records in PostgreSQL
    with engine.connect() as connection:
        result = connection.execute(text("""
            SELECT
                recommendation_id,
                resource_id,
                priority,
                status
            FROM recommendations
            ORDER BY priority_rank;
        """))

        print("\n===== DATABASE RECOMMENDATIONS =====")

        for row in result:
            print(row)


if __name__ == "__main__":
    load_recommendations()
