"""
Pure-Python infrastructure recommendation rules.

This module has no Spark dependency.
It receives ordinary Python dictionaries and returns
recommendation candidates.
"""

from collections.abc import Iterable, Mapping


RULE_VERSION = "v2"

# Initial rule thresholds
CPU_LOW_THRESHOLD = 30.0
MEMORY_LOW_THRESHOLD = 40.0

CPU_REVIEW_THRESHOLD = 50.0
MEMORY_REVIEW_THRESHOLD = 60.0

# Performance safety thresholds
HIGH_LATENCY_THRESHOLD_MS = 400.0
HIGH_ERROR_COUNT_THRESHOLD = 15.0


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
    service = str(
        resource.get("service") or ""
    ).strip().lower()

    return service in {
        "ec2",
        "amazonec2",
        "amazon ec2",
    }


def _has_high_performance_risk(resource):

    latency = _as_number(
        resource.get("avg_latency")
    )

    errors = _as_number(
        resource.get("total_errors")
    )

    return (
        (
            latency is not None
            and latency >= HIGH_LATENCY_THRESHOLD_MS
        )
        or
        (
            errors is not None
            and errors >= HIGH_ERROR_COUNT_THRESHOLD
        )
    )


def _build_candidate(
    resource,
    recommendation_type,
    rule_id,
    reason,
):

    candidate = dict(resource)

    candidate["recommendation_type"] = recommendation_type
    candidate["rule_id"] = rule_id
    candidate["reason"] = reason
    candidate["rule_version"] = RULE_VERSION

    return candidate


def apply_infrastructure_rules(
    resources: Iterable[Mapping],
) -> list[dict]:

    candidates = []

    for index, resource in enumerate(resources):

        missing = REQUIRED_FIELDS - set(resource.keys())

        if missing:
            raise ValueError(
                f"Resource row {index} is missing required fields: "
                f"{', '.join(sorted(missing))}"
            )

        if not _is_ec2(resource):
            continue

        total_cost = _as_number(
            resource.get("total_cost")
        )

        cpu = _as_number(
            resource.get("avg_cpu")
        )

        memory = _as_number(
            resource.get("avg_memory")
        )

        latency = _as_number(
            resource.get("avg_latency")
        )

        errors = _as_number(
            resource.get("total_errors")
        )

        # Cost must be positive.
        if total_cost is None or total_cost <= 0:
            continue

        # CPU and memory evidence is required.
        if cpu is None or memory is None:
            continue

        # Performance telemetry is also required.
        if latency is None or errors is None:
            continue

        # Never recommend capacity reduction when serious
        # performance pressure is already visible.
        if _has_high_performance_risk(resource):
            continue

        # -------------------------------------------------
        # R1: Strong EC2 underutilization
        # -------------------------------------------------

        if (
            cpu < CPU_LOW_THRESHOLD
            and memory < MEMORY_LOW_THRESHOLD
        ):

            reason = (
                f"EC2 resource has low average CPU "
                f"({cpu:.2f}%) and memory "
                f"({memory:.2f}%) utilization, with "
                f"observed cost {total_cost:.2f}. "
                "Review a smaller instance size, then "
                "validate it with workload and peak-period testing."
            )

            candidates.append(
                _build_candidate(
                    resource,
                    recommendation_type="EC2_UNDERUTILIZATION",
                    rule_id="INFRA-R1",
                    reason=reason,
                )
            )

            # R1 takes precedence. Do not create R2
            # for the same resource.
            continue

        # -------------------------------------------------
        # R2: Moderate EC2 capacity headroom
        # -------------------------------------------------

        performance_is_healthy = (
            latency < 200.0
            and errors <= 5.0
        )

        if (
            cpu < CPU_REVIEW_THRESHOLD
            and memory < MEMORY_REVIEW_THRESHOLD
            and performance_is_healthy
        ):

            reason = (
                f"EC2 resource shows moderate capacity headroom: "
                f"average CPU is {cpu:.2f}% and memory is "
                f"{memory:.2f}%. Average latency is "
                f"{latency:.2f} ms and observed errors are "
                f"{errors:.0f}. Review instance sizing against "
                "peak-period metrics before making any change."
            )

            candidates.append(
                _build_candidate(
                    resource,
                    recommendation_type="EC2_RIGHTSIZING_REVIEW",
                    rule_id="INFRA-R2",
                    reason=reason,
                )
            )

    return candidates