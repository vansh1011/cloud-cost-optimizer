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
        "model": [
            "model",
            "model_name",
            "model_id",
        ],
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
        "request_id": [
            "request_id",
            "id",
            "trace_id",
        ],
        "prompt_hash": [
            "prompt_hash",
            "input_hash",
        ],
        "prefix_hash": [
            "prefix_hash",
            "cache_key",
        ],
        "prefix_tokens": [
            "prefix_tokens",
            "cached_tokens",
        ],
        "status": [
            "status",
            "request_status",
        ],
        "outcome": [
            "outcome",
            "successful_outcome",
        ],
    },
}


def normalize_header_name(name: str) -> str:
    """
    Convert different header styles into a comparable format.

    Examples:
        line_item_unblended_cost -> lineitemunblendedcost
        Line Item Unblended Cost -> lineitemunblendedcost
        @timestamp -> timestamp
    """
    name = str(name).strip().lower()
    return re.sub(r"[^a-z0-9]", "", name)


def get_header_mapping(dataset_type: str, headers: list[str]) -> dict:
    """
    Return a mapping of source column names to internal column names.

    Unknown columns are ignored by the mapping and remain untouched
    in the DataFrame.
    """
    if dataset_type not in HEADER_ALIASES:
        raise ValueError(f"Unsupported dataset type: {dataset_type}")

    alias_lookup = {}

    for internal_name, aliases in HEADER_ALIASES[dataset_type].items():
        for alias in aliases:
            alias_lookup[normalize_header_name(alias)] = internal_name

    mapping = {}
    mapped_targets = {}

    for source_name in headers:
        normalized_source = normalize_header_name(source_name)
        internal_name = alias_lookup.get(normalized_source)

        if internal_name is None:
            continue

        if internal_name in mapped_targets:
            previous_source = mapped_targets[internal_name]

            raise ValueError(
                f"Ambiguous columns for '{internal_name}': "
                f"'{previous_source}' and '{source_name}'. "
                "Keep only one of these columns in the uploaded file."
            )

        mapping[source_name] = internal_name
        mapped_targets[internal_name] = source_name

    return mapping


def validate_headers(dataset_type: str, headers: list[str]) -> list[str]:
    """
    Validate that the uploaded file contains all required fields,
    after accounting for supported aliases.
    """
    mapping = get_header_mapping(dataset_type, headers)

    available_columns = set(mapping.values())
    missing_columns = REQUIRED_COLUMNS[dataset_type] - available_columns

    return sorted(missing_columns)


def normalize_spark_columns(dataframe, dataset_type: str):
    """
    Rename recognised source columns to the internal column names.

    This works directly with Spark DataFrames. It does not convert
    the data to Pandas.
    """
    source_columns = dataframe.columns
    mapping = get_header_mapping(dataset_type, source_columns)

    for source_name, internal_name in mapping.items():
        if source_name != internal_name:
            dataframe = dataframe.withColumnRenamed(
                source_name,
                internal_name,
            )

    return dataframe


def resolve_dataset_path(dataset_type: str) -> Path:
    """
    Select the latest uploaded CSV.

    If no uploaded file exists, use the original sample CSV.

    The original sample and uploaded files are never overwritten.
    """
    if dataset_type not in SAMPLE_FILES:
        raise ValueError(f"Unsupported dataset type: {dataset_type}")

    dataset_dir = RAW_DATA_DIR / dataset_type

    if not dataset_dir.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {dataset_dir}"
        )

    uploaded_files = [
        path
        for path in dataset_dir.glob("*.csv")
        if path.name != SAMPLE_FILES[dataset_type]
    ]

    if uploaded_files:
        return max(
            uploaded_files,
            key=lambda path: path.stat().st_mtime,
        )

    sample_path = dataset_dir / SAMPLE_FILES[dataset_type]

    if sample_path.exists():
        return sample_path

    raise FileNotFoundError(
        f"No uploaded or sample CSV found for '{dataset_type}'."
    )