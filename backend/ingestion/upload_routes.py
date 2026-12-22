
from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.ingestion.upload_service import upload_dataset


router = APIRouter(
    prefix="/api/ingestion",
    tags=["Data Ingestion"],
)


@router.post("/upload/{dataset_type}")
async def upload_file(
    dataset_type: str,
    file: UploadFile = File(...),
):
    try:
        result = await upload_dataset(dataset_type, file)
        return result

    except HTTPException:
        raise

    finally:
        await file.close()
