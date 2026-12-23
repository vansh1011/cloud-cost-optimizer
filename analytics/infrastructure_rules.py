
from collections import defaultdict
from collections.abc import Iterable, Mapping


RULE_VERSION = "v3"

CPU_LOW_THRESHOLD = 30.0
MEMORY_LOW_THRESHOLD = 40.0

CPU_REVIEW_THRESHOLD = 50.0
MEMORY_REVIEW_THRESHOLD = 60.0

HIGH_LATENCY_THRESHOLD_MS = 400.0
HIGH_ERROR_COUNT_THRESHOLD = 15.0

R3_MAX_OFF_HOURS_CPU = 5.0
R3_MAX_MEMORY = 70.0
R3_MAX_LATENCY_MS = 400.0
R3_MAX_ERRORS = 5.0
R3_MIN_OBSERVED_DAYS = 3
R3_MIN_COVERAGE = 0.80

MONTHLY_HOURS = 730.0
WEEKLY_RUNNING_HOURS = 50.0
WEEKLY_TOTAL_HOURS = 168.0

REQUIRED_FIELDS = {
    "resource_id",
    "service",
    "total_cost",
    "avg_cpu",
    "avg_memory",
    "avg_latency",
    "total_errors",
}


def _as_number(value):
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_ec2(resource):
    service = str(resource.get("service") or "").strip().lower()

    return service in {
        "ec2",
        "amazonec2",
        "amazon ec2",
    }


def _has_high_performance_risk(resource):
    latency = _as_number(resource.get("avg_latency"))
    errors = _as_number(resource.get("total_errors"))

    return (
        (latency is not None and latency >= HIGH_LATENCY_THRESHOLD_MS)
        or
        (errors is not None and errors >= HIGH_ERROR_COUNT_THRESHOLD)
    )


def _build_candidate(resource, recommendation_type, rule_id, reason):
    candidate = dict(resource)
    candidate["recommendation_type"] = recommendation_type
    candidate["rule_id"] = rule_id
    candidate["reason"] = reason
    candidate["rule_version"] = RULE_VERSION
    return candidate


def _is_non_production(resource):
    environment = str(resource.get("environment") or "").strip().lower()

    if not environment:
        return False

    production_values = {
        "prod",
        "production",
        "live",
    }

    return environment not in production_values


def _is_off_hours(day_of_week, hour):
    # Spark: Sunday=1, Monday=2, ..., Saturday=7.
    if day_of_week in (1, 7):
        return True

    return hour < 9 or hour >= 19


def _expected_off_hours_slots():
    slots = []

    for day in range(1, 8):
        for hour in range(24):
            if _is_off_hours(day, hour):
                slots.append((day, hour))

    return slots


def _evaluate_scheduling(resource, patterns):
    if not _is_non_production(resource):
        return None

    hourly_price = _as_number(resource.get("hourly_price_usd"))

    if hourly_price is None or hourly_price <= 0:
        return None

    expected_slots = set(_expected_off_hours_slots())
    usable_slots = []

    for pattern in patterns:
        day = _as_number(pattern.get("day_of_week"))
        hour = _as_number(pattern.get("hour_of_day"))

        if day is None or hour is None:
            continue

        slot = (int(day), int(hour))

        if slot not in expected_slots:
            continue

        observed_days = _as_number(pattern.get("observed_days"))
        cpu = _as_number(pattern.get("avg_cpu"))
        memory = _as_number(pattern.get("avg_memory"))
        latency = _as_number(pattern.get("avg_latency"))
        errors = _as_number(pattern.get("total_errors"))

        if (
            observed_days is None
            or observed_days < R3_MIN_OBSERVED_DAYS
            or cpu is None
            or memory is None
            or latency is None
            or errors is None
        ):
            continue

        usable_slots.append({
            "cpu": cpu,
            "memory": memory,
            "latency": latency,
            "errors": errors,
        })

    coverage = len(usable_slots) / len(expected_slots)

    if coverage < R3_MIN_COVERAGE:
        return None

    avg_off_hours_cpu = (
        sum(slot["cpu"] for slot in usable_slots)
        / len(usable_slots)
    )

    if avg_off_hours_cpu >= R3_MAX_OFF_HOURS_CPU:
        return None

    if any(
        slot["memory"] > R3_MAX_MEMORY
        or slot["latency"] >= R3_MAX_LATENCY_MS
        or slot["errors"] > R3_MAX_ERRORS
        for slot in usable_slots
    ):
        return None

    monthly_saving = (
        hourly_price
        * MONTHLY_HOURS
        * (1 - WEEKLY_RUNNING_HOURS / WEEKLY_TOTAL_HOURS)
    )

    return {
        "avg_off_hours_cpu": avg_off_hours_cpu,
        "coverage": coverage,
        "monthly_saving": monthly_saving,
    }


