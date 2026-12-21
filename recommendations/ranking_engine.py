
from pyspark.sql import functions as F
from processing.spark_session import get_spark_session


def rank_recommendations():
    spark = get_spark_session()

    df = spark.read.parquet(
        "data/processed/recommendations"
    )

    # Step 1: Normalize estimated savings.
    # This keeps savings scores between 0 and 1.
    max_savings = df.agg(
        F.max("estimated_savings_observed_period")
    ).first()[0]

    if max_savings is None or max_savings <= 0:
        df = df.withColumn(
            "savings_score",
            F.lit(0.0)
        )
    else:
        df = df.withColumn(
            "savings_score",
            F.col("estimated_savings_observed_period") / F.lit(max_savings)
        )

    # Step 2: Convert performance impact into a score.
    # Lower risk means a higher score.
    df = df.withColumn(
        "performance_score",
        F.when(F.col("performance_impact") == "LOW", 1.0)
        .when(F.col("performance_impact") == "MEDIUM", 0.6)
        .when(F.col("performance_impact") == "HIGH", 0.2)
        .otherwise(0.0)
    )

    # Step 3: Calculate overall priority score.
    df = df.withColumn(
        "priority_score",
        F.round(
            (F.col("savings_score") * 0.40) +
            (F.col("confidence_score") * 0.35) +
            (F.col("performance_score") * 0.25),
            4
        )
    )

    # Step 4: Assign priority labels.
    df = df.withColumn(
        "priority",
        F.when(F.col("priority_score") >= 0.75, "HIGH")
        .when(F.col("priority_score") >= 0.50, "MEDIUM")
        .otherwise("LOW")
    )

    # Step 5: Rank recommendations.
    df = df.withColumn(
        "priority_rank",
        F.row_number().over(
            __import__(
                "pyspark.sql.window",
                fromlist=["Window"]
            ).Window.orderBy(
                F.col("priority_score").desc(),
                F.col("estimated_savings_observed_period").desc()
            )
        )
    )

    df.write.mode("overwrite").parquet(
        "data/processed/ranked_recommendations"
    )

    print("\n===== RANKED RECOMMENDATIONS =====")

    df.select(
        "recommendation_id",
        "resource_id",
        "estimated_savings_observed_period",
        "confidence_score",
        "performance_impact",
        "priority_score",
        "priority",
        "priority_rank"
    ).show(truncate=False)

    print("\nRecommendation ranking completed!")

    return df


if __name__ == "__main__":
    rank_recommendations()
