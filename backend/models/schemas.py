"""Pydantic request and response schemas for MarketUp AI."""

from __future__ import annotations

from typing import Annotated, Literal, Optional

from email_validator import EmailNotValidError, validate_email
from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator


def _validate_email_allowing_test(value: str) -> str:
    try:
        info = validate_email(
            value.strip(),
            check_deliverability=False,
            test_environment=True,
        )
        return info.normalized
    except EmailNotValidError as exc:
        raise ValueError(str(exc)) from exc


ValidatedEmail = Annotated[str, AfterValidator(_validate_email_allowing_test)]

PlatformType = Literal["Instagram", "Facebook", "LinkedIn"]
CampaignPlatformType = Literal["Instagram", "Facebook", "LinkedIn", "Multi-platform"]
ContentType = Literal["Caption", "Promotional Post", "Product Description", "Reel Script"]
BrandToneType = Literal["Professional", "Friendly", "Creative", "Persuasive"]
PlanStatusType = Literal["Planned", "Completed", "Draft"]
CampaignStatusType = Literal["Draft", "Active", "Completed"]


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: ValidatedEmail
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return cleaned

    @model_validator(mode="after")
    def passwords_match(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(BaseModel):
    email: ValidatedEmail
    password: str = Field(..., min_length=1, max_length=128)


# ---------------------------------------------------------------------------
# Business Profile
# ---------------------------------------------------------------------------


class BusinessProfilePayload(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=10, max_length=1500)
    products_services: str = Field(..., min_length=3, max_length=1000)
    target_audience: str = Field(..., min_length=3, max_length=500)
    location: str = Field(..., min_length=2, max_length=120)
    platforms: list[str] = Field(..., min_length=1)
    brand_voice: str = Field(..., min_length=2, max_length=80)

    @field_validator("platforms")
    @classmethod
    def validate_platforms(cls, v: list[str]) -> list[str]:
        cleaned = [p.strip() for p in v if p and p.strip()]
        if not cleaned:
            raise ValueError("Select at least one preferred marketing platform.")
        return cleaned


# ---------------------------------------------------------------------------
# AI Content Studio
# ---------------------------------------------------------------------------


class ContentGenerateRequest(BaseModel):
    platform: PlatformType
    content_type: ContentType
    product_or_service: str = Field(..., min_length=2, max_length=250)
    target_audience: str = Field(..., min_length=2, max_length=300)
    objective: str = Field(..., min_length=3, max_length=300)
    brand_tone: BrandToneType
    regenerate: bool = False
    variation_seed: int = Field(default=0, ge=0, le=1000)


class ContentCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=180)
    platform: PlatformType
    content_type: ContentType
    caption: str = Field(..., min_length=5, max_length=5000)
    hashtags: list[str] = Field(default_factory=list)
    call_to_action: str = Field(..., min_length=2, max_length=400)
    media_id: Optional[str] = Field(default=None, max_length=80)
    image_path: Optional[str] = Field(default=None, max_length=255)
    image_filename: Optional[str] = Field(default=None, max_length=180)
    image_content_type: Optional[str] = Field(default=None, max_length=80)
    image_analysis: Optional[str] = Field(default=None, max_length=1000)
    is_sample: bool = False

    @field_validator("hashtags")
    @classmethod
    def normalize_hashtags(cls, v: list[str]) -> list[str]:
        normalized = []
        for tag in v:
            t = tag.strip()
            if not t:
                continue
            if not t.startswith("#"):
                t = f"#{t.lstrip('#')}"
            normalized.append(t)
        return normalized


class ContentUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=180)
    platform: Optional[PlatformType] = None
    content_type: Optional[ContentType] = None
    caption: Optional[str] = Field(default=None, min_length=5, max_length=5000)
    hashtags: Optional[list[str]] = None
    call_to_action: Optional[str] = Field(default=None, min_length=2, max_length=400)
    media_id: Optional[str] = Field(default=None, max_length=80)
    image_path: Optional[str] = Field(default=None, max_length=255)
    image_filename: Optional[str] = Field(default=None, max_length=180)
    image_content_type: Optional[str] = Field(default=None, max_length=80)
    image_analysis: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("hashtags")
    @classmethod
    def normalize_hashtags(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is None:
            return None
        normalized = []
        for tag in v:
            t = tag.strip()
            if not t:
                continue
            if not t.startswith("#"):
                t = f"#{t.lstrip('#')}"
            normalized.append(t)
        return normalized


# ---------------------------------------------------------------------------
# Smart Content Planner
# ---------------------------------------------------------------------------


class PlannerGenerateRequest(BaseModel):
    week_start: Optional[str] = Field(
        default=None,
        description="ISO date YYYY-MM-DD for Monday of the target week",
    )
    focus_goal: Optional[str] = Field(default=None, max_length=250)
    platforms: Optional[list[str]] = None

    @field_validator("week_start")
    @classmethod
    def validate_week_start(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        import re

        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
            raise ValueError("week_start must be in YYYY-MM-DD format.")
        return v


class PlannerItemCreate(BaseModel):
    content_id: Optional[str] = None
    title: str = Field(..., min_length=2, max_length=180)
    description: str = Field(..., min_length=3, max_length=1500)
    scheduled_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    platform: Optional[str] = Field(default="Instagram", max_length=50)
    content_type: Optional[str] = Field(default="Promotional Post", max_length=60)
    hashtags: list[str] = Field(default_factory=list)
    status: PlanStatusType = "Planned"


class PlannerBatchCreate(BaseModel):
    items: list[PlannerItemCreate] = Field(..., min_length=1, max_length=14)


class PlannerItemUpdate(BaseModel):
    content_id: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=2, max_length=180)
    description: Optional[str] = Field(default=None, min_length=3, max_length=1500)
    scheduled_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    platform: Optional[str] = Field(default=None, max_length=50)
    content_type: Optional[str] = Field(default=None, max_length=60)
    hashtags: Optional[list[str]] = None
    status: Optional[PlanStatusType] = None


# ---------------------------------------------------------------------------
# AI Marketing Campaign Generator
# ---------------------------------------------------------------------------


class BudgetAllocationItem(BaseModel):
    item: str = Field(..., min_length=2, max_length=150)
    amount: float = Field(..., ge=0)
    percentage: Optional[float] = Field(default=None, ge=0, le=100)
    purpose: str = Field(..., min_length=2, max_length=300)


class TimelinePhaseItem(BaseModel):
    phase: str = Field(..., min_length=2, max_length=100)
    focus: str = Field(..., min_length=2, max_length=200)
    activities: str = Field(..., min_length=2, max_length=500)


class CampaignGenerateRequest(BaseModel):
    campaign_name: str = Field(..., min_length=2, max_length=150)
    objective: str = Field(..., min_length=3, max_length=300)
    product_or_service: str = Field(..., min_length=2, max_length=250)
    target_audience: str = Field(..., min_length=2, max_length=300)
    budget: float = Field(..., gt=0, le=100000000)
    duration: str = Field(..., min_length=2, max_length=80)
    platform: CampaignPlatformType = "Instagram"
    regenerate: bool = False
    variation_seed: int = Field(default=0, ge=0, le=1000)


class CampaignCreateRequest(BaseModel):
    campaign_name: str = Field(..., min_length=2, max_length=160)
    objective: str = Field(..., min_length=3, max_length=350)
    product_or_service: Optional[str] = Field(default="", max_length=250)
    target_audience: str = Field(..., min_length=2, max_length=350)
    description: Optional[str] = Field(default=None, max_length=3000)
    budget: float = Field(..., gt=0, le=100000000)
    duration: str = Field(..., min_length=2, max_length=80)
    platform: str = Field(default="Instagram", max_length=60)
    suggested_platforms: list[str] = Field(default_factory=list)
    start_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    strategy: str = Field(..., min_length=5, max_length=3000)
    promotional_ideas: list[str] = Field(default_factory=list)
    suggested_activities: list[str] = Field(default_factory=list)
    budget_breakdown: list[BudgetAllocationItem] = Field(default_factory=list)
    timeline: list[TimelinePhaseItem] = Field(default_factory=list)
    promotional_messages: list[str] = Field(default_factory=list)
    expected_outcomes: list[str] = Field(default_factory=list)
    status: CampaignStatusType = "Draft"


class CampaignUpdateRequest(BaseModel):
    campaign_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    objective: Optional[str] = Field(default=None, min_length=3, max_length=350)
    product_or_service: Optional[str] = Field(default=None, max_length=250)
    target_audience: Optional[str] = Field(default=None, min_length=2, max_length=350)
    description: Optional[str] = Field(default=None, max_length=3000)
    budget: Optional[float] = Field(default=None, gt=0, le=100000000)
    duration: Optional[str] = Field(default=None, min_length=2, max_length=80)
    platform: Optional[str] = Field(default=None, max_length=60)
    suggested_platforms: Optional[list[str]] = None
    start_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    strategy: Optional[str] = Field(default=None, min_length=5, max_length=3000)
    promotional_ideas: Optional[list[str]] = None
    suggested_activities: Optional[list[str]] = None
    budget_breakdown: Optional[list[BudgetAllocationItem]] = None
    timeline: Optional[list[TimelinePhaseItem]] = None
    promotional_messages: Optional[list[str]] = None
    expected_outcomes: Optional[list[str]] = None
    status: Optional[CampaignStatusType] = None
