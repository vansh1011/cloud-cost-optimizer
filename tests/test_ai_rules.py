from datetime import datetime, timedelta, timezone

from analytics.ai_rules import apply_ai_rule_a1
from analytics.ai_rules import apply_ai_rule_a3
from analytics.ai_rules import apply_ai_rule_a5
from analytics.ai_rules import apply_ai_rule_a6


def make_records(count=5, interval_seconds=30, cost=0.01):
    start = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)

    records = []

    for index in range(count):
        records.append({
            "timestamp": (
                start + timedelta(seconds=index * interval_seconds)
            ).isoformat(),
            "application": "chatbot",
            "model": "Expensive-Model",
            "prompt_hash": "prompt_123",
            "request_id": f"request_{index}",
            "input_tokens": 1000,
            "output_tokens": 500,
            "retry_count": 1,
            "estimated_cost": cost,
        })

    return records


def test_five_calls_within_five_minutes_trigger_a1():
    candidates, _ = apply_ai_rule_a1(make_records())

    assert len(candidates) == 1
    assert candidates[0]["rule_id"] == "A1_LOOPS"


def test_four_calls_do_not_trigger_a1():
    candidates, _ = apply_ai_rule_a1(make_records(count=4))

    assert candidates == []


def test_calls_outside_five_minute_window_do_not_trigger_a1():
    records = make_records(interval_seconds=90)

    candidates, _ = apply_ai_rule_a1(records)

    assert candidates == []


def test_saving_excludes_the_first_call():
    candidates, _ = apply_ai_rule_a1(make_records())

    assert candidates[0]["estimated_saving"] == 0.04


def test_repeated_calls_have_zero_remaining_cost():
    _, updated_records = apply_ai_rule_a1(make_records())

    assert updated_records[0]["remaining_cost"] == 0.01

    for record in updated_records[1:]:
        assert record["remaining_cost"] == 0.0


def test_missing_pricing_skips_saving_estimate():
    records = make_records()
    records[2]["estimated_cost"] = None

    candidates, updated_records = apply_ai_rule_a1(records)

    assert candidates == []
    assert updated_records[0]["remaining_cost"] == 0.01


def test_different_prompt_hashes_are_not_grouped():
    records = make_records()
    records[-1]["prompt_hash"] = "different_prompt"

    candidates, _ = apply_ai_rule_a1(records)

    assert candidates == []


def test_different_applications_are_not_grouped():
    records = make_records()
    records[-1]["application"] = "another_app"

    candidates, _ = apply_ai_rule_a1(records)

    assert candidates == []


def test_monthly_saving_uses_observed_days():
    records = make_records()
    second_day = make_records()
    second_day[0]["timestamp"] = "2026-12-02T10:00:00+00:00"

    records.extend(second_day[:1])

    candidates, _ = apply_ai_rule_a1(records)

    assert candidates[0]["monthly_saving"] == 0.61
    from analytics.ai_rules import apply_ai_rule_a3


def make_a3_records(simple_count=5, complex_count=0, input_tokens=500):
    records = []

    for index in range(simple_count + complex_count):
        records.append({
            "timestamp": "2026-12-01T10:00:00+00:00",
            "application": "chatbot",
            "model": "Expensive-Model",
            "request_type": (
                "simple" if index < simple_count else "complex"
            ),
            "input_tokens": input_tokens,
            "output_tokens": 100,
            "estimated_cost": 0.004,
            "request_id": f"request_{index}",
        })

    return records


def test_a3_triggers_when_all_requests_are_simple():
    candidates, _ = apply_ai_rule_a3(make_a3_records())

    assert len(candidates) == 1
    assert candidates[0]["rule_id"] == "A3_MODEL_ROUTING"


def test_a3_does_not_trigger_below_80_percent_simple():
    records = make_a3_records(simple_count=3, complex_count=2)

    candidates, _ = apply_ai_rule_a3(records)

    assert candidates == []


def test_a3_does_not_trigger_when_average_input_is_1000_or_more():
    records = make_a3_records(input_tokens=1000)

    candidates, _ = apply_ai_rule_a3(records)

    assert candidates == []


def test_a3_calculates_model_price_difference():
    candidates, _ = apply_ai_rule_a3(make_a3_records())

    assert candidates[0]["estimated_saving"] == 0.019


