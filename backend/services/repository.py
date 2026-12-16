"""MongoDB Atlas data repository with strict user ownership checks."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import HTTPException, status
from pymongo import DESCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from backend.database import get_db
from backend.services.media_service import delete_image_file_if_exists, resolve_media_for_user
from backend.utils.security import CurrentUser
from backend.utils.serializers import parse_object_id, serialize_doc, utc_now


def _require_business(user: CurrentUser) -> dict[str, Any]:
    biz = get_business_for_user(user)
    if not biz:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete your business profile first so AI and records stay linked to your business.",
        )
    return biz


# ---------------------------------------------------------------------------
# Business Profile
# ---------------------------------------------------------------------------


def get_business_for_user(user: CurrentUser) -> Optional[dict[str, Any]]:
    db = get_db()
    doc = db["businesses"].find_one({"user_id": parse_object_id(user.id, "user")})
    return serialize_doc(doc)


def upsert_business_for_user(user: CurrentUser, data: dict[str, Any]) -> dict[str, Any]:
    db = get_db()
    user_oid = parse_object_id(user.id, "user")
    now = utc_now()
    existing = db["businesses"].find_one({"user_id": user_oid})

    try:
        if existing:
            db["businesses"].update_one(
                {"_id": existing["_id"], "user_id": user_oid},
                {"$set": {**data, "updated_at": now}},
            )
            updated = db["businesses"].find_one({"_id": existing["_id"]})
            return serialize_doc(updated)  # type: ignore[return-value]

        doc = {
            "user_id": user_oid,
            **data,
            "created_at": now,
            "updated_at": now,
        }
        result = db["businesses"].insert_one(doc)
        created = db["businesses"].find_one({"_id": result.inserted_id})
        return serialize_doc(created)  # type: ignore[return-value]
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Business profile already exists for this user.",
        ) from exc
    except PyMongoError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save business profile.",
        ) from exc


# ---------------------------------------------------------------------------
# Generated Content
# ---------------------------------------------------------------------------


def _serialize_content(doc: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    out = serialize_doc(doc)
    if not out:
        return None
    media_id = out.get("media_id")
    if not media_id and out.get("image_path"):
        media_id = str(out["image_path"]).split("/")[-1]
        out["media_id"] = media_id
    if media_id:
        out["image_url"] = f"/api/media/{media_id}"
    return out


def list_contents(user: CurrentUser) -> list[dict[str, Any]]:
    db = get_db()
    cursor = db["contents"].find({"user_id": parse_object_id(user.id, "user")}).sort(
        "created_at", DESCENDING
    )
    return [_serialize_content(doc) for doc in cursor if doc]  # type: ignore[misc]


def create_content(user: CurrentUser, data: dict[str, Any]) -> dict[str, Any]:
    biz = _require_business(user)
    payload = dict(data)
    if payload.get("media_id"):
        resolve_media_for_user(payload["media_id"], user.id)
        payload["image_path"] = f"{user.id}/{payload['media_id']}"

    db = get_db()
    doc = {
        "user_id": parse_object_id(user.id, "user"),
        "business_id": parse_object_id(biz["id"], "business"),
        **payload,
        "created_at": utc_now(),
    }
    res = db["contents"].insert_one(doc)
    created = db["contents"].find_one({"_id": res.inserted_id})
    return _serialize_content(created)  # type: ignore[return-value]


def update_content(
    user: CurrentUser, content_id: str, updates: dict[str, Any]
) -> dict[str, Any]:
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update.",
        )

    payload = dict(updates)
    if payload.get("media_id"):
        resolve_media_for_user(payload["media_id"], user.id)
        payload["image_path"] = f"{user.id}/{payload['media_id']}"

    db = get_db()
    oid = parse_object_id(content_id, "content")
    user_oid = parse_object_id(user.id, "user")
    res = db["contents"].update_one({"_id": oid, "user_id": user_oid}, {"$set": payload})
    if res.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found."
        )
    doc = db["contents"].find_one({"_id": oid, "user_id": user_oid})
    return _serialize_content(doc)  # type: ignore[return-value]


def delete_content(user: CurrentUser, content_id: str) -> None:
    db = get_db()
    oid = parse_object_id(content_id, "content")
    user_oid = parse_object_id(user.id, "user")
    existing = db["contents"].find_one({"_id": oid, "user_id": user_oid})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content item not found."
        )

    image_path = existing.get("image_path")
    db["contents"].delete_one({"_id": oid, "user_id": user_oid})

    if image_path:
        still_referenced = db["contents"].count_documents(
            {"user_id": user_oid, "image_path": image_path}
        )
        if still_referenced == 0:
            delete_image_file_if_exists(image_path)


# ---------------------------------------------------------------------------
# Content Plans
# ---------------------------------------------------------------------------


def list_plans(user: CurrentUser) -> list[dict[str, Any]]:
    db = get_db()
    cursor = db["content_plans"].find({"user_id": parse_object_id(user.id, "user")}).sort(
        "scheduled_date", 1
    )
    return [serialize_doc(doc) for doc in cursor if doc]  # type: ignore[misc]


def create_plan(user: CurrentUser, data: dict[str, Any]) -> dict[str, Any]:
    biz = _require_business(user)
    db = get_db()
    payload = dict(data)
    if payload.get("content_id"):
        payload["content_id"] = parse_object_id(payload["content_id"], "content")
    doc = {
        "user_id": parse_object_id(user.id, "user"),
        "business_id": parse_object_id(biz["id"], "business"),
        **payload,
        "created_at": utc_now(),
    }
    res = db["content_plans"].insert_one(doc)
    created = db["content_plans"].find_one({"_id": res.inserted_id})
    return serialize_doc(created)  # type: ignore[return-value]


def update_plan(
    user: CurrentUser, plan_id: str, updates: dict[str, Any]
) -> dict[str, Any]:
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update.",
        )

    db = get_db()
    oid = parse_object_id(plan_id, "plan")
    user_oid = parse_object_id(user.id, "user")
    payload = dict(updates)
    if "content_id" in payload and payload["content_id"]:
        payload["content_id"] = parse_object_id(payload["content_id"], "content")
    res = db["content_plans"].update_one(
        {"_id": oid, "user_id": user_oid}, {"$set": payload}
    )
    if res.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content plan item not found."
        )
    doc = db["content_plans"].find_one({"_id": oid, "user_id": user_oid})
    return serialize_doc(doc)  # type: ignore[return-value]


def delete_plan(user: CurrentUser, plan_id: str) -> None:
    db = get_db()
    oid = parse_object_id(plan_id, "plan")
    user_oid = parse_object_id(user.id, "user")
    res = db["content_plans"].delete_one({"_id": oid, "user_id": user_oid})
    if res.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Content plan item not found."
        )


# ---------------------------------------------------------------------------
# Marketing Campaigns
# ---------------------------------------------------------------------------


def list_campaigns(user: CurrentUser) -> list[dict[str, Any]]:
    db = get_db()
    cursor = db["campaigns"].find({"user_id": parse_object_id(user.id, "user")}).sort(
        "created_at", DESCENDING
    )
    return [serialize_doc(doc) for doc in cursor if doc]  # type: ignore[misc]


def create_campaign(user: CurrentUser, data: dict[str, Any]) -> dict[str, Any]:
    biz = _require_business(user)
    db = get_db()
    doc = {
        "user_id": parse_object_id(user.id, "user"),
        "business_id": parse_object_id(biz["id"], "business"),
        **data,
        "created_at": utc_now(),
    }
    res = db["campaigns"].insert_one(doc)
    created = db["campaigns"].find_one({"_id": res.inserted_id})
    return serialize_doc(created)  # type: ignore[return-value]


def update_campaign(
    user: CurrentUser, campaign_id: str, updates: dict[str, Any]
) -> dict[str, Any]:
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update.",
        )

    db = get_db()
    oid = parse_object_id(campaign_id, "campaign")
    user_oid = parse_object_id(user.id, "user")
    res = db["campaigns"].update_one(
        {"_id": oid, "user_id": user_oid}, {"$set": updates}
    )
    if res.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found."
        )
    doc = db["campaigns"].find_one({"_id": oid, "user_id": user_oid})
    return serialize_doc(doc)  # type: ignore[return-value]


def delete_campaign(user: CurrentUser, campaign_id: str) -> None:
    db = get_db()
    oid = parse_object_id(campaign_id, "campaign")
    user_oid = parse_object_id(user.id, "user")
    res = db["campaigns"].delete_one({"_id": oid, "user_id": user_oid})
    if res.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found."
        )
