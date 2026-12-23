import csv
import io
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from processing.input_normalization import RAW_DATA_DIR, validate_headers

MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB

DATASET_CONFIG = {
    "cur": {"folder": "cur"},
    "telemetry": {"folder": "telemetry"},
    "ai_usage": {"folder": "ai_usage"},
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
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 25 MB limit.",
        )

    try:
        decoded = content.decode("utf-8-sig")
        reader = csv.reader(io.StringIO(decoded))
        headers = next(reader, None)
        if not headers:
            raise ValueError("CSV has no header row.")
        headers = [header.strip() for header in headers]
        if any(not header for header in headers):
            raise ValueError("CSV contains an empty column name.")

        missing = validate_headers(dataset_type, headers)
        if missing:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "CSV is missing required columns.",
                    "missing_columns": missing,
                },
            )
    except HTTPException:
        raise
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid CSV file: {exc}",
        )

    destination_dir = RAW_DATA_DIR / config["folder"]
    destination_dir.mkdir(parents=True, exist_ok=True)

    file_id = uuid.uuid4().hex
    saved_filename = f"{file_id}.csv"
    destination = destination_dir / saved_filename

    # Preserve the uploaded bytes exactly as received.
    destination.write_bytes(content)

    return {
        "message": "Dataset uploaded successfully.",
        "file_id": file_id,
        "dataset_type": dataset_type,
        "original_filename": file.filename,
        "saved_filename": saved_filename,
        "size_bytes": len(content),
    }
