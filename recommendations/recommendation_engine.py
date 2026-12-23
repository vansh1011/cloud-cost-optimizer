from pyspark.sql import functions as F

from processing.spark_session import get_spark_session
from recommendations.recommendation_schema import RECOMMENDATION_COLUMNS


RULE_VERSION = "v2"


def generate_recommendations():

    spark = get_spark_session()

    df = spark.read.parquet(
        "data/processed/evaluated_recommendations"
    )

    # Step 1: Generate stable recommendation IDs.
    df = df.withColumn(
        "recommendation_id",
        F.sha2(
            F.concat_ws(
                ":",
                F.col("service"),
                F.col("resource_id"),
                F.col("recommendation_type"),
                F.lit(RULE_VERSION),
            ),
            256,
        ),
    )

    # Step 2: Set recommendation category.
    df = df.withColumn(
        "category",
        F.lit("INFRASTRUCTURE"),
    )

    # Step 3: Generate meaningful titles.
    df = df.withColumn(
        "title",
        F.when(
            F.col("recommendation_type")
            == "EC2_UNDERUTILIZATION",
            F.concat(
                F.lit("Right-size underutilized EC2 resource: "),
                F.col("resource_id"),
            ),
        ).when(
            F.col("recommendation_type")
            == "EC2_RIGHTSIZING_REVIEW",
            F.concat(
                F.lit("Review EC2 instance sizing: "),
                F.col("resource_id"),
            ),
        ).otherwise(
            F.concat(
                F.lit("Review infrastructure resource: "),
                F.col("resource_id"),
            )
        ),
    )

    # Step 4: Combine rule explanation and performance assessment.
    df = df.withColumn(
        "description",
        F.concat_ws(
            " ",
            F.col("reason"),
            F.col("performance_reason"),
        ),
    )

    # Step 5: Set recommendation metadata.
    df = df.withColumn(
        "status",
        F.lit("PENDING"),
    )

    df = df.withColumn(
        "rule_version",
        F.lit(RULE_VERSION),
    )

    df = df.withColumn(
        "generated_at",
        F.current_timestamp(),
    )

    # Step 6: Select standard recommendation columns.
    recommendations_df = df.select(
        *RECOMMENDATION_COLUMNS
    )

    # Step 7: Save recommendations.
    recommendations_df.write.mode("overwrite").parquet(
        "data/processed/recommendations"
    )

    print("\n===== GENERATED RECOMMENDATIONS =====")

    recommendations_df.show(
        truncate=False
    )

    print("\nRecommendation generation completed!")

    return recommendations_df


if __name__ == "__main__":
    generate_recommendations()