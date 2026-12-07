from pathlib import Path
from fastapi import HTTPException, status

from core.config import settings


def validate_video_filename(filename: str) -> str:
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required",
        )
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported video format '{ext}'. Allowed: {settings.ALLOWED_VIDEO_EXTENSIONS}",
        )
    return Path(filename).name


def validate_upload_size(size_bytes: int) -> None:
    if size_bytes < 0 or size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_BYTES} bytes",
        )


def safe_storage_path(subdir: str, filename: str) -> Path:
    base = (settings.STORAGE_ROOT / subdir).resolve()
    base.mkdir(parents=True, exist_ok=True)
    target = (base / Path(filename).name).resolve()
    if not str(target).startswith(str(base)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage path",
        )
    return target
