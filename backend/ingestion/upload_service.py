
import csv
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB

DATASET_CONFIG = {
    "cur": {
        "folder": "cur",
        "required_columns": {
            "usage_date",
            "resource_id",
            "service",
            "usage_type",
            "usage_quantity",
            "cost",
        },
    },
    "telemetry": {
        "folder": "telemetry",
        "required_columns": {
            "timestamp",
            "resource_id",
            "cpu_utilization",
            "memory_utilization",
            "avg_latency_ms",
            "error_count",
        },
    },
    "ai_usage": {
        "folder": "ai_usage",
        "required_columns": {
            "timestamp",
            "application",
            "model",
            "input_tokens",
            "output_tokens",
            "latency_ms",
            "retry_count",
            "request_type",
        },
    },
}


async def upload_dataset(dataset_type: str, file: UploadFile):
    config = DATASET_CONFIG.get(dataset_type)

    if config is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset type. Use cur, telemetry, or ai_usage.",
        )

    if not file.filename or Path(file.filename).suffix.lower() != ".csv":
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 25 MB limit.",
        )

    try:
        text_content = content.decode("utf-8-sig")
        reader = csv.reader(text_content.splitlines())
        headers = next(reader, None)

        if not headers:
            raise ValueError("CSV has no header row.")

        headers = {header.strip() for header in headers}

    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid CSV file: {exc}",
        )

    missing_columns = config["required_columns"] - headers

    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "CSV is missing required columns.",
                "missing_columns": sorted(missing_columns),
            },
        )

    dataset_dir = RAW_DATA_DIR / config["folder"]
    dataset_dir.mkdir(parents=True, exist_ok=True)

    file_id = uuid.uuid4().hex
    saved_filename = f"{file_id}.csv"
    file_path = dataset_dir / saved_filename

    file_path.write_bytes(content)

    return {
        "message": "Dataset uploaded successfully.",
        "file_id": file_id,
        "dataset_type": dataset_type,
        "original_filename": file.filename,
        "saved_filename": saved_filename,
        "size_bytes": len(content),
    }
