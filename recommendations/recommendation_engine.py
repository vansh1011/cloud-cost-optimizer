
from pyspark.sql import functions as F

from processing.spark_session import get_spark_session
from recommendations.recommendation_schema import RECOMMENDATION_COLUMNS


RULE_VERSION = "v1"


def generate_recommendations():
    spark = get_spark_session()

    df = spark.read.parquet(
        "data/processed/evaluated_recommendations"
    )

    # Generate a stable ID so repeated runs don't create
    # a different ID for the same resource and recommendation.
    df = df.withColumn(
        "recommendation_id",
        F.sha2(
            F.concat_ws(
                ":",
                F.col("service"),
                F.col("resource_id"),
                F.col("recommendation_type"),
                F.lit(RULE_VERSION)
            ),
            256
        )
    )

    df = df.withColumn(
        "category",
        F.lit("INFRASTRUCTURE")
    )

    df = df.withColumn(
        "title",
        F.concat(
            F.lit("Optimize underutilized "),
            F.col("service"),
            F.lit(" resource: "),
            F.col("resource_id")
        )
    )

    df = df.withColumn(
        "description",
        F.concat(
            F.col("reason"),
            F.lit(" "),
            F.col("performance_reason")
        )
    )

    df = df.withColumn(
        "status",
        F.lit("PENDING")
    )

    df = df.withColumn(
        "rule_version",
        F.lit(RULE_VERSION)
    )

    df = df.withColumn(
        "generated_at",
        F.current_timestamp()
    )

    recommendations_df = df.select(
        *RECOMMENDATION_COLUMNS
    )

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
