from pyspark.sql import functions as F

from processing.read_data import load_datasets


def _cast_numeric_columns(df, columns):
    """Cast present numeric columns without requiring optional fields."""
    for column, data_type in columns.items():
        if column in df.columns:
            df = df.withColumn(
                column,
                F.regexp_replace(F.col(column).cast("string"), ",", "")
                 .cast(data_type),
            )
    return df


def clean_cur_data(df):
    """
    Clean standardized CUR data.

    Required fields are guaranteed by upload validation or sample schema.
    Unknown source columns are retained for later rules/evidence.
    """
    df = _cast_numeric_columns(
        df,
        {
            "usage_quantity": "double",
            "cost": "double",
        },
    )

    df = df.dropDuplicates()

    df = df.dropna(
        subset=["usage_date", "resource_id", "service", "cost"]
    )

    df = df.filter(
        F.col("cost").isNotNull() &
        (F.col("cost") >= 0) &
        (F.col("usage_quantity").isNull() |
         (F.col("usage_quantity") >= 0))
    )

    return df


def clean_telemetry_data(df):
    """Clean telemetry metrics and remove invalid utilization readings."""
    df = _cast_numeric_columns(
        df,
        {
            "cpu_utilization": "double",
            "memory_utilization": "double",
            "avg_latency_ms": "double",
            "error_count": "double",
        },
    )

    df = df.dropDuplicates()
    df = df.dropna(subset=["timestamp", "resource_id"])

    df = df.filter(
        F.col("cpu_utilization").isNotNull() &
        F.col("memory_utilization").isNotNull() &
        F.col("avg_latency_ms").isNotNull() &
        F.col("error_count").isNotNull() &
        F.col("cpu_utilization").between(0, 100) &
        F.col("memory_utilization").between(0, 100) &
        (F.col("avg_latency_ms") >= 0) &
        (F.col("error_count") >= 0)
    )

    return df


def clean_ai_usage_data(df):
    """Clean token-usage records while preserving optional metadata columns."""
    df = _cast_numeric_columns(
        df,
        {
            "input_tokens": "long",
            "output_tokens": "long",
            "latency_ms": "double",
            "retry_count": "long",
            "prefix_tokens": "long",
        },
    )

    df = df.dropDuplicates()
    df = df.dropna(subset=["timestamp", "application", "model"])

    df = df.filter(
        F.col("input_tokens").isNotNull() &
        F.col("output_tokens").isNotNull() &
        F.col("latency_ms").isNotNull() &
        F.col("retry_count").isNotNull() &
        (F.col("input_tokens") >= 0) &
        (F.col("output_tokens") >= 0) &
        (F.col("latency_ms") >= 0) &
        (F.col("retry_count") >= 0)
    )

    if "prefix_tokens" in df.columns:
        df = df.filter(
            F.col("prefix_tokens").isNull() |
            (F.col("prefix_tokens") >= 0)
        )

    return df


if __name__ == "__main__":
    cur, telemetry, ai_usage = load_datasets()

    cur = clean_cur_data(cur)
    telemetry = clean_telemetry_data(telemetry)
    ai_usage = clean_ai_usage_data(ai_usage)

    print("\\nClean CUR Data:")
    cur.show(5, truncate=False)

    print("\\nClean Telemetry Data:")
    telemetry.show(5, truncate=False)

    print("\\nClean AI Usage Data:")
    ai_usage.show(5, truncate=False)
