from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
import math
from processing.model_pricing import MODEL_PRICING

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

def apply_ai_rule_a3(
    usage_records: Iterable[Mapping],
) -> tuple[list[dict], list[dict]]:
    records = [dict(record) for record in usage_records]

    pricing = {
        item["model"]: item
        for item in MODEL_PRICING
    }

    expensive = pricing.get("Expensive-Model")
    cheaper = pricing.get("Small-Model")

    if not expensive or not cheaper:
        raise ValueError(
            "A3 requires Expensive-Model and Small-Model pricing."
        )

    observed_days = _get_observed_days(records)

    if observed_days == 0:
        return [], records

    monthly_factor = 30.4 / observed_days
    confidence = 0.70 * min(1.0, observed_days / 14)

    applications = defaultdict(list)

    for index, record in enumerate(records):
        record.setdefault(
            "remaining_cost",
            _as_number(record.get("estimated_cost"))
        )

        if record.get("model") == "Expensive-Model":
            application = record.get("application")

            if application:
                applications[str(application)].append((index, record))

    candidates = []

    for application, calls in applications.items():
        total_requests = len(calls)

        simple_calls = [
            item for item in calls
            if str(item[1].get("request_type", "")).strip().lower()
            == "simple"
        ]

        simple_ratio = len(simple_calls) / total_requests

        input_values = [
            _as_number(record.get("input_tokens"))
            for _, record in calls
        ]

        if any(value is None or value < 0 for value in input_values):
            continue

        average_input_tokens = sum(input_values) / total_requests

        if simple_ratio < 0.80 or average_input_tokens >= 1000:
            continue

        total_saving = 0.0
        affected_requests = []

        for index, record in simple_calls:
            input_tokens = _as_number(record.get("input_tokens"))
            output_tokens = _as_number(record.get("output_tokens"))
            remaining_cost = _as_number(record.get("remaining_cost"))

            if (
                output_tokens is None
                or output_tokens < 0
                or remaining_cost is None
                or remaining_cost <= 0
            ):
                continue

            current_cost = (
                input_tokens * expensive["input_price_per_million"]
                + output_tokens * expensive["output_price_per_million"]
            ) / 1_000_000

            cheaper_cost = (
                input_tokens * cheaper["input_price_per_million"]
                + output_tokens * cheaper["output_price_per_million"]
            ) / 1_000_000

            estimated_saving = max(
                0.0,
                current_cost - cheaper_cost
            )

            saving = min(estimated_saving, remaining_cost)

            if saving <= 0:
                continue

            records[index]["remaining_cost"] = round(
                remaining_cost - saving, 10
            )

            total_saving += saving

            request_id = record.get("request_id")
            affected_requests.append(
                str(request_id) if request_id else f"row_{index}"
            )

        if total_saving <= 0:
            continue

        candidates.append({
            "rule_id": "A3_MODEL_ROUTING",
            "rule_version": RULE_VERSION,
            "category": "AI",
            "target": application,
            "title": "Route simple requests to a cheaper model",
            "current_state": (
                f"{simple_ratio:.0%} of requests are simple, "
                f"with average input of {average_input_tokens:.0f} tokens. "
                "They currently use Expensive-Model."
            ),
            "proposed_action": (
                "Evaluate routing simple requests to Small-Model. "
                "Run quality tests before changing production traffic."
            ),
            "estimated_saving": round(total_saving, 6),
            "monthly_saving": round(total_saving * monthly_factor, 2),
            "performance_impact": "MEDIUM",
            "impact_note": (
                "A cheaper model may produce different answers. "
                "Validate accuracy, latency and task success first."
            ),
            "confidence": round(confidence, 2),
            "rationale": (
                "The application meets the simple-request and average "
                "input-token thresholds. Savings use the configured "
                "model price difference for simple requests."
            ),
            "evidence": {
                "application": application,
                "current_model": "Expensive-Model",
                "proposed_model": "Small-Model",
                "total_requests": total_requests,
                "simple_requests": len(simple_calls),
                "simple_request_ratio": round(simple_ratio, 4),
                "average_input_tokens": round(average_input_tokens, 2),
                "observed_days": observed_days,
                "monthly_factor": round(monthly_factor, 4),
                "affected_requests": affected_requests,
                "pricing_basis": "Configured reference prices",
            },
        })

    return candidates, records

