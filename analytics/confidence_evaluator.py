
from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


def evaluate_recommendations():

    spark = get_spark_session()

    # Step 1: Read savings estimates
    df = spark.read.parquet(
        "data/processed/infrastructure_savings"
    )

    # Step 2: Calculate confidence score
    df = df.withColumn(
        "confidence_score",
        F.when(
            (F.col("avg_cpu") < 20) &
            (F.col("avg_memory") < 30) &
            (F.col("avg_latency") < 200) &
            (F.col("total_errors") <= 5),
            0.90
        ).when(
            (F.col("avg_cpu") < 30) &
            (F.col("avg_memory") < 40),
            0.75
        ).otherwise(0.40)
    )

    # Step 3: Evaluate performance risk
    df = df.withColumn(
        "performance_impact",
        F.when(
            (F.col("avg_latency") >= 400) |
            (F.col("total_errors") >= 15),
            "HIGH"
        ).when(
            (F.col("avg_latency") >= 200) |
            (F.col("total_errors") > 5),
            "MEDIUM"
        ).otherwise("LOW")
    )

    # Step 4: Explain performance assessment
    df = df.withColumn(
        "performance_reason",
        F.when(
            F.col("performance_impact") == "HIGH",
            "High latency or error activity detected."
        ).when(
            F.col("performance_impact") == "MEDIUM",
            "Some performance concerns require investigation."
        ).otherwise(
            "No major performance concerns in available averages."
        )
    )

    # Step 5: Save evaluated recommendations
    df.write \
        .mode("overwrite") \
        .parquet("data/processed/evaluated_recommendations")

    print("\n===== EVALUATED RECOMMENDATIONS =====")

    df.select(
        "resource_id",
        "total_cost",
        "estimated_savings_observed_period",
        "confidence_score",
        "performance_impact",
        "performance_reason"
    ).show(truncate=False)

    return df


if __name__ == "__main__":
    evaluate_recommendations()