def test_a3_updates_remaining_cost():
    _, updated_records = apply_ai_rule_a3(make_a3_records())

    assert updated_records[0]["remaining_cost"] < 0.004


def test_a3_does_not_count_requests_already_used_by_a1():
    records = make_a3_records()
    records[0]["remaining_cost"] = 0.0

    candidates, updated_records = apply_ai_rule_a3(records)

    assert candidates[0]["estimated_saving"] < 0.019
    assert updated_records[0]["remaining_cost"] == 0.0
    
    from analytics.ai_rules import apply_ai_rule_a5


def make_a5_records(
    count=3,
    prefix_tokens=2048,
    minutes_apart=2,
):
    records = []

    for index in range(count):
        records.append({
            "timestamp": (
                f"2026-12-01T10:{index * minutes_apart:02d}:00+00:00"
            ),
            "application": "chatbot",
            "model": "Expensive-Model",
            "prefix_hash": "same_prefix",
            "prefix_tokens": prefix_tokens,
            "input_tokens": 2500,
            "output_tokens": 100,
            "estimated_cost": 0.02,
            "request_id": f"request_{index}",
        })

    return records


def test_a5_triggers_for_repeated_prefix():
    candidates, _ = apply_ai_rule_a5(make_a5_records())

    assert len(candidates) == 1
    assert candidates[0]["rule_id"] == "A5_PROMPT_CACHING"


def test_a5_requires_at_least_two_calls():
    candidates, _ = apply_ai_rule_a5(make_a5_records(count=1))

    assert candidates == []


def test_a5_requires_1024_prefix_tokens():
    candidates, _ = apply_ai_rule_a5(
        make_a5_records(prefix_tokens=1000)
    )

    assert candidates == []


def test_a5_requires_reuse_within_five_minutes():
    candidates, _ = apply_ai_rule_a5(
        make_a5_records(minutes_apart=6)
    )

    assert candidates == []


def test_a5_requires_matching_prefix_hash():
    records = make_a5_records()
    records[1]["prefix_hash"] = "different_prefix"
    records[2]["prefix_hash"] = "another_prefix"

    candidates, _ = apply_ai_rule_a5(records)

    assert candidates == []


def test_a5_respects_remaining_cost():
    records = make_a5_records()
    records[1]["remaining_cost"] = 0.0

    candidates, updated_records = apply_ai_rule_a5(records)

    assert updated_records[1]["remaining_cost"] == 0.0
    assert candidates[0]["estimated_saving"] > 0
    
    from analytics.ai_rules import apply_ai_rule_a6


def make_a6_records():
    return [
        {
            "timestamp": "2026-12-01T10:00:00+00:00",
            "application": "chatbot",
            "model": "Expensive-Model",
            "is_realtime": 0,
            "estimated_cost": 0.02,
            "request_id": "request_1",
        },
        {
            "timestamp": "2026-12-01T10:01:00+00:00",
            "application": "chatbot",
            "model": "Expensive-Model",
            "is_realtime": 0,
            "estimated_cost": 0.02,
            "request_id": "request_2",
        },
    ]


def test_a6_triggers_for_non_realtime_requests():
    candidates, _ = apply_ai_rule_a6(make_a6_records())

    assert len(candidates) == 1
    assert candidates[0]["rule_id"] == "A6_BATCHING"


def test_a6_ignores_realtime_requests():
    records = make_a6_records()

    for record in records:
        record["is_realtime"] = 1

    candidates, _ = apply_ai_rule_a6(records)

    assert candidates == []


def test_a6_estimates_50_percent_saving():
    candidates, _ = apply_ai_rule_a6(make_a6_records())

    assert candidates[0]["estimated_saving"] == 0.02


def test_a6_respects_remaining_cost():
    records = make_a6_records()
    records[0]["remaining_cost"] = 0.0

    candidates, updated_records = apply_ai_rule_a6(records)

    assert updated_records[0]["remaining_cost"] == 0.0
    assert candidates[0]["estimated_saving"] == 0.01


def test_a6_groups_savings_by_application():
    records = make_a6_records()
    records[1]["application"] = "document-ai"

    candidates, _ = apply_ai_rule_a6(records)

    assert len(candidates) == 2