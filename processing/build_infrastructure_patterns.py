from pyspark.sql import functions as F

from processing.read_data import load_datasets
from processing.clean_data import clean_telemetry_data
from processing.spark_session import get_spark_session


OUTPUT_PATH = "data/processed/gold/infrastructure_usage_patterns"


def build_infrastructure_patterns():

    spark = get_spark_session()

    _, telemetry_df, _ = load_datasets()
    telemetry_df = clean_telemetry_data(telemetry_df)

    telemetry_df = (
        telemetry_df
        .withColumn(
            "event_timestamp",
            F.to_timestamp("timestamp")
        )
        .filter(F.col("event_timestamp").isNotNull())
        .withColumn(
            "event_date",
            F.to_date("event_timestamp")
        )
        .withColumn(
            "day_of_week",
            F.dayofweek("event_timestamp")
        )
        .withColumn(
            "hour_of_day",
            F.hour("event_timestamp")
        )
    )

    patterns_df = (
        telemetry_df
        .groupBy(
            "resource_id",
            "day_of_week",
            "hour_of_day"
        )
        .agg(
            F.avg("cpu_utilization").alias("avg_cpu"),
            F.avg("memory_utilization").alias("avg_memory"),
            F.avg("avg_latency_ms").alias("avg_latency"),
            F.sum("error_count").alias("total_errors"),
            F.countDistinct("event_date").alias("observed_days"),
            F.count("*").alias("sample_count")
        )
    )

    patterns_df = patterns_df.withColumn(
        "day_name",
        F.when(F.col("day_of_week") == 1, "Sunday")
        .when(F.col("day_of_week") == 2, "Monday")
        .when(F.col("day_of_week") == 3, "Tuesday")
        .when(F.col("day_of_week") == 4, "Wednesday")
        .when(F.col("day_of_week") == 5, "Thursday")
        .when(F.col("day_of_week") == 6, "Friday")
        .otherwise("Saturday")
    )

    patterns_df.write.mode("overwrite").parquet(
        OUTPUT_PATH
    )

    print("\n===== INFRASTRUCTURE USAGE PATTERNS =====")

    patterns_df.orderBy(
        "resource_id",
        "day_of_week",
        "hour_of_day"
    ).show(truncate=False)

    print(f"Saved usage patterns to: {OUTPUT_PATH}")

    return patterns_df


if __name__ == "__main__":
    build_infrastructure_patterns()