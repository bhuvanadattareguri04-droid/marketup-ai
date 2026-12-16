"""Authentication routes: register, login, and current user."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from backend.database import get_db
from backend.models.schemas import LoginRequest, RegisterRequest
from backend.services import repository
from backend.utils.security import (
    CurrentUser,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.utils.serializers import serialize_doc, utc_now

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> dict:
    db = get_db()
    email = payload.email.lower().strip()
    existing = db["users"].find_one({"email": email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please log in.",
        )

    doc = {
        "full_name": payload.full_name,
        "email": email,
        "password_hash": hash_password(payload.password),
        "created_at": utc_now(),
    }
    try:
        res = db["users"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from exc

    user_id = str(res.inserted_id)
    token = create_access_token(user_id=user_id, email=email)
    created_user = serialize_doc(db["users"].find_one({"_id": res.inserted_id}))

    return {
        "access_token": token,
        "token_type": "bearer",
        "has_business_profile": False,
        "user": created_user,
    }


@router.post("/login")
def login(payload: LoginRequest) -> dict:
    db = get_db()
    email = payload.email.lower().strip()
    user_doc = db["users"].find_one({"email": email})
    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    user_id = str(user_doc["_id"])
    has_business = db["businesses"].find_one({"user_id": user_doc["_id"]}) is not None
    token = create_access_token(user_id=user_id, email=email)

    return {
        "access_token": token,
        "token_type": "bearer",
        "has_business_profile": has_business,
        "user": serialize_doc(user_doc),
    }


@router.get("/me")
def get_me(current_user: CurrentUser = Depends(get_current_user)) -> dict:
    business = repository.get_business_for_user(current_user)
    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
        },
        "has_business_profile": business is not None,
        "business": business,
    }
