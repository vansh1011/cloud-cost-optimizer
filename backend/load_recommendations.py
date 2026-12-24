
import json

from sqlalchemy import text

from backend.database import engine
from processing.spark_session import get_spark_session


PARQUET_PATH = "data/processed/ranked_recommendations"


def prepare_evidence(value):
    """Convert evidence into valid JSON for PostgreSQL JSONB."""

    if value is None:
        return None

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            value = {"raw": value}

    return json.dumps(value, default=str)


def load_recommendations():

    spark = get_spark_session()

    print("Reading ranked recommendations...")

    df = spark.read.parquet(PARQUET_PATH)

    rows = df.collect()

    if not rows:
        print("No recommendations found to load.")
        return

    records = []

    for row in rows:

        data = row.asDict(recursive=True)

        records.append({
            "recommendation_id": data.get("recommendation_id"),
            "rule_id": data.get("rule_id"),
            "rule_version": data.get("rule_version"),
            "category": data.get("category"),
            "target": data.get("target"),
            "resource_id": data.get("resource_id"),
            "service": data.get("service"),
            "recommendation_type": data.get("recommendation_type"),
            "title": data.get("title"),
            "current_state": data.get("current_state"),
            "proposed_action": data.get("proposed_action"),
            "rationale": data.get("rationale"),
            "monthly_saving": data.get("monthly_saving"),
            "currency": data.get("currency"),
            "performance_impact": data.get("performance_impact"),
            "impact_note": data.get("impact_note"),
            "confidence": data.get("confidence"),
            "evidence": prepare_evidence(data.get("evidence")),
            "generated_at": data.get("generated_at"),
            "priority_score": data.get("priority_score"),
            "priority": data.get("priority"),
            "priority_rank": data.get("priority_rank")
        })

    insert_query = text("""
        INSERT INTO recommendations (
            recommendation_id,
            rule_id,
            rule_version,
            category,
            target,
            resource_id,
            service,
            recommendation_type,
            title,
            current_state,
            proposed_action,
            rationale,
            monthly_saving,
            currency,
            performance_impact,
            impact_note,
            confidence,
            evidence,
            generated_at,
            priority_score,
            priority,
            priority_rank,
            status
        )
        VALUES (
            :recommendation_id,
            :rule_id,
            :rule_version,
            :category,
            :target,
            :resource_id,
            :service,
            :recommendation_type,
            :title,
            :current_state,
            :proposed_action,
            :rationale,
            :monthly_saving,
            :currency,
            :performance_impact,
            :impact_note,
            :confidence,
            CAST(:evidence AS JSONB),
            :generated_at,
            :priority_score,
            :priority,
            :priority_rank,
            'PENDING'
        )
        ON CONFLICT (recommendation_id)
        DO UPDATE SET
            rule_id = EXCLUDED.rule_id,
            rule_version = EXCLUDED.rule_version,
            category = EXCLUDED.category,
            target = EXCLUDED.target,
            resource_id = EXCLUDED.resource_id,
            service = EXCLUDED.service,
            recommendation_type = EXCLUDED.recommendation_type,
            title = EXCLUDED.title,
            current_state = EXCLUDED.current_state,
            proposed_action = EXCLUDED.proposed_action,
            rationale = EXCLUDED.rationale,
            monthly_saving = EXCLUDED.monthly_saving,
            currency = EXCLUDED.currency,
            performance_impact = EXCLUDED.performance_impact,
            impact_note = EXCLUDED.impact_note,
            confidence = EXCLUDED.confidence,
            evidence = EXCLUDED.evidence,
            generated_at = EXCLUDED.generated_at,
            priority_score = EXCLUDED.priority_score,
            priority = EXCLUDED.priority,
            priority_rank = EXCLUDED.priority_rank;
    """)

    print(f"Loading {len(records)} recommendations into PostgreSQL...")

    with engine.begin() as connection:
        connection.execute(insert_query, records)

    print(f"Successfully loaded {len(records)} recommendations!")


if __name__ == "__main__":
    load_recommendations()
