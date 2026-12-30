from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, status

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_SIZE_BYTES = 50 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"jpg", "jpeg", "png", "webp"}
ALLOWED_VIDEO_TYPES = {"mp4", "webm"}


def validate_uploaded_file(filename: str | None, contents: bytes, media_type: str) -> None:
    if not filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File name is required.")

    extension = Path(filename).suffix.lower().lstrip(".")

    if media_type == "image":
        if extension not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image file type for {filename}. Allowed image types: jpg, jpeg, png, webp.",
            )
        if len(contents) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image file too large: {filename}. Maximum allowed size is 5MB.",
            )
        return

    if media_type == "video":
        if extension not in ALLOWED_VIDEO_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid video file type for {filename}. Allowed video types: mp4, webm.",
            )
        if len(contents) > MAX_VIDEO_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Video file too large: {filename}. Maximum allowed size is 50MB.",
            )
        return

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported media type: {media_type}")


def save_uploaded_file(upload_folder: Path, filename: str, contents: bytes, prefix: str) -> str:
    safe_filename = Path(filename).name
    stored_filename = f"{prefix}_{uuid4().hex}_{safe_filename}"
    file_path = upload_folder / stored_filename
    file_path.write_bytes(contents)
    return f"/uploads/{stored_filename}"
