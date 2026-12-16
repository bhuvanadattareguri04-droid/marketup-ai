"""Groq AI integration for MarketUp AI."""

from __future__ import annotations

import base64
from datetime import date, timedelta
import json
import logging
from typing import Any, Optional

import httpx
from fastapi import HTTPException, status

from backend.config import get_settings

logger = logging.getLogger("marketup.ai")

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def _format_business_context(business: Optional[dict[str, Any]]) -> str:
    if not business:
        return "No saved business profile provided."
    platforms = ", ".join(business.get("platforms") or [])
    return (
        f"Business Name: {business.get('business_name', 'N/A')}\n"
        f"Category: {business.get('category', 'N/A')}\n"
        f"Description: {business.get('description', 'N/A')}\n"
        f"Products/Services: {business.get('products_services', 'N/A')}\n"
        f"Target Audience: {business.get('target_audience', 'N/A')}\n"
        f"Location: {business.get('location', 'N/A')}\n"
        f"Preferred Platforms: {platforms or 'N/A'}\n"
        f"Brand Voice: {business.get('brand_voice', 'N/A')}"
    )


def _call_groq_json(
    system_prompt: str,
    user_prompt: str | list[dict[str, Any]],
    *,
    temperature: float = 0.7,
    model_override: Optional[str] = None,
) -> dict[str, Any]:
    """Call Groq chat completions API and parse a structured JSON object."""
    settings = get_settings()
    if not settings.is_groq_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Groq API key is not configured. Add a valid GROQ_API_KEY to backend/.env.",
        )

    target_model = (model_override or settings.groq_model).strip()
    if not target_model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No Groq model configured for this request.",
        )

    headers = {
        "Authorization": f"Bearer {settings.groq_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": target_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }

    try:
        with httpx.Client(timeout=settings.groq_timeout_seconds) as client:
            resp = client.post(GROQ_API_URL, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        logger.warning("Groq API request timed out: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Groq AI request timed out. Please try again in a moment.",
        ) from exc
    except httpx.RequestError as exc:
        logger.error("Groq API connection error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to reach Groq API. Check your internet connection.",
        ) from exc

    if resp.status_code == 401:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq API rejected the configured GROQ_API_KEY (401 Unauthorized).",
        )
    if resp.status_code == 429:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Groq API rate limit reached. Please wait a few seconds and try again.",
        )
    if resp.status_code >= 400:
        err_msg = f"Groq API returned status {resp.status_code}."
        try:
            err_body = resp.json()
            if isinstance(err_body, dict) and "error" in err_body:
                err_msg = err_body["error"].get("message", err_msg)
        except Exception:  # noqa: BLE001
            pass
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq AI error: {err_msg}",
        )

    try:
        data = resp.json()
        raw_content = data["choices"][0]["message"]["content"]
        parsed = json.loads(raw_content)
        if not isinstance(parsed, dict):
            raise ValueError("Groq response JSON is not an object.")
        return parsed
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to parse Groq JSON output: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq AI returned an unexpected response format. Please retry.",
        ) from exc


def _normalize_hashtags(raw_tags: Any) -> list[str]:
    if isinstance(raw_tags, str):
        parts = [p.strip() for p in raw_tags.replace(",", " ").split() if p.strip()]
    elif isinstance(raw_tags, list):
        parts = [str(p).strip() for p in raw_tags if str(p).strip()]
    else:
        parts = []

    out: list[str] = []
    for tag in parts[:8]:
        cleaned = f"#{tag.lstrip('#').replace(' ', '')}"
        if len(cleaned) > 1 and cleaned not in out:
            out.append(cleaned)
    return out


# ---------------------------------------------------------------------------
# 1. AI Content Generation
# ---------------------------------------------------------------------------


