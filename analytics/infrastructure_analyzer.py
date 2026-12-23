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

    # Step 1: Read infrastructure Gold data.
    resource_df = spark.read.parquet(
        str(GOLD_INFRASTRUCTURE_PATH)
    )

    # Step 2: Validate required columns.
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

    missing_columns = (
        required_columns - set(resource_df.columns)
    )

    if missing_columns:
        raise ValueError(
            "Infrastructure Gold dataset is missing required "
            f"columns: {', '.join(sorted(missing_columns))}"
        )

    # Step 3: Convert Spark rows into Python dictionaries.
    resource_rows = (
        row.asDict(recursive=True)
        for row in resource_df.toLocalIterator()
    )

    # Step 4: Execute independent Python rules.
    candidates = apply_infrastructure_rules(
        resource_rows
    )

    # Step 5: Prepare the output schema.
    output_schema = (
        resource_df.schema
        .add(
            T.StructField(
                "recommendation_type",
                T.StringType(),
                True,
            )
        )
        .add(
            T.StructField(
                "rule_id",
                T.StringType(),
                True,
            )
        )
        .add(
            T.StructField(
                "reason",
                T.StringType(),
                True,
            )
        )
        .add(
            T.StructField(
                "rule_version",
                T.StringType(),
                True,
            )
        )
    )

    # Step 6: Convert candidates back into Spark.
    result = spark.createDataFrame(
        candidates,
        schema=output_schema,
    )

    result = result.orderBy(
        "total_cost",
        ascending=False,
    )

    # Step 7: Save candidates.
    CANDIDATES_OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result.write.mode("overwrite").parquet(
        str(CANDIDATES_OUTPUT_PATH)
    )

    print(
        "\n===== INFRASTRUCTURE OPTIMIZATION CANDIDATES ====="
    )

    result.select(
        "resource_id",
        "service",
        "total_cost",
        "avg_cpu",
        "avg_memory",
        "recommendation_type",
        "rule_id",
        "reason",
    ).show(truncate=False)

    print(
        f"Infrastructure analysis completed: "
        f"{result.count()} candidates"
    )

    return result


if __name__ == "__main__":
    analyze_infrastructure()