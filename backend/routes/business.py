"""Business profile routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.models.schemas import BusinessProfilePayload
from backend.services import repository
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/business", tags=["Business Profile"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_business(
    payload: BusinessProfilePayload,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    existing = repository.get_business_for_user(current_user)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Business profile already exists. Use PUT /api/business to update it.",
        )
    saved = repository.upsert_business_for_user(current_user, payload.model_dump())
    return {"business": saved}


@router.get("")
def get_business(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    business = repository.get_business_for_user(current_user)
    return {"business": business}


@router.put("")
def update_business(
    payload: BusinessProfilePayload,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    saved = repository.upsert_business_for_user(current_user, payload.model_dump())
    return {"business": saved}
