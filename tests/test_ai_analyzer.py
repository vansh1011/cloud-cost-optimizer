
from analytics.ai_analyzer import analyze_ai_usage


def test_analyzer_returns_candidates_and_updated_records():
    records = [
        {
            "timestamp": "2026-12-01T10:00:00+00:00",
            "application": "chatbot",
            "model": "Expensive-Model",
            "request_type": "simple",
            "input_tokens": 500,
            "output_tokens": 100,
            "estimated_cost": 0.004,
            "request_id": "request_1",
            "is_realtime": 0,
        }
    ]

    candidates, updated_records = analyze_ai_usage(records)

    assert isinstance(candidates, list)
    assert isinstance(updated_records, list)
    assert len(updated_records) == 1
    assert "remaining_cost" in updated_records[0]


def test_analyzer_does_not_modify_original_records():
    records = [
        {
            "timestamp": "2026-12-01T10:00:00+00:00",
            "application": "chatbot",
            "model": "Expensive-Model",
            "request_type": "simple",
            "input_tokens": 500,
            "output_tokens": 100,
            "estimated_cost": 0.004,
            "request_id": "request_1",
            "is_realtime": 0,
        }
    ]

    analyze_ai_usage(records)

    assert "remaining_cost" not in records[0]
