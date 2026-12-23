
from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


# Initial optimization thresholds
CPU_THRESHOLD = 30
MEMORY_THRESHOLD = 40


def analyze_infrastructure():

    spark = get_spark_session()

    # Step 1: Read infrastructure Gold dataset
    resource_df = spark.read.parquet(
        "data/processed/gold/gold_infrastructure"
    )

    # Step 2: Select EC2 resources
    ec2_df = resource_df.filter(
        F.col("service") == "EC2"
    )

    # Step 3: Identify potentially underutilized resources
    candidates = ec2_df.filter(
        (F.col("avg_cpu") < CPU_THRESHOLD) &
        (F.col("avg_memory") < MEMORY_THRESHOLD) &
        F.col("avg_cpu").isNotNull() &
        F.col("avg_memory").isNotNull() &
        (F.col("total_cost") > 0)
    )

    # Step 4: Add an explanation for each candidate
    candidates = candidates.withColumn(
        "recommendation_type",
        F.lit("EC2_UNDERUTILIZATION")
    )

    candidates = candidates.withColumn(
        "reason",
        F.concat(
            F.lit("Low average CPU utilization: "),
            F.round(F.col("avg_cpu"), 2).cast("string"),
            F.lit("%, and memory utilization: "),
            F.round(F.col("avg_memory"), 2).cast("string"),
            F.lit("%.")
        )
    )

    # Step 5: Select useful output columns
    candidates = candidates.select(
        "resource_id",
        "service",
        "total_cost",
        "currency",
        "avg_cpu",
        "avg_memory",
        "avg_latency",
        "total_errors",
        "recommendation_type",
        "reason"
    )

    # Step 6: Show the most expensive candidates first
    candidates = candidates.orderBy(
        F.col("total_cost").desc()
    )

    return candidates


if __name__ == "__main__":

    result = analyze_infrastructure()

    print("\n===== INFRASTRUCTURE OPTIMIZATION CANDIDATES =====")

    result.show(truncate=False)

    # Save candidates for our recommendation engine
    result.write \
        .mode("overwrite") \
        .parquet("data/processed/infrastructure_candidates")

    print("\nInfrastructure analysis completed!")
