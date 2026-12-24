import os

from pyspark.sql import functions as F
from pyspark.sql.window import Window

from processing.spark_session import get_spark_session
from recommendations.recommendation_schema import RECOMMENDATION_COLUMNS


INFRASTRUCTURE_PATH = "data/processed/infrastructure_candidates"
AI_PATH = "data/processed/ai_candidates"
RECOMMENDATIONS_PATH = "data/processed/recommendations"

RULE_VERSION = "v1"


def prepare_infrastructure_candidates(spark):
    df = spark.read.parquet(INFRASTRUCTURE_PATH)

    current_state = F.concat_ws(
        " | ",
        F.when(
            F.col("instance_type").isNotNull(),
            F.concat(F.lit("Instance type: "), F.col("instance_type")),
        ),
        F.when(
            F.col("avg_cpu").isNotNull(),
            F.concat(F.lit("Average CPU: "), F.col("avg_cpu").cast("string"), F.lit("%")),
        ),
        F.when(
            F.col("avg_memory").isNotNull(),
            F.concat(F.lit("Average memory: "), F.col("avg_memory").cast("string"), F.lit("%")),
        ),
    )

    return df.select(
        F.lit(None).cast("string").alias("recommendation_id"),
        F.col("rule_id"),
        F.col("rule_version"),
        F.lit("INFRASTRUCTURE").alias("category"),
        F.col("resource_id").alias("target"),
        F.col("resource_id"),
        F.col("service"),
        F.col("recommendation_type"),
        F.col("title"),
        current_state.alias("current_state"),
        F.col("proposed_action"),
        F.coalesce(
            F.col("monthly_saving"),
            F.lit(0.0),
        ).cast("double").alias("monthly_saving"),
        F.coalesce(F.col("currency"), F.lit("USD")).alias("currency"),
        F.col("performance_impact"),
        F.col("impact_note"),
        F.col("confidence").cast("double").alias("confidence"),
        F.col("reason").alias("rationale"),
        F.col("evidence").cast("string").alias("evidence"),
    )


def prepare_ai_candidates(spark):
    df = spark.read.parquet(AI_PATH)

    return df.select(
        F.lit(None).cast("string").alias("recommendation_id"),
        F.col("rule_id"),
        F.col("rule_version"),
        F.upper(F.col("category")).alias("category"),
        F.col("target"),
        F.lit(None).cast("string").alias("resource_id"),
        F.lit(None).cast("string").alias("service"),
        F.lit(None).cast("string").alias("recommendation_type"),
        F.col("title"),
        F.col("current_state"),
        F.col("proposed_action"),
        F.coalesce(
            F.col("monthly_saving"),
            F.lit(0.0),
        ).cast("double").alias("monthly_saving"),
        F.lit("USD").alias("currency"),
        F.col("performance_impact"),
        F.col("impact_note"),
        F.col("confidence").cast("double").alias("confidence"),
        F.col("rationale"),
        F.col("evidence").cast("string").alias("evidence"),
    )


def generate_recommendation_ids(df):
    return df.withColumn(
        "recommendation_id",
        F.sha2(
            F.concat_ws(
                ":",
                F.col("category"),
                F.col("rule_id"),
                F.col("target"),
            ),
            256,
        ),
    )


def normalize_recommendations(df):
    df = df.withColumn(
        "confidence",
        F.least(
            F.lit(1.0),
            F.greatest(
                F.lit(0.0),
                F.coalesce(F.col("confidence"), F.lit(0.0)),
            ),
        ),
    )

    df = df.withColumn(
        "monthly_saving",
        F.greatest(
            F.lit(0.0),
            F.coalesce(F.col("monthly_saving"), F.lit(0.0)),
        ),
    )

    df = df.withColumn(
        "status",
        F.lit("PENDING"),
    ).withColumn(
        "decision_at",
        F.lit(None).cast("timestamp"),
    ).withColumn(
        "rejection_reason",
        F.lit(None).cast("string"),
    ).withColumn(
        "generated_at",
        F.current_timestamp(),
    ).withColumn(
        "priority_score",
        F.lit(None).cast("double"),
    ).withColumn(
        "priority",
        F.lit(None).cast("string"),
    ).withColumn(
        "priority_rank",
        F.lit(None).cast("integer"),
    )

    return df


