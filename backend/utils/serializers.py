"""MongoDB ObjectId validation and document serialization helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from fastapi import HTTPException, status


def parse_object_id(value: str, label: str = "resource") -> ObjectId:
    """Validate and convert a string ID to MongoDB ObjectId."""
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label} ID format.",
        )
    return ObjectId(value)


def serialize_value(value: Any) -> Any:
    """Recursively convert ObjectId and datetime instances to JSON-safe values."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.isoformat()
    if isinstance(value, list):
        return [serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}
    return value


def serialize_doc(doc: dict[str, Any] | None) -> dict[str, Any] | None:
    """Convert a MongoDB document into a JSON-serializable dict with string `id`."""
    if doc is None:
        return None
    out: dict[str, Any] = {}
    for key, val in doc.items():
        if key == "_id":
            out["id"] = str(val)
        elif key == "password_hash":
            continue
        else:
            out[key] = serialize_value(val)
    return out


def utc_now() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)
