from pathlib import Path

from pyspark.sql import functions as F

from processing.spark_session import get_spark_session


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
GOLD_DIR = PROCESSED_DIR / "gold"

RESOURCE_INPUT = PROCESSED_DIR / "resource_cost_performance"
AI_DETAIL_INPUT = PROCESSED_DIR / "ai_usage_costs"

GOLD_OUTPUTS = {
    "infrastructure": GOLD_DIR / "gold_infrastructure",
    "ai_usage": GOLD_DIR / "gold_ai_usage",
    "application": GOLD_DIR / "gold_application",
    "overview": GOLD_DIR / "gold_overview",
}


def _read_required_parquet(spark, path: Path, dataset_name: str):
    """Read a required pipeline output and give a useful error if absent."""
    if not path.exists():
        raise FileNotFoundError(
            f"Required {dataset_name} input was not found: {path}. "
            "Run the integration and AI cost analysis steps first."
        )
    return spark.read.parquet(str(path))


def _write_gold_dataset(dataframe, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.write.mode("overwrite").parquet(str(path))


def build_gold_layer():
    spark = get_spark_session()

    # Inputs are produced by integrate_data.py and ai_cost_analysis.py.
    resource_df = _read_required_parquet(
        spark, RESOURCE_INPUT, "resource cost and performance"
    )
    ai_detail_df = _read_required_parquet(
        spark, AI_DETAIL_INPUT, "detailed AI usage cost"
    )

    # 1. Infrastructure Gold: resource-level CUR cost joined with telemetry.
    infrastructure_gold = (
        resource_df
        .withColumn("currency", F.lit("USD"))
        .withColumn("cost_basis", F.lit("AWS_CUR"))
    )

    # 2. AI usage Gold: preserve request/model-level detail for later AI rules.
    # estimated_cost is an estimate based on configured token prices, not a
    # direct AWS invoice amount. pricing_available identifies unknown models.
    ai_usage_gold = (
        ai_detail_df
        .withColumn("currency", F.lit("USD"))
        .withColumn("cost_basis", F.lit("TOKEN_PRICE_ESTIMATE"))
    )

    # 3. Application Gold: aggregate the detailed request records by app.
    application_gold = (
        ai_usage_gold
        .groupBy("application")
        .agg(
            F.sum("input_tokens").alias("total_input_tokens"),
            F.sum("output_tokens").alias("total_output_tokens"),
            F.sum("total_tokens").alias("total_tokens"),
            F.sum("estimated_cost").alias("total_estimated_cost"),
            F.count("*").alias("total_requests"),
            F.sum("retry_count").alias("total_retries"),
            F.avg("latency_ms").alias("avg_latency_ms"),
            F.countDistinct("model").alias("model_count"),
            F.sum(
                F.when(F.col("pricing_available") == True, 1).otherwise(0)
            ).alias("priced_requests"),
            F.sum(
                F.when(F.col("pricing_available") == False, 1).otherwise(0)
            ).alias("unpriced_requests"),
        )
        .withColumn(
            "total_estimated_cost",
            F.coalesce(F.col("total_estimated_cost"), F.lit(0.0)),
        )
        .withColumn(
            "estimated_cost_per_request",
            F.when(
                F.col("total_requests") > 0,
                F.col("total_estimated_cost") / F.col("total_requests"),
            ).otherwise(F.lit(0.0)),
        )
        .withColumn("currency", F.lit("USD"))
    )

    # 4. Overview: CUR already contains Bedrock charges in many exports.
    # Therefore, exclude Bedrock from the CUR cloud total before adding the
    # token-based AI estimate. This prevents counting the same AI workload
    # once from CUR and again from token pricing.
    non_bedrock_cur = resource_df.filter(
        ~F.lower(F.col("service")).contains("bedrock")
    )

    infrastructure_cost = (
        non_bedrock_cur
        .agg(F.coalesce(F.sum("total_cost"), F.lit(0.0)).alias("total_cost"))
        .withColumn("cost_category", F.lit("Cloud (excluding Bedrock)"))
        .withColumn("currency", F.lit("USD"))
        .withColumn("cost_basis", F.lit("AWS_CUR"))
        .withColumn(
            "note",
            F.lit("CUR costs excluding Bedrock to avoid overlap with AI usage estimates."),
        )
        .select("cost_category", "total_cost", "currency", "cost_basis", "note")
    )

    ai_cost = (
        ai_usage_gold
        .agg(
            F.coalesce(F.sum("estimated_cost"), F.lit(0.0)).alias("total_cost"),
            F.count("*").alias("total_requests"),
            F.sum(
                F.when(F.col("pricing_available") == True, 1).otherwise(0)
            ).alias("priced_requests"),
        )
        .withColumn("cost_category", F.lit("AI usage (estimated)"))
        .withColumn("currency", F.lit("USD"))
        .withColumn("cost_basis", F.lit("TOKEN_PRICE_ESTIMATE"))
        .withColumn(
            "note",
            F.concat(
                F.lit("Estimated from configured model token prices. Priced requests: "),
                F.coalesce(F.col("priced_requests"), F.lit(0)).cast("string"),
                F.lit(" / "),
                F.col("total_requests").cast("string"),
                F.lit("."),
            ),
        )
        .select("cost_category", "total_cost", "currency", "cost_basis", "note")
    )

    overview_gold = infrastructure_cost.unionByName(ai_cost)

    # Write all four independent Gold datasets.
    _write_gold_dataset(infrastructure_gold, GOLD_OUTPUTS["infrastructure"])
    _write_gold_dataset(ai_usage_gold, GOLD_OUTPUTS["ai_usage"])
    _write_gold_dataset(application_gold, GOLD_OUTPUTS["application"])
    _write_gold_dataset(overview_gold, GOLD_OUTPUTS["overview"])

    print("\n===== GOLD INFRASTRUCTURE =====")
    infrastructure_gold.show(truncate=False)

    print("\n===== GOLD AI USAGE =====")
    ai_usage_gold.show(5, truncate=False)

    print("\n===== GOLD APPLICATION =====")
    application_gold.show(truncate=False)

    print("\n===== GOLD OVERVIEW =====")
    overview_gold.show(truncate=False)

    print("\nGold layer created successfully!")

    return {
        "gold_infrastructure": str(GOLD_OUTPUTS["infrastructure"]),
        "gold_ai_usage": str(GOLD_OUTPUTS["ai_usage"]),
        "gold_application": str(GOLD_OUTPUTS["application"]),
        "gold_overview": str(GOLD_OUTPUTS["overview"]),
    }


if __name__ == "__main__":
    build_gold_layer()
