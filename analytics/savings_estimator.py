
from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


# Initial assumption for our V1 estimation
ESTIMATED_SAVINGS_RATE = 0.25


def estimate_savings():

    spark = get_spark_session()

    # Step 1: Read infrastructure candidates
    candidates = spark.read.parquet(
        "data/processed/infrastructure_candidates"
    )

    # Step 2: Estimate potential savings
    result = candidates.withColumn(
        "estimated_savings_observed_period",
        F.round(
            F.col("total_cost") * ESTIMATED_SAVINGS_RATE,
            2
        )
    )

    # Step 3: Calculate potential remaining cost
    result = result.withColumn(
        "estimated_optimized_cost",
        F.round(
            F.col("total_cost") -
            F.col("estimated_savings_observed_period"),
            2
        )
    )

    # Step 4: Store estimation assumption
    result = result.withColumn(
        "assumed_savings_rate",
        F.lit(ESTIMATED_SAVINGS_RATE)
    )

    # Step 5: Save results
    result.write \
        .mode("overwrite") \
        .parquet("data/processed/infrastructure_savings")

    print("\n===== INFRASTRUCTURE SAVINGS ESTIMATION =====")

    result.select(
        "resource_id",
        "total_cost",
        "assumed_savings_rate",
        "estimated_savings_observed_period",
        "estimated_optimized_cost",
        "currency"
    ).show(truncate=False)

    print("\nSavings estimation completed!")

    return result


if __name__ == "__main__":
    estimate_savings()
