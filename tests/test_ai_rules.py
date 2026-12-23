from datetime import datetime, timedelta, timezone

from analytics.ai_rules import apply_ai_rule_a1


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