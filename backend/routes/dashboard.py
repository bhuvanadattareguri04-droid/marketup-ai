"""Dashboard statistics and Chart.js activity analytics routes."""

from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, Depends

from backend.services import repository
from backend.utils.security import CurrentUser, get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    contents = repository.list_contents(current_user)
    plans = repository.list_plans(current_user)
    campaigns = repository.list_campaigns(current_user)
    business = repository.get_business_for_user(current_user)

    planned_count = sum(1 for p in plans if p.get("status") == "Planned")
    completed_count = sum(1 for p in plans if p.get("status") == "Completed")
    draft_count = sum(1 for p in plans if p.get("status") == "Draft")
    active_campaigns_count = sum(1 for c in campaigns if c.get("status") == "Active")

    return {
        "has_business_profile": business is not None,
        "business_name": (business or {}).get("business_name"),
        "totals": {
            "generated_content": len(contents),
            "planned_posts": planned_count,
            "completed_posts": completed_count,
            "draft_posts": draft_count,
            "total_planner_posts": len(plans),
            "saved_campaigns": len(campaigns),
            "active_campaigns": active_campaigns_count,
        },
        "recent_content": contents[:4],
        "recent_campaigns": campaigns[:3],
        "upcoming_plans": [p for p in plans if p.get("status") != "Completed"][:5],
    }


@router.get("/activity")
def get_dashboard_activity(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    contents = repository.list_contents(current_user)
    plans = repository.list_plans(current_user)
    campaigns = repository.list_campaigns(current_user)

    # 1. Content generation by content type
    type_labels = ["Caption", "Promotional Post", "Product Description", "Reel Script"]
    type_counts_map = Counter(c.get("content_type", "Caption") for c in contents)
    content_by_type = {
        "labels": type_labels,
        "counts": [type_counts_map.get(label, 0) for label in type_labels],
    }

    # 2. Planned vs Completed vs Draft posts
    status_labels = ["Planned", "Completed", "Draft"]
    status_counts_map = Counter(p.get("status", "Planned") for p in plans)
    planner_by_status = {
        "labels": status_labels,
        "counts": [status_counts_map.get(label, 0) for label in status_labels],
    }

    # 3. 7-day Marketing Activity Overview (contents created + scheduled posts + campaigns by day)
    today = date.today()
    last_7_days = [(today - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
    content_by_day = Counter(str(c.get("created_at", ""))[:10] for c in contents)
    plans_by_day = Counter(str(p.get("scheduled_date", ""))[:10] for p in plans)
    campaigns_by_day = Counter(str(cm.get("created_at", ""))[:10] for cm in campaigns)

    activity_overview = {
        "labels": [date.fromisoformat(d).strftime("%a %d") for d in last_7_days],
        "contents": [content_by_day.get(d, 0) for d in last_7_days],
        "planned_posts": [plans_by_day.get(d, 0) for d in last_7_days],
        "campaigns": [campaigns_by_day.get(d, 0) for d in last_7_days],
    }

    # Recent activity feed combining real records
    feed = []
    for item in contents[:5]:
        feed.append(
            {
                "kind": "content",
                "title": item.get("title", "Saved Content"),
                "subtitle": f"{item.get('platform', '')} · {item.get('content_type', '')}",
                "timestamp": item.get("created_at", ""),
            }
        )
    for item in plans[:5]:
        feed.append(
            {
                "kind": "planner",
                "title": item.get("title", "Scheduled Post"),
                "subtitle": f"{item.get('scheduled_date', '')} · {item.get('status', 'Planned')}",
                "timestamp": item.get("created_at", ""),
            }
        )
    for item in campaigns[:5]:
        feed.append(
            {
                "kind": "campaign",
                "title": item.get("campaign_name", "Marketing Campaign"),
                "subtitle": f"Budget ₹{item.get('budget', 0):,.0f} · {item.get('status', 'Draft')}",
                "timestamp": item.get("created_at", ""),
            }
        )

    feed.sort(key=lambda x: x.get("timestamp", ""), reverse=True)

    return {
        "content_by_type": content_by_type,
        "planner_by_status": planner_by_status,
        "activity_overview": activity_overview,
        "recent_activity": feed[:8],
    }