def apply_ai_rule_a5(
    usage_records: Iterable[Mapping],
) -> tuple[list[dict], list[dict]]:
    records = [dict(record) for record in usage_records]

    pricing = {
        item["model"]: item
        for item in MODEL_PRICING
    }

    observed_days = _get_observed_days(records)

    if observed_days == 0:
        return [], records

    monthly_factor = 30.4 / observed_days
    confidence = 0.85 * min(1.0, observed_days / 14)

    groups = defaultdict(list)

    for index, record in enumerate(records):
        record.setdefault(
            "remaining_cost",
            _as_number(record.get("estimated_cost"))
        )

        application = record.get("application")
        model = record.get("model")
        prefix_hash = record.get("prefix_hash")
        prefix_tokens = _as_number(record.get("prefix_tokens"))
        timestamp = _parse_timestamp(record.get("timestamp"))

        if (
            not application
            or not model
            or not prefix_hash
            or timestamp is None
            or prefix_tokens is None
            or prefix_tokens < 1024
            or model not in pricing
        ):
            continue

        groups[
            (str(application), str(model), str(prefix_hash))
        ].append((timestamp, index, record))

    candidates = []

    for (application, model, prefix_hash), calls in groups.items():
        calls.sort(key=lambda item: item[0])

        windows = []
        start = 0

        while start < len(calls):
            window_start = calls[start][0]
            end = start + 1

            while (
                end < len(calls)
                and (calls[end][0] - window_start).total_seconds()
                <= 5 * 60
            ):
                end += 1

            if end - start >= 2:
                windows.append(calls[start:end])

            start = end

        total_saving = 0.0
        affected_requests = []
        input_price = pricing[model]["input_price_per_million"]

        for window in windows:
            prefix_tokens = _as_number(
                window[0][2].get("prefix_tokens")
            )

            if prefix_tokens is None:
                continue

            per_hit_saving = (
                prefix_tokens * input_price / 1_000_000
            ) * 0.90

            write_premium = (
                prefix_tokens * input_price / 1_000_000
            ) * 0.25

            hit_savings = []

            for _, index, record in window[1:]:
                remaining_cost = _as_number(
                    record.get("remaining_cost")
                )

                if remaining_cost is None or remaining_cost <= 0:
                    continue

                saving = min(per_hit_saving, remaining_cost)

                if saving > 0:
                    hit_savings.append((index, saving, record))

            gross_saving = sum(
                saving for _, saving, _ in hit_savings
            )

            net_saving = max(0.0, gross_saving - write_premium)

            if net_saving <= 0 or gross_saving <= 0:
                continue

            for index, gross, record in hit_savings:
                allocated_saving = net_saving * gross / gross_saving

                remaining_cost = _as_number(
                    record.get("remaining_cost")
                )

                record["remaining_cost"] = round(
                    max(0.0, remaining_cost - allocated_saving),
                    10,
                )

                total_saving += allocated_saving

                request_id = record.get("request_id")
                affected_requests.append(
                    str(request_id) if request_id else f"row_{index}"
                )

        if total_saving <= 0:
            continue

        candidates.append({
            "rule_id": "A5_PROMPT_CACHING",
            "rule_version": RULE_VERSION,
            "category": "AI",
            "target": application,
            "title": "Cache repeated prompt prefixes",
            "current_state": (
                "The application reuses identical prompt prefixes "
                "within a five-minute window."
            ),
            "proposed_action": (
                "Evaluate prompt caching for repeated prefixes "
                "of at least 1,024 tokens."
            ),
            "estimated_saving": round(total_saving, 6),
            "monthly_saving": round(total_saving * monthly_factor, 2),
            "performance_impact": "LOW",
            "impact_note": (
                "Caching may reduce input processing cost. "
                "Validate cache behavior and response consistency."
            ),
            "confidence": round(confidence, 2),
            "rationale": (
                "Savings are estimated from repeated prefix tokens, "
                "configured input prices, cache-hit savings and "
                "the assumed cache-write premium."
            ),
            "evidence": {
                "application": application,
                "model": model,
                "prefix_hash": prefix_hash,
                "prefix_tokens": prefix_tokens,
                "affected_requests": affected_requests,
                "observed_days": observed_days,
                "monthly_factor": round(monthly_factor, 4),
                "pricing_basis": "Configured reference prices",
            },
        })

    return candidates, records


def apply_ai_rule_a6(
    usage_records: Iterable[Mapping],
) -> tuple[list[dict], list[dict]]:
    records = [dict(record) for record in usage_records]

    observed_days = _get_observed_days(records)

    if observed_days == 0:
        return [], records

    monthly_factor = 30.4 / observed_days
    confidence = 0.80 * min(1.0, observed_days / 14)

    applications = defaultdict(list)

    for index, record in enumerate(records):
        record.setdefault(
            "remaining_cost",
            _as_number(record.get("estimated_cost"))
        )

        realtime_value = record.get("is_realtime")

        is_non_realtime = (
            realtime_value is False
            or realtime_value == 0
            or str(realtime_value).strip().lower()
            in {"false", "no", "0"}
        )

        if is_non_realtime and record.get("application"):
            applications[str(record["application"])].append(
                (index, record)
            )

    candidates = []

    for application, calls in applications.items():
        total_saving = 0.0
        affected_requests = []

        for index, record in calls:
            remaining_cost = _as_number(
                record.get("remaining_cost")
            )

            if remaining_cost is None or remaining_cost <= 0:
                continue

            saving = remaining_cost * 0.50

            record["remaining_cost"] = round(
                remaining_cost - saving,
                10,
            )

            total_saving += saving

            request_id = record.get("request_id")
            affected_requests.append(
                str(request_id) if request_id else f"row_{index}"
            )

        if total_saving <= 0:
            continue

        candidates.append({
            "rule_id": "A6_BATCHING",
            "rule_version": RULE_VERSION,
            "category": "AI",
            "target": application,
            "title": "Batch non-real-time AI requests",
            "current_state": (
                f"{len(calls)} non-real-time requests were identified."
            ),
            "proposed_action": (
                "Evaluate batching these requests to reduce processing "
                "overhead and cost."
            ),
            "estimated_saving": round(total_saving, 6),
            "monthly_saving": round(total_saving * monthly_factor, 2),
            "performance_impact": "LOW",
            "impact_note": (
                "Batching can increase response time. Keep it limited "
                "to workloads that do not require immediate responses."
            ),
            "confidence": round(confidence, 2),
            "rationale": (
                "The estimate assumes batching can reduce the remaining "
                "cost of eligible non-real-time requests by 50%."
            ),
            "evidence": {
                "application": application,
                "eligible_requests": len(affected_requests),
                "affected_requests": affected_requests,
                "assumed_saving_rate": 0.50,
                "observed_days": observed_days,
                "monthly_factor": round(monthly_factor, 4),
                "pricing_basis": "Remaining estimated request cost",
            },
        })

    return candidates, records