def generate_marketing_content(
    *,
    request_data: dict[str, Any],
    business: Optional[dict[str, Any]],
) -> dict[str, Any]:
    platform = request_data["platform"]
    content_type = request_data["content_type"]
    product = request_data["product_or_service"]
    audience = request_data["target_audience"]
    objective = request_data["objective"]
    tone = request_data["brand_tone"]
    regenerate = bool(request_data.get("regenerate", False))
    variation_seed = int(request_data.get("variation_seed") or 0)

    format_rule = (
        "- Structure caption with clear timestamped beats ([0-3s Hook], [4-10s], etc.).\n"
        if content_type == "Reel Script"
        else "- Write a ready-to-publish post/caption tailored to the format (do not include video timestamps).\n"
    )
    system_prompt = (
        "You are MarketUp AI, a senior small-business marketing copywriter. "
        "Return ONLY valid JSON with these exact keys:\n"
        '{"title": string, "caption": string, "hashtags": [string, ...], "call_to_action": string}\n'
        "Guidelines:\n"
        "- Tailor copy to the business profile, platform norms, content type, and brand tone.\n"
        f"{format_rule}"
        "- Provide 4 to 6 relevant hashtags starting with #.\n"
        "- Never fabricate fake reviews or guaranteed outcomes."
    )
    variation_note = (
        f"\nVariation Request: This is regeneration #{max(1, variation_seed)}. "
        "Use a noticeably different opening hook, phrasing, and call-to-action angle than a standard first draft."
        if regenerate or variation_seed > 0
        else ""
    )
    user_prompt = (
        f"Business Context:\n{_format_business_context(business)}\n\n"
        f"Content Request:\n"
        f"- Platform: {platform}\n"
        f"- Content Type: {content_type}\n"
        f"- Product or Service: {product}\n"
        f"- Target Audience: {audience}\n"
        f"- Campaign Objective: {objective}\n"
        f"- Brand Tone: {tone}\n"
        f"{variation_note}"
    )

    parsed = _call_groq_json(
        system_prompt,
        user_prompt,
        temperature=0.9 if (regenerate or variation_seed > 0) else 0.7,
    )
    title = str(parsed.get("title") or f"{platform} {content_type}: {product}").strip()
    caption = str(parsed.get("caption") or "").strip()
    cta = str(parsed.get("call_to_action") or "").strip()
    hashtags = _normalize_hashtags(parsed.get("hashtags"))

    if not caption or not cta:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq AI returned incomplete content fields. Please try generating again.",
        )

    model_name = get_settings().groq_model
    return {
        "title": title[:180],
        "platform": platform,
        "content_type": content_type,
        "caption": caption,
        "hashtags": hashtags,
        "call_to_action": cta[:400],
        "model": model_name,
        "is_sample": False,
        "notice": f"Generated with Groq ({model_name}).",
    }