def apply_infrastructure_rules(
    resources: Iterable[Mapping],
    usage_patterns: Iterable[Mapping] = (),
) -> list[dict]:

    candidates = []

    patterns_by_resource = defaultdict(list)

    for pattern in usage_patterns:
        patterns_by_resource[pattern.get("resource_id")].append(pattern)

    for index, resource in enumerate(resources):
        missing = REQUIRED_FIELDS - set(resource.keys())

        if missing:
            raise ValueError(
                f"Resource row {index} is missing required fields: "
                f"{', '.join(sorted(missing))}"
            )

        if not _is_ec2(resource):
            continue

        total_cost = _as_number(resource.get("total_cost"))
        cpu = _as_number(resource.get("avg_cpu"))
        memory = _as_number(resource.get("avg_memory"))
        latency = _as_number(resource.get("avg_latency"))
        errors = _as_number(resource.get("total_errors"))

        if total_cost is None or total_cost <= 0:
            continue

        if cpu is None or memory is None:
            continue

        if latency is None or errors is None:
            continue

        if _has_high_performance_risk(resource):
            continue

        if cpu < CPU_LOW_THRESHOLD and memory < MEMORY_LOW_THRESHOLD:
            reason = (
                f"EC2 resource has low average CPU ({cpu:.2f}%) "
                f"and memory ({memory:.2f}%) utilization, with "
                f"observed cost {total_cost:.2f}. Review a smaller "
                "instance size and validate peak-period performance."
            )

            candidates.append(
                _build_candidate(
                    resource,
                    "EC2_UNDERUTILIZATION",
                    "INFRA-R1",
                    reason,
                )
            )
            continue

        performance_is_healthy = latency < 200.0 and errors <= 5.0

        if (
            cpu < CPU_REVIEW_THRESHOLD
            and memory < MEMORY_REVIEW_THRESHOLD
            and performance_is_healthy
        ):
            reason = (
                f"EC2 resource shows moderate capacity headroom: "
                f"average CPU is {cpu:.2f}% and memory is "
                f"{memory:.2f}%. Review instance sizing against "
                "peak-period metrics before making any change."
            )

            candidates.append(
                _build_candidate(
                    resource,
                    "EC2_RIGHTSIZING_REVIEW",
                    "INFRA-R2",
                    reason,
                )
            )
            continue

        scheduling = _evaluate_scheduling(
            resource,
            patterns_by_resource.get(resource.get("resource_id"), [])
        )

        if scheduling:
            reason = (
                "Non-production EC2 resource has an average off-hours "
                f"CPU utilization of {scheduling['avg_off_hours_cpu']:.2f}%, "
                f"with {scheduling['coverage']:.0%} off-hours coverage. "
                "Review scheduling it to run weekdays from 09:00 to "
                "19:00 UTC. No automatic shutdown will be performed."
            )

            candidates.append(
                _build_candidate(
                    resource,
                    "EC2_SCHEDULING",
                    "INFRA-R3",
                    reason,
                )
            )

    return candidates
