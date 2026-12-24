from collections import defaultdict
from collections.abc import Iterable, Mapping


RULE_VERSION = "v4"

MONTHLY_HOURS = 730.0
WEEKLY_RUNNING_HOURS = 50.0
WEEKLY_TOTAL_HOURS = 168.0

HIGH_LATENCY_THRESHOLD_MS = 400.0
HIGH_ERROR_COUNT_THRESHOLD = 15.0

R3_MAX_OFF_HOURS_CPU = 5.0
R3_MAX_MEMORY = 70.0
R3_MAX_LATENCY_MS = 400.0
R3_MAX_ERRORS = 5.0
R3_MIN_OBSERVED_DAYS = 3
R3_MIN_COVERAGE = 0.80

INSTANCE_PRICES = {
    "m5.large": 0.096,
    "m5.xlarge": 0.192,
    "m5.2xlarge": 0.384,
    "r5.large": 0.126,
    "t3.large": 0.0832,
}

SMALLER_INSTANCE_TYPES = {
    "m5.2xlarge": "m5.xlarge",
    "m5.xlarge": "m5.large",
}

REQUIRED_FIELDS = {
    "resource_id",
    "service",
    "total_cost",
    "avg_cpu",
    "avg_memory",
    "avg_latency",
    "total_errors",
    "p95_cpu",
    "p95_memory",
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


def _is_non_production(resource):
    environment = str(
        resource.get("environment") or ""
    ).strip().lower()

    if not environment:
        return False

    return environment not in {
        "prod",
        "production",
        "live",
    }


def _has_high_performance_risk(resource):
    latency = _as_number(resource.get("avg_latency"))
    errors = _as_number(resource.get("total_errors"))

    return (
        (latency is not None and latency >= HIGH_LATENCY_THRESHOLD_MS)
        or (errors is not None and errors >= HIGH_ERROR_COUNT_THRESHOLD)
    )


def _confidence(resource, base_confidence):
    observed_days = _as_number(resource.get("observed_days"))

    if observed_days is None or observed_days <= 0:
        return 0.0

    confidence = base_confidence * min(1.0, observed_days / 14.0)

    coverage = _as_number(resource.get("telemetry_coverage"))

    if coverage is not None and coverage < 0.80:
        confidence -= 0.10

    return round(max(0.0, min(1.0, confidence)), 4)


def _build_candidate(
    resource,
    rule_id,
    recommendation_type,
    title,
    proposed_action,
    monthly_saving,
    performance_impact,
    impact_note,
    base_confidence,
    reason,
    evidence,
):
    candidate = dict(resource)

    candidate.update({
        "recommendation_type": recommendation_type,
        "rule_id": rule_id,
        "rule_version": RULE_VERSION,
        "title": title,
        "proposed_action": proposed_action,
        "monthly_saving": round(monthly_saving, 2),
        "performance_impact": performance_impact,
        "impact_note": impact_note,
        "confidence": _confidence(resource, base_confidence),
        "reason": reason,
        "evidence": evidence,
    })

    return candidate


def _is_off_hours(day_of_week, hour):
    # Spark day numbering: Sunday=1, Monday=2, ..., Saturday=7.
    if day_of_week in (1, 7):
        return True

    return hour < 9 or hour >= 19


def _expected_off_hours_slots():
    return {
        (day, hour)
        for day in range(1, 8)
        for hour in range(24)
        if _is_off_hours(day, hour)
    }


def _evaluate_scheduling(resource, patterns):
    if not _is_non_production(resource):
        return None

    hourly_price = _as_number(resource.get("hourly_price_usd"))

    if hourly_price is None or hourly_price <= 0:
        return None

    expected_slots = _expected_off_hours_slots()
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
            "day": int(day),
            "hour": int(hour),
            "observed_days": observed_days,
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

    observed_days = min(
        slot["observed_days"]
        for slot in usable_slots
    )

    return {
        "avg_off_hours_cpu": round(avg_off_hours_cpu, 2),
        "coverage": round(coverage, 4),
        "monthly_saving": monthly_saving,
        "observed_days": observed_days,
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
        p95_cpu = _as_number(resource.get("p95_cpu"))
        p95_memory = _as_number(resource.get("p95_memory"))
        latency = _as_number(resource.get("avg_latency"))
        errors = _as_number(resource.get("total_errors"))

        if (
            total_cost is None
            or total_cost <= 0
            or p95_cpu is None
            or p95_memory is None
            or latency is None
            or errors is None
        ):
            continue

        if _has_high_performance_risk(resource):
            continue

        instance_type = str(
            resource.get("instance_type") or ""
        ).strip()

        hourly_price = _as_number(
            resource.get("hourly_price_usd")
        )

        # R1: move one supported instance size down.
        smaller_type = SMALLER_INSTANCE_TYPES.get(instance_type)

        if (
            smaller_type
            and p95_cpu < 30.0
            and p95_memory < 40.0
            and p95_cpu * 2 < 70.0
            and p95_memory * 2 < 70.0
            and hourly_price is not None
            and smaller_type in INSTANCE_PRICES
        ):
            smaller_price = INSTANCE_PRICES[smaller_type]
            monthly_saving = (
                hourly_price - smaller_price
            ) * MONTHLY_HOURS

            if monthly_saving > 0:
                candidates.append(
                    _build_candidate(
                        resource=resource,
                        rule_id="INFRA-R1",
                        recommendation_type="EC2_UNDERUTILIZATION",
                        title=f"Right-size EC2 resource {resource['resource_id']}",
                        proposed_action=f"Review changing {instance_type} to {smaller_type}.",
                        monthly_saving=monthly_saving,
                        performance_impact="LOW",
                        impact_note="Validate peak-period performance after resizing.",
                        base_confidence=0.85,
                        reason=(
                            f"Hourly p95 CPU is {p95_cpu:.2f}% and "
                            f"p95 memory is {p95_memory:.2f}%. "
                            "Both remain below the rule thresholds."
                        ),
                        evidence={
                            "instance_type": instance_type,
                            "proposed_instance_type": smaller_type,
                            "p95_cpu": p95_cpu,
                            "p95_memory": p95_memory,
                            "current_hourly_price": hourly_price,
                            "proposed_hourly_price": smaller_price,
                            "price_basis": resource.get("price_basis"),
                        },
                    )
                )
                continue

        # R2: review the memory-optimized alternative for m5.xlarge.
        if (
            instance_type == "m5.xlarge"
            and p95_cpu < 30.0
            and p95_memory > 70.0
        ):
            proposed_type = "r5.large"
            proposed_price = INSTANCE_PRICES[proposed_type]
            current_price = hourly_price or INSTANCE_PRICES["m5.xlarge"]
            monthly_saving = (
                current_price - proposed_price
            ) * MONTHLY_HOURS

            if monthly_saving > 0:
                candidates.append(
                    _build_candidate(
                        resource=resource,
                        rule_id="INFRA-R2",
                        recommendation_type="EC2_MEMORY_OPTIMIZATION",
                        title=f"Review memory-optimized EC2 sizing for {resource['resource_id']}",
                        proposed_action="Evaluate changing m5.xlarge to r5.large.",
                        monthly_saving=monthly_saving,
                        performance_impact="MEDIUM",
                        impact_note="Validate memory headroom and workload compatibility before changing instance family.",
                        base_confidence=0.75,
                        reason=(
                            f"Hourly p95 CPU is {p95_cpu:.2f}% while "
                            f"p95 memory is {p95_memory:.2f}%. "
                            "A memory-optimized instance may better fit this workload."
                        ),
                        evidence={
                            "instance_type": instance_type,
                            "proposed_instance_type": proposed_type,
                            "p95_cpu": p95_cpu,
                            "p95_memory": p95_memory,
                            "current_hourly_price": current_price,
                            "proposed_hourly_price": proposed_price,
                            "price_basis": resource.get("price_basis"),
                        },
                    )
                )
                continue

        # R3: schedule non-production resources for working hours.
        scheduling = _evaluate_scheduling(
            resource,
            patterns_by_resource.get(resource.get("resource_id"), []),
        )

        if scheduling:
            candidates.append(
                _build_candidate(
                    resource=resource,
                    rule_id="INFRA-R3",
                    recommendation_type="EC2_SCHEDULING",
                    title=f"Schedule non-production EC2 resource {resource['resource_id']}",
                    proposed_action="Review scheduling it to run weekdays from 09:00 to 19:00 UTC.",
                    monthly_saving=scheduling["monthly_saving"],
                    performance_impact="LOW",
                    impact_note="Confirm no workloads require the resource outside the proposed schedule. No automatic shutdown will be performed.",
                    base_confidence=0.85,
                    reason=(
                        f"Average off-hours CPU is "
                        f"{scheduling['avg_off_hours_cpu']:.2f}% "
                        f"with {scheduling['coverage']:.0%} coverage."
                    ),
                    evidence={
                        "avg_off_hours_cpu": scheduling["avg_off_hours_cpu"],
                        "off_hours_coverage": scheduling["coverage"],
                        "observed_days": scheduling["observed_days"],
                        "hourly_price_usd": hourly_price,
                        "price_basis": resource.get("price_basis"),
                        "assumed_weekly_running_hours": WEEKLY_RUNNING_HOURS,
                    },
                )
            )

    return candidates