def generate_marketing_content_with_image(
    *,
    request_data: dict[str, Any],
    business: Optional[dict[str, Any]],
    image_bytes: bytes,
    image_mime_type: str,
) -> dict[str, Any]:
    """Analyze an uploaded product photo with Groq Vision and generate marketing content."""
    settings = get_settings()
    vision_model = settings.groq_vision_model
    if not vision_model:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_VISION_MODEL is not configured in backend/.env.",
        )

    platform = request_data["platform"]
    content_type = request_data["content_type"]
    product = (request_data.get("product_or_service") or "").strip()
    audience = request_data["target_audience"]
    objective = request_data["objective"]
    tone = request_data["brand_tone"]
    regenerate = bool(request_data.get("regenerate", False))
    variation_seed = int(request_data.get("variation_seed") or 0)

    format_rule = (
        "- Structure caption with clear timestamped beats ([0-3s Hook], [4-10s], etc.).\n"
        if content_type == "Reel Script"
        else "- Write a ready-to-publish post/caption tailored to the platform (do not put hashtags or video timestamps inside caption).\n"
    )
    system_prompt = (
        "You are MarketUp AI, a senior small-business visual marketing copywriter. "
        "Carefully inspect the uploaded product photo and return ONLY valid JSON with these exact keys:\n"
        '{"image_analysis": string, "title": string, "caption": string, "hashtags": [string, ...], "call_to_action": string}\n'
        "Guidelines:\n"
        "- image_analysis: Write a concise 1-2 sentence objective description of what is actually visible in the uploaded photo.\n"
        "- Ground the title, caption, hashtags, and call_to_action in what you actually see in the image AND the business profile.\n"
        f"{format_rule}"
        "- Provide 4 to 6 relevant hashtags starting with # inside the hashtags array.\n"
        "- Never fabricate customer reviews or guaranteed business outcomes."
    )
    variation_note = (
        f"\nVariation Request: This is regeneration #{max(1, variation_seed)}. "
        "Keep image_analysis accurate to the photo, and write a noticeably fresh opening hook, caption phrasing, and CTA angle."
        if regenerate or variation_seed > 0
        else ""
    )
    user_text = (
        f"Business Context:\n{_format_business_context(business)}\n\n"
        f"Visual Content Request:\n"
        f"- Platform: {platform}\n"
        f"- Content Type: {content_type}\n"
        f"- Product/Service Hint: {product or 'Infer directly from the uploaded product image'}\n"
        f"- Target Audience: {audience}\n"
        f"- Campaign Objective: {objective}\n"
        f"- Brand Tone: {tone}\n"
        f"{variation_note}"
    )

    b64_image = base64.b64encode(image_bytes).decode("ascii")
    user_content: list[dict[str, Any]] = [
        {"type": "text", "text": user_text},
        {
            "type": "image_url",
            "image_url": {"url": f"data:{image_mime_type};base64,{b64_image}"},
        },
    ]

    parsed = _call_groq_json(
        system_prompt,
        user_content,
        temperature=0.85 if (regenerate or variation_seed > 0) else 0.65,
        model_override=vision_model,
    )

    image_analysis = str(parsed.get("image_analysis") or "").strip()
    title = str(parsed.get("title") or f"{platform} {content_type}").strip()
    caption = str(parsed.get("caption") or "").strip()
    cta = str(parsed.get("call_to_action") or "").strip()
    hashtags = _normalize_hashtags(parsed.get("hashtags"))

    if not image_analysis or not caption or not cta:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq vision model returned an incomplete response. Please try generating again.",
        )

    return {
        "title": title[:180],
        "platform": platform,
        "content_type": content_type,
        "caption": caption,
        "hashtags": hashtags,
        "call_to_action": cta[:400],
        "image_analysis": image_analysis[:600],
        "model": vision_model,
        "is_sample": False,
        "notice": f"Analyzed image & generated with Groq Vision ({vision_model}).",
    }


# ---------------------------------------------------------------------------
# 2. Weekly Content Plan Generation
# ---------------------------------------------------------------------------


def _resolve_week_monday(week_start: Optional[str]) -> date:
    if week_start:
        return date.fromisoformat(week_start)
    today = date.today()
    return today - timedelta(days=today.weekday())


def generate_weekly_plan(
    *,
    week_start: Optional[str],
    focus_goal: Optional[str],
    platforms: Optional[list[str]],
    business: Optional[dict[str, Any]],
) -> dict[str, Any]:
    monday = _resolve_week_monday(week_start)
    preferred = platforms or (business or {}).get("platforms") or ["Instagram", "Facebook"]
    primary_platform = preferred[0] if preferred else "Instagram"
    goal_text = focus_goal or "Drive consistent local engagement and weekly inquiries"

    system_prompt = (
        "You are MarketUp AI, a small-business social media strategist. "
        "Return ONLY valid JSON with this exact structure:\n"
        '{"items": [{"day_offset": 0..6, "title": string, "description": string, '
        '"hashtags": [string, ...], '
        '"platform": "Instagram"|"Facebook"|"LinkedIn", '
        '"content_type": "Caption"|"Promotional Post"|"Product Description"|"Reel Script"}]}\n'
        "Generate exactly 7 items covering day_offset 0 (Monday) through 6 (Sunday). "
        "Tailor every post specifically to the business profile and goal."
    )
    user_prompt = (
        f"Business Context:\n{_format_business_context(business)}\n\n"
        f"Week Starting (Monday): {monday.isoformat()}\n"
        f"Target Platforms: {', '.join(preferred)}\n"
        f"Weekly Focus Goal: {goal_text}\n"
    )
    parsed = _call_groq_json(system_prompt, user_prompt)
    raw_items = parsed.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq AI did not return a valid weekly plan list. Please retry.",
        )

    valid_platforms = {"Instagram", "Facebook", "LinkedIn"}
    valid_types = {"Caption", "Promotional Post", "Product Description", "Reel Script"}
    items = []
    for idx, entry in enumerate(raw_items[:7]):
        if not isinstance(entry, dict):
            continue
        offset = entry.get("day_offset", idx)
        try:
            offset_int = max(0, min(6, int(offset)))
        except Exception:  # noqa: BLE001
            offset_int = idx
        plat = str(entry.get("platform") or primary_platform)
        if plat not in valid_platforms:
            plat = primary_platform if primary_platform in valid_platforms else "Instagram"
        ctype = str(entry.get("content_type") or "Promotional Post")
        if ctype not in valid_types:
            ctype = "Promotional Post"

        items.append(
            {
                "title": str(entry.get("title") or f"Day {idx + 1} Post").strip()[:180],
                "description": str(entry.get("description") or "").strip()[:1500],
                "platform": plat,
                "content_type": ctype,
                "hashtags": _normalize_hashtags(entry.get("hashtags")),
                "scheduled_date": (monday + timedelta(days=offset_int)).isoformat(),
                "status": "Planned",
            }
        )

    model_name = get_settings().groq_model
    return {
        "week_start": monday.isoformat(),
        "items": items,
        "model": model_name,
        "notice": f"Weekly plan generated with Groq ({model_name}).",
    }


