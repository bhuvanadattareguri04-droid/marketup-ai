"""MongoDB Atlas connection manager and collection accessors."""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import HTTPException, status
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from backend.config import get_settings

logger = logging.getLogger("marketup.database")

_client: Optional[MongoClient] = None
_indexes_initialized: bool = False


def get_mongo_client() -> MongoClient:
    """Return a cached MongoClient or raise 503 if not configured."""
    global _client
    settings = get_settings()

    if not settings.is_mongodb_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "MongoDB Atlas is not configured. Set a valid MONGODB_URI in backend/.env "
                "for Live Mode, or use Demo Mode to explore without database credentials."
            ),
        )

    if _client is None:
        _client = MongoClient(
            settings.mongodb_uri,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
        )
    return _client


def ensure_indexes(db: Database) -> None:
    """Create required indexes once per process."""
    global _indexes_initialized
    if _indexes_initialized:
        return

    db["users"].create_index([("email", ASCENDING)], unique=True)
    db["businesses"].create_index([("user_id", ASCENDING)], unique=True)
    db["contents"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db["content_plans"].create_index([("user_id", ASCENDING), ("scheduled_date", ASCENDING)])
    db["campaigns"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    _indexes_initialized = True


def get_db() -> Database:
    """Return the MongoDB database instance, verifying connectivity on first use."""
    settings = get_settings()
    try:
        client = get_mongo_client()
        db = client[settings.mongodb_db_name]
        ensure_indexes(db)
        return db
    except HTTPException:
        raise
    except PyMongoError as exc:
        logger.error("MongoDB connection error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to connect to MongoDB Atlas. Verify MONGODB_URI and network access.",
        ) from exc


def check_mongo_health() -> tuple[bool, bool, Optional[str]]:
    """Return (configured, connected, error_message) without raising."""
    settings = get_settings()
    if not settings.is_mongodb_configured:
        return False, False, "MONGODB_URI not configured"
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return True, True, None
    except Exception as exc:  # noqa: BLE001
        return True, False, str(exc)


def close_mongo_client() -> None:
    """Close MongoDB client cleanly on shutdown."""
    global _client, _indexes_initialized
    if _client is not None:
        _client.close()
        _client = None
    _indexes_initialized = False
