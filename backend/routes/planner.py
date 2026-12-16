"""Smart Content Planner routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.models.schemas import (
    PlannerBatchCreate,
    PlannerGenerateRequest,
    PlannerItemCreate,
    PlannerItemUpdate,
)
from backend.services import ai_service, repository
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/planner", tags=["Smart Content Planner"])


@router.post("/generate")
def generate_weekly_plan(
    payload: PlannerGenerateRequest | None = None,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    business = repository.get_business_for_user(current_user)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete your Business Profile before generating a weekly content plan.",
        )

    req = payload or PlannerGenerateRequest()
    plan = ai_service.generate_weekly_plan(
        week_start=req.week_start,
        focus_goal=req.focus_goal,
        platforms=req.platforms,
        business=business,
    )
    return {"generated_plan": plan}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_plan_item(
    payload: PlannerItemCreate,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    saved = repository.create_plan(current_user, payload.model_dump())
    return {"plan_item": saved}


@router.post("/batch", status_code=status.HTTP_201_CREATED)
def create_plan_batch(
    payload: PlannerBatchCreate,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    saved_items = [
        repository.create_plan(current_user, item.model_dump())
        for item in payload.items
    ]
    return {"plan_items": saved_items, "count": len(saved_items)}


@router.get("")
def list_plan_items(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    items = repository.list_plans(current_user)
    return {"plan_items": items, "total": len(items)}


@router.put("/{plan_id}")
def update_plan_item(
    plan_id: str,
    payload: PlannerItemUpdate,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    updates = payload.model_dump(exclude_unset=True)
    updated = repository.update_plan(current_user, plan_id, updates)
    return {"plan_item": updated}


@router.delete("/{plan_id}")
def delete_plan_item(
    plan_id: str,
    current_user: CurrentUser = Depends(get_current_user),
) -> dict:
    repository.delete_plan(current_user, plan_id)
    return {"deleted": True, "id": plan_id}