# ---------------------------------------------------------------------------
# 3. AI Marketing Campaign Generation
# ---------------------------------------------------------------------------


def _reconcile_budget_breakdown(
    raw_items: Any, total_budget: float
) -> list[dict[str, Any]]:
    """Ensure budget breakdown items have numeric amounts summing to <= total_budget."""
    cleaned: list[dict[str, Any]] = []
    if isinstance(raw_items, list):
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            item_name = str(entry.get("item") or "Marketing Channel").strip()[:150]
            purpose = str(entry.get("purpose") or "Campaign execution").strip()[:300]
            try:
                amount = max(0.0, float(entry.get("amount", 0)))
            except Exception:  # noqa: BLE001
                amount = 0.0
            cleaned.append({"item": item_name, "amount": amount, "purpose": purpose})

    if not cleaned:
        cleaned = [
            {
                "item": "Targeted Social Media Promotion",
                "amount": round(total_budget * 0.55, 2),
                "purpose": "Local audience reach and awareness",
            },
            {
                "item": "Creative & Content Production",
                "amount": round(total_budget * 0.25, 2),
                "purpose": "Short-form photos, reels, and promotional graphics",
            },
            {
                "item": "Offer Incentives / Local Print",
                "amount": round(total_budget * 0.20, 2),
                "purpose": "Customer conversion perks and counter materials",
            },
        ]

    current_sum = sum(x["amount"] for x in cleaned)
    if current_sum <= 0:
        even = round(total_budget / len(cleaned), 2)
        for entry in cleaned:
            entry["amount"] = even
        current_sum = sum(x["amount"] for x in cleaned)

    if current_sum > total_budget:
        scale = total_budget / current_sum
        running = 0.0
        for i, entry in enumerate(cleaned):
            if i == len(cleaned) - 1:
                entry["amount"] = round(max(0.0, total_budget - running), 2)
            else:
                val = round(entry["amount"] * scale, 2)
                entry["amount"] = val
                running += val

    for entry in cleaned:
        pct = round((entry["amount"] / total_budget) * 100, 1) if total_budget > 0 else 0.0
        entry["percentage"] = pct

    return cleaned