def resolve_infrastructure_conflicts(df):
    """
    Keep one infrastructure recommendation per resource.

    INFRA-R1 through INFRA-R4 take precedence over INFRA-R5.
    Within the same precedence group, retain the recommendation
    with the highest monthly saving.
    """

    infrastructure = df.filter(
        F.col("category") == "INFRASTRUCTURE"
    )

    other_categories = df.filter(
        F.col("category") != "INFRASTRUCTURE"
    )

    window = Window.partitionBy("target").orderBy(
        F.when(
            F.col("rule_id").isin(
                "INFRA-R1",
                "INFRA-R2",
                "INFRA-R3",
                "INFRA-R4",
            ),
            0,
        ).when(
            F.col("rule_id") == "INFRA-R5",
            1,
        ).otherwise(2),
        F.col("monthly_saving").desc(),
        F.col("confidence").desc(),
    )

    infrastructure = (
        infrastructure
        .withColumn("_conflict_rank", F.row_number().over(window))
        .filter(F.col("_conflict_rank") == 1)
        .drop("_conflict_rank")
    )

    return infrastructure.unionByName(other_categories)


def preserve_previous_decisions(spark, new_df):
    """
    Preserve owner decisions before the old recommendations
    directory gets overwritten.
    """

    if not os.path.exists(RECOMMENDATIONS_PATH):
        return new_df

    previous = spark.read.parquet(RECOMMENDATIONS_PATH)

    if "decision_at" not in previous.columns:
        previous = previous.withColumn(
            "decision_at",
            F.lit(None).cast("timestamp"),
        )

    if "rejection_reason" not in previous.columns:
        previous = previous.withColumn(
            "rejection_reason",
            F.lit(None).cast("string"),
        )

    # Materialize previous decisions in memory.
    previous_decisions = previous.select(
        "recommendation_id",
        "status",
        "decision_at",
        "rejection_reason",
    ).collect()

    # Create a new DataFrame independent of the old Parquet files.
    decision_schema = """
        recommendation_id STRING,
        previous_status STRING,
        previous_decision_at TIMESTAMP,
        previous_rejection_reason STRING
    """

    decisions_df = spark.createDataFrame(
        [
            (
                row["recommendation_id"],
                row["status"],
                row["decision_at"],
                row["rejection_reason"],
            )
            for row in previous_decisions
        ],
        schema=decision_schema,
    )

    df = new_df.join(
        decisions_df,
        on="recommendation_id",
        how="left",
    )

    has_decision = F.col("previous_status").isin(
        "ACCEPTED",
        "REJECTED",
    )

    return (
        df.withColumn(
            "status",
            F.when(has_decision, F.col("previous_status"))
            .otherwise(F.lit("PENDING")),
        )
        .withColumn(
            "decision_at",
            F.when(has_decision, F.col("previous_decision_at"))
            .otherwise(F.lit(None).cast("timestamp")),
        )
        .withColumn(
            "rejection_reason",
            F.when(
                F.col("previous_status") == "REJECTED",
                F.col("previous_rejection_reason"),
            ).otherwise(F.lit(None).cast("string")),
        )
        .drop(
            "previous_status",
            "previous_decision_at",
            "previous_rejection_reason",
        )
    )
def generate_recommendations():
    spark = get_spark_session()

    print("Reading infrastructure candidates...")
    infrastructure_df = prepare_infrastructure_candidates(spark)

    print("Reading AI candidates...")
    ai_df = prepare_ai_candidates(spark)

    print("Combining candidate datasets...")
    combined_df = infrastructure_df.unionByName(ai_df)

    combined_df = generate_recommendation_ids(combined_df)
    combined_df = normalize_recommendations(combined_df)

    # Avoid duplicate candidate rows with the same stable ID.
    combined_df = combined_df.dropDuplicates(["recommendation_id"])

    print("Resolving infrastructure conflicts...")
    combined_df = resolve_infrastructure_conflicts(combined_df)

    print("Preserving previous owner decisions...")
    combined_df = preserve_previous_decisions(spark, combined_df)

    recommendations_df = combined_df.select(
        *RECOMMENDATION_COLUMNS
    )

    recommendations_df.write.mode("overwrite").parquet(
        RECOMMENDATIONS_PATH
    )

    print("\n===== CONSOLIDATED RECOMMENDATIONS =====")

    recommendations_df.show(truncate=False)

    print(
        f"\nTotal recommendations: {recommendations_df.count()}"
    )

    print("Recommendation consolidation completed!")

    return recommendations_df


if __name__ == "__main__":
    generate_recommendations()