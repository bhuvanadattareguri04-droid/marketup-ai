"""Validated local image upload storage and retrieval for MarketUp AI."""

from __future__ import annotations

import io
from pathlib import Path
import re
import uuid
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from backend.config import BACKEND_DIR

UPLOADS_DIR = (BACKEND_DIR / "uploads").resolve()
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB

_FORMAT_TO_EXT_MIME: dict[str, Tuple[str, str]] = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}

_ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
_MEDIA_ID_RE = re.compile(r"^[a-f0-9]{32}\.(jpg|png|webp)$")
_USER_ID_RE = re.compile(r"^[a-f0-9]{24}$")


def ensure_uploads_dir() -> Path:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOADS_DIR


def validate_media_id(media_id: str) -> str:
    if not _MEDIA_ID_RE.fullmatch(media_id or ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid media identifier.",
        )
    return media_id


def _sanitize_original_filename(filename: str | None, fallback_ext: str) -> str:
    raw = Path(filename or f"product.{fallback_ext}").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", raw).strip("._")
    return (cleaned or f"product.{fallback_ext}")[:120]


async def validate_and_save_upload(
    file: UploadFile | None, user_id: str
) -> Tuple[dict[str, str], bytes]:
    """Validate an uploaded product image (type, <= 5MB, non-corrupted) and save to disk."""
    if file is None or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No image selected. Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    if not _USER_ID_RE.fullmatch(user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user identifier for media storage.",
        )

    ext = Path(file.filename).suffix.lower()
    if ext and ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed formats: JPG, JPEG, PNG, and WEBP.",
        )

    raw_bytes = await file.read(MAX_IMAGE_BYTES + 1)
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded image file is empty.",
        )
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Image file is too large. Maximum allowed size is 5 MB.",
        )

    # Verify the bytes represent a valid, non-corrupted image in an allowed format
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            detected_format = (img.format or "").upper()
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or invalid image file. Please upload a valid JPG, PNG, or WEBP photo.",
        ) from exc

    if detected_format not in _FORMAT_TO_EXT_MIME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    canon_ext, mime_type = _FORMAT_TO_EXT_MIME[detected_format]
    media_id = f"{uuid.uuid4().hex}.{canon_ext}"
    user_dir = (ensure_uploads_dir() / user_id).resolve()
    if user_dir.parent != UPLOADS_DIR:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")
    user_dir.mkdir(parents=True, exist_ok=True)

    dest_path = (user_dir / media_id).resolve()
    if dest_path.parent != user_dir:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid destination path.")

    dest_path.write_bytes(raw_bytes)

    meta = {
        "media_id": media_id,
        "image_path": f"{user_id}/{media_id}",
        "image_filename": _sanitize_original_filename(file.filename, canon_ext),
        "image_content_type": mime_type,
        "image_url": f"/api/media/{media_id}",
    }
    return meta, raw_bytes


def load_user_media_bytes(media_id: str, user_id: str) -> Tuple[dict[str, str], bytes]:
    """Load an existing uploaded image owned by `user_id` for regeneration."""
    validate_media_id(media_id)
    if not _USER_ID_RE.fullmatch(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user identifier.")

    file_path = resolve_media_for_user(media_id, user_id)
    raw_bytes = file_path.read_bytes()
    ext = file_path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in {"jpg", "jpeg"} else f"image/{ext}"
    meta = {
        "media_id": media_id,
        "image_path": f"{user_id}/{media_id}",
        "image_filename": media_id,
        "image_content_type": mime,
        "image_url": f"/api/media/{media_id}",
    }
    return meta, raw_bytes


def resolve_media_for_user(media_id: str, user_id: str) -> Path:
    """Resolve media file path strictly checking user ownership."""
    validate_media_id(media_id)
    if not _USER_ID_RE.fullmatch(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user identifier.")

    base = ensure_uploads_dir()
    user_file = (base / user_id / media_id).resolve()
    if user_file.is_file() and user_file.parent == (base / user_id).resolve():
        return user_file

    # Check if another user owns this media_id to return explicit 403 Forbidden
    for subdir in base.iterdir():
        if subdir.is_dir() and subdir.name != user_id:
            other_file = subdir / media_id
            if other_file.is_file():
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have permission to access this image.",
                )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Requested image not found.",
    )


def delete_image_file_if_exists(image_path: str | None) -> None:
    """Safely remove an uploaded file from disk given its relative `user_id/media_id` path."""
    if not image_path:
        return
    base = ensure_uploads_dir()
    target = (base / image_path).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        return
    if target.is_file():
        target.unlink(missing_ok=True)
