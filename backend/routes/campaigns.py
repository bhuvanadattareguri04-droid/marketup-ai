"""AI Marketing Campaign Generator routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.models.schemas import (
    CampaignCreateRequest,
    CampaignGenerateRequest,
    CampaignUpdateRequest,
)
from backend.services import ai_service, repository
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/campaigns", tags=["AI Campaign Studio"])


@router.post("/generate")
def generate_campaign(
    payload: CampaignGenerateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    business = repository.get_business_for_user(current_user)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete your Business Profile before generating a marketing campaign.",
        )

    generated = ai_service.generate_marketing_campaign(
        request_data=payload.model_dump(),
        business=business,
    )
    return {"generated_campaign": generated}


@router.post("", status_code=status.HTTP_201_CREATED)
def save_campaign(
    payload: CampaignCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    data = payload.model_dump()
    total_allocated = sum(item["amount"] for item in data.get("budget_breakdown", []))
    if total_allocated > data["budget"] + 0.01:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Budget breakdown total cannot exceed the campaign budget.",
        )
    saved = repository.create_campaign(current_user, data)
    return {"campaign": saved}


@router.get("")
def list_campaigns(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    items = repository.list_campaigns(current_user)
    return {"campaigns": items, "total": len(items)}


@router.put("/{campaign_id}")
def update_campaign(
    campaign_id: str,
    payload: CampaignUpdateRequest,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    updated = repository.update_campaign(current_user, campaign_id, updates)
    return {"campaign": updated}


@router.delete("/{campaign_id}")
def delete_campaign(
    campaign_id: str,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    repository.delete_campaign(current_user, campaign_id)
    return {"deleted": True, "id": campaign_id}