def generate_marketing_campaign(
    *,
    request_data: dict[str, Any],
    business: Optional[dict[str, Any]],
) -> dict[str, Any]:
    name = request_data["campaign_name"]
    objective = request_data["objective"]
    product = request_data["product_or_service"]
    audience = request_data["target_audience"]
    budget = float(request_data["budget"])
    duration = request_data["duration"]
    platform = request_data["platform"]
    regenerate = bool(request_data.get("regenerate", False))
    variation_seed = int(request_data.get("variation_seed") or 0)

    system_prompt = (
        "You are MarketUp AI, an expert marketing strategist for small businesses. "
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "campaign_name": string,\n'
        '  "objective": string,\n'
        '  "target_audience": string,\n'
        '  "strategy": string,\n'
        '  "promotional_ideas": [string, ...],\n'
        '  "suggested_activities": [string, ...],\n'
        '  "budget_breakdown": [{"item": string, "amount": number, "purpose": string}, ...],\n'
        '  "timeline": [{"phase": string, "focus": string, "activities": string}, ...],\n'
        '  "promotional_messages": [string, ...],\n'
        '  "expected_outcomes": [string, ...]\n'
        "}\n"
        "Critical rules:\n"
        f"- The sum of budget_breakdown amounts MUST NOT exceed {budget}.\n"
        "- Frame expected_outcomes strictly as realistic estimates, NEVER guaranteed results.\n"
        "- Tailor every recommendation to the business profile, local context, and duration."
    )
    variation_note = (
        f"\nVariation Request: This is regeneration #{max(1, variation_seed)}. "
        "Offer a fresh campaign angle, distinct promotional ideas, and new promotional messages."
        if regenerate or variation_seed > 0
        else ""
    )
    user_prompt = (
        f"Business Context:\n{_format_business_context(business)}\n\n"
        f"Campaign Brief:\n"
        f"- Campaign Name / Theme: {name}\n"
        f"- Marketing Objective: {objective}\n"
        f"- Product or Service: {product}\n"
        f"- Target Audience: {audience}\n"
        f"- Total Budget: {budget}\n"
        f"- Duration: {duration}\n"
        f"- Preferred Platform: {platform}\n"
        f"{variation_note}"
    )

    parsed = _call_groq_json(
        system_prompt,
        user_prompt,
        temperature=0.88 if (regenerate or variation_seed > 0) else 0.7,
    )
    strategy = str(parsed.get("strategy") or "").strip()
    if not strategy:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq AI returned an incomplete campaign strategy. Please try again.",
        )

    breakdown = _reconcile_budget_breakdown(parsed.get("budget_breakdown"), budget)

    raw_timeline = parsed.get("timeline")
    timeline: list[dict[str, str]] = []
    if isinstance(raw_timeline, list):
        for entry in raw_timeline[:6]:
            if isinstance(entry, dict):
                timeline.append(
                    {
                        "phase": str(entry.get("phase") or "Phase").strip()[:100],
                        "focus": str(entry.get("focus") or "Execution").strip()[:200],
                        "activities": str(entry.get("activities") or "").strip()[:500],
                    }
                )

    def _str_list(val: Any, fallback: list[str]) -> list[str]:
        if isinstance(val, list):
            items = [str(x).strip() for x in val if str(x).strip()]
            if items:
                return items[:8]
        return fallback

    model_name = get_settings().groq_model
    today_str = date.today().isoformat()
    return {
        "campaign_name": str(parsed.get("campaign_name") or name).strip()[:160],
        "objective": str(parsed.get("objective") or objective).strip()[:350],
        "product_or_service": product,
        "target_audience": str(parsed.get("target_audience") or audience).strip()[:350],
        "description": strategy[:3000],
        "budget": budget,
        "duration": duration,
        "platform": platform,
        "suggested_platforms": (business or {}).get("platforms") or [platform],
        "start_date": today_str,
        "end_date": (date.today() + timedelta(days=7)).isoformat(),
        "strategy": strategy[:3000],
        "promotional_ideas": _str_list(
            parsed.get("promotional_ideas"),
            ["Feature limited-time offer highlighting top customer benefits"],
        ),
        "suggested_activities": _str_list(
            parsed.get("suggested_activities"),
            [f"Publish consistent {platform} updates throughout {duration}"],
        ),
        "budget_breakdown": breakdown,
        "timeline": timeline,
        "promotional_messages": _str_list(
            parsed.get("promotional_messages"),
            [f"Discover {product}—{objective} with our {duration} campaign!"],
        ),
        "expected_outcomes": _str_list(
            parsed.get("expected_outcomes"),
            ["Estimated steady lift in local awareness and inquiries (not guaranteed)."],
        ),
        "model": model_name,
        "notice": f"Campaign generated with Groq ({model_name}).",
    }
