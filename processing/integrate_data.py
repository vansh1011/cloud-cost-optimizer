
from pyspark.sql import functions as F

from processing.read_data import load_datasets
from processing.clean_data import (
    clean_cur_data,
    clean_telemetry_data
)


def integrate_cost_and_telemetry():

    # Step 1: Load datasets
    cur_df, telemetry_df, _ = load_datasets()

    # Step 2: Clean datasets
    cur_df = clean_cur_data(cur_df)
    telemetry_df = clean_telemetry_data(telemetry_df)

    # Step 3: Calculate total cost per resource
    cost_summary = (
        cur_df
        .groupBy("resource_id", "service")
        .agg(
            F.sum("cost").alias("total_cost")
        )
    )

    # Step 4: Calculate average performance per resource
    telemetry_summary = (
        telemetry_df
        .groupBy("resource_id")
        .agg(
            F.avg("cpu_utilization").alias("avg_cpu"),
            F.avg("memory_utilization").alias("avg_memory"),
            F.avg("avg_latency_ms").alias("avg_latency"),
            F.sum("error_count").alias("total_errors")
        )
    )

    # Step 5: Connect cost and performance
    integrated_df = cost_summary.join(
        telemetry_summary,
        on="resource_id",
        how="left"
    )

    return integrated_df


if __name__ == "__main__":

    result = integrate_cost_and_telemetry()

    print("\n===== RESOURCE COST & PERFORMANCE =====")

    result.show(truncate=False)

    # Save the integrated dataset
    result.write \
        .mode("overwrite") \
        .parquet("data/processed/resource_cost_performance")

    print("\nIntegrated dataset saved successfully!")
