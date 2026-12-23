from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
import math


RULE_VERSION = "v1"
A1_MIN_CALLS = 5
A1_WINDOW_MINUTES = 5
A1_BASE_CONFIDENCE = 0.90


def _parse_timestamp(value):
    if isinstance(value, datetime):
        timestamp = value
    elif isinstance(value, str):
        try:
            timestamp = datetime.fromisoformat(
                value.strip().replace("Z", "+00:00")
            )
        except ValueError:
            return None
    else:
        return None

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    return timestamp.astimezone(timezone.utc)


def _as_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(number):
        return None

    return number


def _get_observed_days(records):
    days = set()

    for record in records:
        timestamp = _parse_timestamp(record.get("timestamp"))

        if timestamp is not None:
            days.add(timestamp.date())

    return len(days)


def _find_a1_groups(records):
    grouped = defaultdict(list)

    for index, record in enumerate(records):
        application = record.get("application")
        prompt_hash = record.get("prompt_hash")
        timestamp = _parse_timestamp(record.get("timestamp"))

        if not application or not prompt_hash or timestamp is None:
            continue

        grouped[(str(application), str(prompt_hash))].append(
            (timestamp, index, record)
        )

    matches = []

    for (application, prompt_hash), calls in grouped.items():
        calls.sort(key=lambda item: item[0])

        start = 0

        while start < len(calls):
            end = start + 1

            while end < len(calls):
                elapsed = (
                    calls[end][0] - calls[start][0]
                ).total_seconds()

                if elapsed > A1_WINDOW_MINUTES * 60:
                    break

                end += 1

            window = calls[start:end]

            if len(window) >= A1_MIN_CALLS:
                matches.append({
                    "application": application,
                    "prompt_hash": prompt_hash,
                    "calls": window,
                })

                start = end
            else:
                start += 1

    return matches


def apply_ai_rule_a1(
    usage_records: Iterable[Mapping],
) -> tuple[list[dict], list[dict]]:
    records = [dict(record) for record in usage_records]

    for record in records:
        cost = _as_number(record.get("estimated_cost"))
        record["remaining_cost"] = max(cost, 0.0) if cost is not None else None

    observed_days = _get_observed_days(records)

    if observed_days == 0:
        return [], records

    monthly_factor = 30.4 / observed_days
    confidence = A1_BASE_CONFIDENCE * min(1.0, observed_days / 14)

    candidates = []

    for group in _find_a1_groups(records):
        calls = group["calls"]

        # Keep the first call and estimate savings from the repeated calls.
        repeated_calls = calls[1:]

        costs = [
            _as_number(call[2].get("estimated_cost"))
            for call in calls
        ]

        # Do not estimate savings when any call has unknown pricing.
        if any(cost is None or cost < 0 for cost in costs):
            continue

        saving = sum(costs[1:])

        if saving <= 0:
            continue

        affected_ids = []

        for _, index, record in repeated_calls:
            records[index]["remaining_cost"] = 0.0

            request_id = record.get("request_id")
            affected_ids.append(
                str(request_id) if request_id else f"row_{index}"
            )

        application = group["application"]
        prompt_hash = group["prompt_hash"]

        candidates.append({
            "rule_id": "A1_LOOPS",
            "rule_version": RULE_VERSION,
            "category": "AI",
            "target": f"{application}:{prompt_hash}",
            "title": "Repeated AI calls detected",
            "current_state": (
                f"{len(calls)} calls used the same prompt "
                f"within {A1_WINDOW_MINUTES} minutes."
            ),
            "proposed_action": (
                "Review the retry and loop logic. Add retry limits "
                "and stop repeated calls when the task cannot progress."
            ),
            "estimated_saving": round(saving, 6),
            "monthly_saving": round(saving * monthly_factor, 2),
            "performance_impact": "LOW",
            "impact_note": (
                "Reducing repeated calls may lower token usage. "
                "Validate that successful task completion is unaffected."
            ),
            "confidence": round(confidence, 2),
            "rationale": (
                "The same application and prompt hash generated at least "
                "five calls within five minutes. Savings assume all "
                "repeated calls were billed."
            ),
            "evidence": {
                "application": application,
                "prompt_hash": prompt_hash,
                "calls_in_window": len(calls),
                "window_minutes": A1_WINDOW_MINUTES,
                "observed_days": observed_days,
                "monthly_factor": round(monthly_factor, 4),
                "estimated_group_cost": round(sum(costs), 6),
                "estimated_saving": round(saving, 6),
                "kept_request_id": (
                    str(calls[0][2].get("request_id"))
                    if calls[0][2].get("request_id")
                    else None
                ),
                "affected_request_ids": affected_ids,
                "assumption": "Repeated calls are billed.",
            },
        })

    return candidates, records