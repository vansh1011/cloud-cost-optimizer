from pyspark.sql import functions as F
from pyspark.sql.window import Window

from processing.spark_session import get_spark_session


RECOMMENDATIONS_PATH = "data/processed/recommendations"
RANKED_RECOMMENDATIONS_PATH = "data/processed/ranked_recommendations"


def rank_recommendations():
    spark = get_spark_session()

    df = spark.read.parquet(RECOMMENDATIONS_PATH)

    # Step 1: Normalize monthly savings into a 0–1 score.
    max_savings = df.agg(
        F.max("monthly_saving").alias("max_savings")
    ).first()["max_savings"]

    if max_savings is None or max_savings <= 0:
        df = df.withColumn(
            "savings_score",
            F.lit(0.0),
        )
    else:
        df = df.withColumn(
            "savings_score",
            F.least(
                F.lit(1.0),
                F.greatest(
                    F.lit(0.0),
                    F.col("monthly_saving") / F.lit(max_savings),
                ),
            ),
        )

    # Step 2: Convert performance impact into a score.
    # Lower performance risk receives a higher score.
    df = df.withColumn(
        "performance_score",
        F.when(F.col("performance_impact") == "LOW", 1.0)
        .when(F.col("performance_impact") == "MEDIUM", 0.6)
        .when(F.col("performance_impact") == "HIGH", 0.2)
        .otherwise(0.0),
    )

    # Step 3: Calculate the overall priority score.
    df = df.withColumn(
        "priority_score",
        F.round(
            (F.col("savings_score") * 0.40)
            + (F.col("confidence") * 0.35)
            + (F.col("performance_score") * 0.25),
            4,
        ),
    )

    # Step 4: Assign priority labels.
    df = df.withColumn(
        "priority",
        F.when(F.col("priority_score") >= 0.75, "HIGH")
        .when(F.col("priority_score") >= 0.50, "MEDIUM")
        .otherwise("LOW"),
    )

    # Step 5: Rank recommendations from highest to lowest priority.
    ranking_window = Window.orderBy(
        F.col("priority_score").desc(),
        F.col("monthly_saving").desc(),
        F.col("confidence").desc(),
        F.col("recommendation_id").asc(),
    )

    df = df.withColumn(
        "priority_rank",
        F.row_number().over(ranking_window),
    )

    # Step 6: Save ranked recommendations.
    df.write.mode("overwrite").parquet(
        RANKED_RECOMMENDATIONS_PATH
    )

    print("\n===== RANKED RECOMMENDATIONS =====")

    df.select(
        "recommendation_id",
        "category",
        "target",
        "rule_id",
        "monthly_saving",
        "confidence",
        "performance_impact",
        "priority_score",
        "priority",
        "priority_rank",
        "status",
    ).show(truncate=False)

    print(
        f"\nTotal ranked recommendations: {df.count()}"
    )

    print("Recommendation ranking completed!")

    return df


if __name__ == "__main__":
    rank_recommendations()