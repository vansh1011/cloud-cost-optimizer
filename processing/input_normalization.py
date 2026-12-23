import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

SAMPLE_FILES = {
    "cur": "cur_data.csv",
    "telemetry": "telemetry.csv",
    "ai_usage": "ai_usage.csv",
}

REQUIRED_COLUMNS = {
    "cur": {
        "usage_date",
        "resource_id",
        "service",
        "usage_type",
        "usage_quantity",
        "cost",
    },
    "telemetry": {
        "timestamp",
        "resource_id",
        "cpu_utilization",
        "memory_utilization",
        "avg_latency_ms",
        "error_count",
    },
    "ai_usage": {
        "timestamp",
        "application",
        "model",
        "input_tokens",
        "output_tokens",
        "latency_ms",
        "retry_count",
        "request_type",
    },
}

HEADER_ALIASES = {
    "cur": {
        "usage_date": [
            "usage_date",
            "line_item_usage_start_date",
            "usage_start_date",
            "timestamp",
        ],
        "resource_id": [
            "resource_id",
            "line_item_resource_id",
            "resource",
            "instance_id",
        ],
        "service": [
            "service",
            "line_item_product_code",
            "product_code",
            "service_name",
        ],
        "usage_type": [
            "usage_type",
            "line_item_usage_type",
        ],
        "usage_quantity": [
            "usage_quantity",
            "line_item_usage_amount",
            "usage_amount",
        ],
        "cost": [
            "cost",
            "line_item_unblended_cost",
            "line_item_net_unblended_cost",
            "unblended_cost",
            "net_unblended_cost",
        ],
        "instance_type": [
            "instance_type",
            "product_instance_type",
        ],
    },
    "telemetry": {
        "timestamp": [
            "timestamp",
            "time",
            "@timestamp",
            "event_timestamp",
            "start_time",
        ],
        "resource_id": [
            "resource_id",
            "host",
            "hostname",
            "host_name",
            "instance_id",
            "cloud_resource_id",
        ],
        "cpu_utilization": [
            "cpu_utilization",
            "cpu_usage",
            "cpu_usage_percent",
            "cpu_percent",
            "system_cpu_utilization",
        ],
        "memory_utilization": [
            "memory_utilization",
            "memory_usage",
            "memory_usage_percent",
            "memory_percent",
            "system_memory_utilization",
        ],
        "avg_latency_ms": [
            "avg_latency_ms",
            "average_latency_ms",
            "latency_ms",
            "avg_latency",
            "average_latency",
            "http_server_duration",
        ],
        "error_count": [
            "error_count",
            "errors",
            "error_total",
            "request_error_count",
            "http_error_count",
        ],
    },
    "ai_usage": {
        "timestamp": [
            "timestamp",
            "created_at",
            "request_timestamp",
            "event_timestamp",
        ],
        "application": [
            "application",
            "app",
            "application_name",
            "service_name",
        ],
        "model": ["model", "model_name", "model_id"],
        "input_tokens": [
            "input_tokens",
            "prompt_tokens",
            "input_token_count",
        ],
        "output_tokens": [
            "output_tokens",
            "completion_tokens",
            "generated_tokens",
            "output_token_count",
        ],
        "latency_ms": [
            "latency_ms",
            "duration_ms",
            "response_time_ms",
            "request_latency_ms",
        ],
        "retry_count": [
            "retry_count",
            "retries",
            "num_retries",
        ],
        "request_type": [
            "request_type",
            "task_type",
            "endpoint",
            "operation",
        ],
        "request_id": ["request_id", "id", "trace_id"],
        "prompt_hash": ["prompt_hash", "input_hash"],
        "prefix_hash": ["prefix_hash", "cache_key"],
        "prefix_tokens": ["prefix_tokens", "cached_tokens"],
        "status": ["status", "request_status"],
        "outcome": ["outcome", "successful_outcome"],
    },
}


def normalize_header_name(name: str) -> str:
    """Make headers comparable despite case, spaces, dots, and punctuation."""
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


def get_header_mapping(dataset_type: str, headers: list[str]) -> dict:
    if dataset_type not in HEADER_ALIASES:
        raise ValueError(f"Unsupported dataset type: {dataset_type}")

    aliases = {}
    for standard_name, names in HEADER_ALIASES[dataset_type].items():
        for name in names:
            aliases[normalize_header_name(name)] = standard_name

    mapping = {}
    assigned = {}
    for source_name in headers:
        target_name = aliases.get(normalize_header_name(source_name))
        if target_name is None:
            continue
        if target_name in assigned:
            raise ValueError(
                f"Ambiguous columns for '{target_name}': "
                f"'{assigned[target_name]}' and '{source_name}'. "
                "Keep only one equivalent column."
            )
        mapping[source_name] = target_name
        assigned[target_name] = source_name
    return mapping


def validate_headers(dataset_type: str, headers: list[str]) -> list[str]:
    mapping = get_header_mapping(dataset_type, headers)
    missing = REQUIRED_COLUMNS[dataset_type] - set(mapping.values())
    return sorted(missing)


def normalize_spark_columns(dataframe, dataset_type: str):
    mapping = get_header_mapping(dataset_type, dataframe.columns)
    for source_name, target_name in mapping.items():
        if source_name != target_name:
            dataframe = dataframe.withColumnRenamed(source_name, target_name)

    # CUR product codes are not always the short names used by sample data.
    if dataset_type == "cur":
        from pyspark.sql import functions as F

        service = F.lower(F.trim(F.col("service")))
        dataframe = dataframe.withColumn(
            "service",
            F.when(service.isin("amazonec2", "ec2"), "EC2")
            .when(service.isin("amazonbedrock", "bedrock"), "Bedrock")
            .when(service.isin("amazonrds", "rds"), "RDS")
            .when(service.isin("amazon s3", "amazons3", "s3"), "S3")
            .otherwise(F.col("service")),
        )
    return dataframe


def resolve_dataset_path(dataset_type: str) -> Path:
    if dataset_type not in SAMPLE_FILES:
        raise ValueError(f"Unsupported dataset type: {dataset_type}")

    directory = RAW_DATA_DIR / dataset_type
    if not directory.exists():
        raise FileNotFoundError(f"Dataset directory not found: {directory}")

    sample_path = directory / SAMPLE_FILES[dataset_type]
    uploads = [
        path
        for path in directory.glob("*.csv")
        if path.name != SAMPLE_FILES[dataset_type]
    ]

    if uploads:
        return max(uploads, key=lambda path: path.stat().st_mtime)
    if sample_path.exists():
        return sample_path

    raise FileNotFoundError(
        f"No uploaded CSV or sample CSV found for '{dataset_type}'."
    )
