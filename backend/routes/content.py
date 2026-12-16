"""AI Content Studio routes (text-only and image-based generation)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from backend.models.schemas import (
    BrandToneType,
    ContentCreateRequest,
    ContentGenerateRequest,
    ContentType,
    ContentUpdateRequest,
    PlatformType,
)
from backend.services import ai_service, media_service, repository
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/content", tags=["AI Content Studio"])


@router.post("/generate")
def generate_content(
    payload: ContentGenerateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    business = repository.get_business_for_user(current_user)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please set up your Business Profile first so AI can tailor content to your brand.",
        )

    result = ai_service.generate_marketing_content(
        request_data=payload.model_dump(),
        business=business,
    )
    return {"generated": result}


@router.post("/generate-with-image")
async def generate_content_with_image(
    platform: PlatformType = Form(...),
    content_type: ContentType = Form(...),
    product_or_service: str = Form(default=""),
    target_audience: str = Form(...),
    objective: str = Form(...),
    brand_tone: BrandToneType = Form(...),
    regenerate: bool = Form(default=False),
    variation_seed: int = Form(default=0),
    existing_media_id: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    business = repository.get_business_for_user(current_user)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please set up your Business Profile first so AI can tailor content to your brand.",
        )

    audience_clean = target_audience.strip()
    objective_clean = objective.strip()
    if len(audience_clean) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Target audience must be at least 2 characters.",
        )
    if len(objective_clean) < 3:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Campaign objective must be at least 3 characters.",
        )

    if image is not None and image.filename:
        media_meta, raw_bytes = await media_service.validate_and_save_upload(
            image, current_user.id
        )
    elif existing_media_id:
        media_meta, raw_bytes = media_service.load_user_media_bytes(
            existing_media_id.strip(), current_user.id
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No image selected. Please upload a JPG, JPEG, PNG, or WEBP product photo.",
        )

    result = ai_service.generate_marketing_content_with_image(
        request_data={
            "platform": platform,
            "content_type": content_type,
            "product_or_service": product_or_service.strip(),
            "target_audience": audience_clean,
            "objective": objective_clean,
            "brand_tone": brand_tone,
            "regenerate": regenerate,
            "variation_seed": max(0, variation_seed),
        },
        business=business,
        image_bytes=raw_bytes,
        image_mime_type=media_meta["image_content_type"],
    )

    return {
        "generated": {
            **result,
            **media_meta,
        }
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def save_content(
    payload: ContentCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    saved = repository.create_content(current_user, payload.model_dump())
    return {"content": saved}


@router.get("")
def list_content(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    items = repository.list_contents(current_user)
    return {"contents": items, "total": len(items)}


@router.put("/{content_id}")
def update_content(
    content_id: str,
    payload: ContentUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    updated = repository.update_content(current_user, content_id, updates)
    return {"content": updated}


@router.delete("/{content_id}")
def delete_content(
    content_id: str,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    repository.delete_content(current_user, content_id)
    return {"deleted": True, "id": content_id}
