
from pathlib import Path

from pyspark.sql import types as T

from processing.spark_session import get_spark_session
from analytics.infrastructure_rules import apply_infrastructure_rules


PROJECT_ROOT = Path(__file__).resolve().parents[1]

GOLD_INFRASTRUCTURE_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gold"
    / "gold_infrastructure"
)

USAGE_PATTERNS_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "gold"
    / "infrastructure_usage_patterns"
)

CANDIDATES_OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "infrastructure_candidates"
)


def analyze_infrastructure():
    spark = get_spark_session()

    if not GOLD_INFRASTRUCTURE_PATH.exists():
        raise FileNotFoundError(
            f"Infrastructure Gold dataset not found: "
            f"{GOLD_INFRASTRUCTURE_PATH}. "
            "Run processing.build_gold first."
        )

    if not USAGE_PATTERNS_PATH.exists():
        raise FileNotFoundError(
            f"Infrastructure usage patterns not found: "
            f"{USAGE_PATTERNS_PATH}. "
            "Run processing.build_infrastructure_patterns first."
        )

    resource_df = spark.read.parquet(
        str(GOLD_INFRASTRUCTURE_PATH)
    )

    patterns_df = spark.read.parquet(
        str(USAGE_PATTERNS_PATH)
    )

    required_columns = {
        "resource_id",
        "service",
        "total_cost",
        "currency",
        "avg_cpu",
        "avg_memory",
        "avg_latency",
        "total_errors",
    }

    missing_columns = required_columns - set(resource_df.columns)

    if missing_columns:
        raise ValueError(
            "Infrastructure Gold dataset is missing required "
            f"columns: {', '.join(sorted(missing_columns))}"
        )

    pattern_columns = {
        "resource_id",
        "day_of_week",
        "hour_of_day",
        "avg_cpu",
        "avg_memory",
        "avg_latency",
        "total_errors",
        "observed_days",
    }

    missing_patterns = pattern_columns - set(patterns_df.columns)

    if missing_patterns:
        raise ValueError(
            "Infrastructure patterns dataset is missing required "
            f"columns: {', '.join(sorted(missing_patterns))}"
        )

    resource_rows = [
        row.asDict(recursive=True)
        for row in resource_df.toLocalIterator()
    ]

    pattern_rows = [
        row.asDict(recursive=True)
        for row in patterns_df.toLocalIterator()
    ]

    candidates = apply_infrastructure_rules(
        resource_rows,
        pattern_rows,
    )

    output_schema = (
        resource_df.schema
        .add(T.StructField("recommendation_type", T.StringType(), True))
        .add(T.StructField("rule_id", T.StringType(), True))
        .add(T.StructField("reason", T.StringType(), True))
        .add(T.StructField("rule_version", T.StringType(), True))
    )

    result = spark.createDataFrame(
        candidates,
        schema=output_schema,
    )

    result = result.orderBy("total_cost", ascending=False)

    CANDIDATES_OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.write.mode("overwrite").parquet(
        str(CANDIDATES_OUTPUT_PATH)
    )

    print("\n===== INFRASTRUCTURE OPTIMIZATION CANDIDATES =====")

    result.select(
        "resource_id",
        "service",
        "total_cost",
        "recommendation_type",
        "rule_id",
        "reason",
    ).show(truncate=False)

    print(
        f"Infrastructure analysis completed: {result.count()} candidates"
    )

    return result


if __name__ == "__main__":
    analyze_infrastructure()
