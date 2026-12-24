
from pyspark.sql import functions as F

from processing.read_data import load_datasets
from processing.clean_data import (
    clean_cur_data,
    clean_telemetry_data
)


INSTANCE_HOURLY_PRICES = {
    "m5.large": 0.096,
    "m5.xlarge": 0.192,
    "m5.2xlarge": 0.384,
    "r5.large": 0.126,
    "t3.large": 0.0832,
}


def _optional_column(df, column, data_type="string"):
    if column in df.columns:
        return F.col(column)
    return F.lit(None).cast(data_type)


def _first_available(df, columns):
    available = [
        F.col(column)
        for column in columns
        if column in df.columns
    ]

    if not available:
        return F.lit(None).cast("string")

    return F.coalesce(*available)


def _extract_resource_metadata(cur_df):
    environment = _first_available(
        cur_df,
        [
            "environment",
            "resource_tags_user_environment",
            "tags_environment",
        ]
    )

    if "resource_tags" in cur_df.columns:
        tag_environment = F.get_json_object(
            F.col("resource_tags"),
            "$.user_environment"
        )
        environment = F.coalesce(environment, tag_environment)

    workload_group = _first_available(
        cur_df,
        [
            "workload_group",
            "resource_tags_user_workload_group",
        ]
    )

    application = _first_available(
        cur_df,
        [
            "application",
            "resource_tags_user_application",
        ]
    )

    return (
        cur_df
        .withColumn("environment", environment)
        .withColumn("workload_group", workload_group)
        .withColumn("application", application)
    )


def _add_reference_hourly_price(df):
    price_expression = F.lit(None).cast("double")

    for instance_type, price in INSTANCE_HOURLY_PRICES.items():
        price_expression = F.when(
            F.col("instance_type") == instance_type,
            F.lit(price)
        ).otherwise(price_expression)

    return (
        df
        .withColumn("hourly_price_usd", price_expression)
        .withColumn(
            "price_basis",
            F.when(
                F.col("hourly_price_usd").isNotNull(),
                F.lit("SAMPLE_REFERENCE_ASSUMPTION")
            ).otherwise(F.lit("UNKNOWN"))
        )
    )


def integrate_cost_and_telemetry():
    cur_df, telemetry_df, _ = load_datasets()

    cur_df = clean_cur_data(cur_df)
    telemetry_df = clean_telemetry_data(telemetry_df)

    cur_df = _extract_resource_metadata(cur_df)

    if "instance_type" not in cur_df.columns:
        cur_df = cur_df.withColumn(
            "instance_type",
            F.lit(None).cast("string")
        )

    cost_summary = (
        cur_df
        .groupBy("resource_id", "service")
        .agg(
            F.sum("cost").alias("total_cost"),
            F.first("instance_type", ignorenulls=True).alias(
                "instance_type"
            ),
            F.first("environment", ignorenulls=True).alias(
                "environment"
            ),
            F.first("workload_group", ignorenulls=True).alias(
                "workload_group"
            ),
            F.first("application", ignorenulls=True).alias(
                "application"
            ),
            F.first(
                _optional_column(cur_df, "pricing_term"),
                ignorenulls=True
            ).alias("pricing_term")
        )
    )

    cost_summary = _add_reference_hourly_price(cost_summary)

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
            "event_hour",
            F.date_trunc("hour", F.col("event_timestamp"))
        )
    )

    telemetry_summary = (
        telemetry_df
        .groupBy("resource_id")
        .agg(
            F.avg("cpu_utilization").alias("avg_cpu"),
            F.avg("memory_utilization").alias("avg_memory"),
            F.expr(
                "percentile_approx(cpu_utilization, 0.95, 10000)"
            ).alias("p95_cpu"),
            F.expr(
                "percentile_approx(memory_utilization, 0.95, 10000)"
            ).alias("p95_memory"),
            F.avg("avg_latency_ms").alias("avg_latency"),
            F.sum("error_count").alias("total_errors"),
            F.countDistinct("event_date").alias("observed_days"),
            F.countDistinct("event_hour").alias("observed_hours"),
            F.min("event_timestamp").alias("telemetry_start"),
            F.max("event_timestamp").alias("telemetry_end")
        )
        .withColumn(
            "expected_hours",
            (
                F.datediff(
                    F.to_date("telemetry_end"),
                    F.to_date("telemetry_start")
                ) + 1
            ) * 24
        )
        .withColumn(
            "telemetry_coverage",
            F.when(
                F.col("expected_hours") > 0,
                F.col("observed_hours") / F.col("expected_hours")
            ).otherwise(F.lit(0.0))
        )
    )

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

    result.write \
        .mode("overwrite") \
        .parquet("data/processed/resource_cost_performance")

    print("\nIntegrated dataset saved successfully!")
