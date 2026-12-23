
import json
from pathlib import Path

from pyspark.sql import types as T

from processing.ai_cost_analysis import calculate_ai_costs
from analytics.ai_rules import (
    apply_ai_rule_a1,
    apply_ai_rule_a3,
    apply_ai_rule_a5,
    apply_ai_rule_a6,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

OUTPUT_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "ai_candidates"
)


def analyze_ai_usage():
    detail_df, _ = calculate_ai_costs()

    usage_records = [
        row.asDict(recursive=True)
        for row in detail_df.toLocalIterator()
    ]

    all_candidates = []

    rules = [
        apply_ai_rule_a1,
        apply_ai_rule_a3,
        apply_ai_rule_a5,
        apply_ai_rule_a6,
    ]

    for apply_rule in rules:
        candidates, usage_records = apply_rule(usage_records)
        all_candidates.extend(candidates)

    candidate_schema = T.StructType([
        T.StructField("rule_id", T.StringType(), True),
        T.StructField("rule_version", T.StringType(), True),
        T.StructField("category", T.StringType(), True),
        T.StructField("target", T.StringType(), True),
        T.StructField("title", T.StringType(), True),
        T.StructField("current_state", T.StringType(), True),
        T.StructField("proposed_action", T.StringType(), True),
        T.StructField("estimated_saving", T.DoubleType(), True),
        T.StructField("monthly_saving", T.DoubleType(), True),
        T.StructField("performance_impact", T.StringType(), True),
        T.StructField("impact_note", T.StringType(), True),
        T.StructField("confidence", T.DoubleType(), True),
        T.StructField("rationale", T.StringType(), True),
        T.StructField("evidence", T.StringType(), True),
    ])

    output_rows = [
        {
            **candidate,
            "evidence": json.dumps(candidate["evidence"], default=str),
        }
        for candidate in all_candidates
    ]

    result_df = detail_df.sparkSession.createDataFrame(
        output_rows,
        schema=candidate_schema,
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result_df.write.mode("overwrite").parquet(
        str(OUTPUT_PATH)
    )

    print("\n===== AI OPTIMIZATION CANDIDATES =====")

    result_df.select(
        "rule_id",
        "target",
        "monthly_saving",
        "confidence",
    ).show(truncate=False)

    print(
        f"AI analysis completed: {len(all_candidates)} candidates"
    )

    print(f"Saved candidates to: {OUTPUT_PATH}")

    return result_df


if __name__ == "__main__":
    analyze_ai_usage()
