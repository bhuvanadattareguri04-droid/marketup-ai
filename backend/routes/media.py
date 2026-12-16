"""Authenticated media retrieval routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from backend.services.media_service import resolve_media_for_user
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/media", tags=["Media"])


@router.get("/{media_id}")
def get_media_file(
    media_id: str,
    current_user: CurrentUser = Depends(get_current_user),
) -> FileResponse:
    """Serve an uploaded product image only to its owning user."""
    file_path = resolve_media_for_user(media_id, current_user.id)
    ext = file_path.suffix.lower().lstrip(".")
    media_type = "image/jpeg" if ext in {"jpg", "jpeg"} else f"image/{ext}"
    return FileResponse(
        path=file_path,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )
