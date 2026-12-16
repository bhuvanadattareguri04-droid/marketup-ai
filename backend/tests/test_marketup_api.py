"""End-to-end tests for MarketUp AI (MongoDB Auth, Seeding, Isolation & Live Groq AI)."""

from __future__ import annotations

import io
import json

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

from backend.config import get_settings
from backend.main import app
from backend.seed import seed_database
from backend.services import ai_service

client = TestClient(app)


def _login(email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_no_demo_and_frontend_pages():
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert "demo_mode_available" not in body

    # Demo endpoints must no longer exist
    assert client.post("/api/auth/demo", json={}).status_code in (404, 405)

    pages = [
        "/",
        "/index.html",
        "/login.html",
        "/register.html",
        "/dashboard.html",
        "/business-profile.html",
        "/content-studio.html",
        "/content-planner.html",
        "/campaign-studio.html",
        "/my-content.html",
        "/css/styles.css",
        "/js/api.js",
        "/assets/logo.svg",
    ]
    for path in pages:
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"


def test_auth_protection_and_validation():
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401

    bad_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Owner",
            "email": "owner@example.com",
            "password": "password123",
            "confirm_password": "different123",
        },
    )
    assert bad_reg.status_code == 422


def test_idempotent_seeding_and_account_isolation():
    settings = get_settings()
    if not settings.is_mongodb_configured:
        pytest.skip("MONGODB_URI is not configured")

    # Run seeding twice to confirm idempotency
    seed_database()
    second = seed_database()
    for acc in second["accounts"]:
        assert acc["user_created"] is False
        assert acc["business_created"] is False
        assert acc["campaigns_inserted"] == 0
        assert acc["contents_inserted"] == 0
        assert acc["plans_inserted"] == 0

    accounts = [
        ("bakery@marketup.test", "Bakery@123", "Sweet Cravings Bakery"),
        ("cafe@marketup.test", "Cafe@123", "Brew & Bean Café"),
        ("restaurant@marketup.test", "Restaurant@123", "Spice Garden Restaurant"),
    ]

    account_headers = {}
    for email, pw, expected_biz in accounts:
        headers = _login(email, pw)
        account_headers[email] = headers

        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["business"]["business_name"] == expected_biz

        camps = client.get("/api/campaigns", headers=headers).json()["campaigns"]
        plans = client.get("/api/planner", headers=headers).json()["plan_items"]
        contents = client.get("/api/content", headers=headers).json()["contents"]
        stats = client.get("/api/dashboard/stats", headers=headers).json()["totals"]

        assert len(camps) >= 3
        assert len(plans) >= 5
        assert len(contents) >= 3
        assert stats["saved_campaigns"] == len(camps)
        assert stats["total_planner_posts"] == len(plans)
        assert stats["generated_content"] == len(contents)

    # Verify wrong password fails
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "bakery@marketup.test", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Cross-account isolation: Bakery cannot edit or delete Café's records
    cafe_content_id = client.get("/api/content", headers=account_headers["cafe@marketup.test"]).json()["contents"][0]["id"]
    cafe_camp_id = client.get("/api/campaigns", headers=account_headers["cafe@marketup.test"]).json()["campaigns"][0]["id"]
    cafe_plan_id = client.get("/api/planner", headers=account_headers["cafe@marketup.test"]).json()["plan_items"][0]["id"]

    bakery_headers = account_headers["bakery@marketup.test"]
    assert client.put(f"/api/content/{cafe_content_id}", json={"title": "Hijack"}, headers=bakery_headers).status_code == 404
    assert client.delete(f"/api/content/{cafe_content_id}", headers=bakery_headers).status_code == 404
    assert client.delete(f"/api/campaigns/{cafe_camp_id}", headers=bakery_headers).status_code == 404
    assert client.delete(f"/api/planner/{cafe_plan_id}", headers=bakery_headers).status_code == 404


def test_groq_error_when_missing_key_and_json_parsing(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(Exception) as exc_info:
        ai_service.generate_marketing_content(
            request_data={
                "platform": "Instagram",
                "content_type": "Caption",
                "product_or_service": "Sourdough Bread",
                "target_audience": "Local foodies",
                "objective": "Drive morning footfall",
                "brand_tone": "Friendly",
            },
            business={"business_name": "Test Bakery"},
        )
    assert "Groq API key is not configured" in str(exc_info.value)

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_mock_key")
    get_settings.cache_clear()

    class MockResp:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "title": "Fresh Morning Sourdough",
                                    "caption": "Warm crusty loaves out of the oven at 8 AM.",
                                    "hashtags": ["#Sourdough", "LocalBakery"],
                                    "call_to_action": "Stop by before noon!",
                                }
                            )
                        }
                    }
                ]
            }

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return MockResp()

    monkeypatch.setattr(ai_service.httpx, "Client", MockClient)
    live_out = ai_service.generate_marketing_content(
        request_data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "Sourdough Bread",
            "target_audience": "Local foodies",
            "objective": "Drive morning footfall",
            "brand_tone": "Friendly",
        },
        business={"business_name": "Test Bakery"},
    )
    assert live_out["is_sample"] is False
    assert live_out["hashtags"] == ["#Sourdough", "#LocalBakery"]
    get_settings.cache_clear()


def test_image_upload_validation_media_ownership_and_safe_cleanup(monkeypatch: pytest.MonkeyPatch):
    settings = get_settings()
    if not settings.is_mongodb_configured:
        pytest.skip("MONGODB_URI is not configured")

    seed_database()
    bakery_headers = _login("bakery@marketup.test", "Bakery@123")
    cafe_headers = _login("cafe@marketup.test", "Cafe@123")

    # 1. Missing image -> 400
    r_missing = client.post(
        "/api/content/generate-with-image",
        data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "Cake",
            "target_audience": "Families",
            "objective": "Promote cake",
            "brand_tone": "Friendly",
        },
        headers=bakery_headers,
    )
    assert r_missing.status_code == 400

    # 2. Unsupported extension -> 400
    r_bad_type = client.post(
        "/api/content/generate-with-image",
        data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "Cake",
            "target_audience": "Families",
            "objective": "Promote cake",
            "brand_tone": "Friendly",
        },
        files={"image": ("bad.txt", b"hello", "text/plain")},
        headers=bakery_headers,
    )
    assert r_bad_type.status_code == 400

    # 3. > 5 MB file -> 413
    oversize_bytes = b"0" * (5 * 1024 * 1024 + 10)
    r_large = client.post(
        "/api/content/generate-with-image",
        data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "Cake",
            "target_audience": "Families",
            "objective": "Promote cake",
            "brand_tone": "Friendly",
        },
        files={"image": ("huge.png", oversize_bytes, "image/png")},
        headers=bakery_headers,
    )
    assert r_large.status_code == 413

    # 4. Corrupted image -> 400
    r_corrupt = client.post(
        "/api/content/generate-with-image",
        data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "Cake",
            "target_audience": "Families",
            "objective": "Promote cake",
            "brand_tone": "Friendly",
        },
        files={"image": ("corrupt.jpg", b"not-valid-jpeg", "image/jpeg")},
        headers=bakery_headers,
    )
    assert r_corrupt.status_code == 400

    # 5. Mock Groq Vision API for deterministic validation of media storage + ref cleanup
    class MockVisionResp:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "image_analysis": "Chocolate celebration cake with warm caramel frosting.",
                                    "title": "Make Every Celebration Sweeter",
                                    "caption": "Celebrate with our freshly baked chocolate cake!",
                                    "hashtags": ["#ChocolateCake", "#SweetCravings"],
                                    "call_to_action": "DM us to order!",
                                }
                            )
                        }
                    }
                ]
            }

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            return MockVisionResp()

    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_mock_key")
    get_settings.cache_clear()
    monkeypatch.setattr(ai_service.httpx, "Client", MockClient)

    img = Image.new("RGB", (200, 200), "#F8F7F2")
    ImageDraw.Draw(img).rectangle([40, 60, 160, 150], fill="#4B2C20")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    r_ok = client.post(
        "/api/content/generate-with-image",
        data={
            "platform": "Instagram",
            "content_type": "Caption",
            "product_or_service": "",
            "target_audience": "Families",
            "objective": "Promote cakes",
            "brand_tone": "Friendly",
        },
        files={"image": ("cake.png", buf.getvalue(), "image/png")},
        headers=bakery_headers,
    )
    assert r_ok.status_code == 200, r_ok.text
    gen = r_ok.json()["generated"]
    media_id = gen["media_id"]

    # Ownership enforcement on /api/media/{media_id}
    assert client.get(f"/api/media/{media_id}").status_code == 401
    assert client.get(f"/api/media/{media_id}", headers=cafe_headers).status_code == 403
    assert client.get(f"/api/media/{media_id}", headers=bakery_headers).status_code == 200

    # Save two contents referencing the same image; deleting one keeps image, deleting both removes file
    base_save = {
        "title": gen["title"],
        "platform": gen["platform"],
        "content_type": gen["content_type"],
        "caption": gen["caption"],
        "hashtags": gen["hashtags"],
        "call_to_action": gen["call_to_action"],
        "media_id": media_id,
        "image_path": gen["image_path"],
        "image_filename": gen["image_filename"],
        "image_content_type": gen["image_content_type"],
        "image_analysis": gen["image_analysis"],
    }
    c1 = client.post("/api/content", json=base_save, headers=bakery_headers).json()["content"]["id"]
    c2 = client.post("/api/content", json={**base_save, "title": "Second Post"}, headers=bakery_headers).json()["content"]["id"]

    assert client.delete(f"/api/content/{c1}", headers=bakery_headers).status_code == 200
    assert client.get(f"/api/media/{media_id}", headers=bakery_headers).status_code == 200

    assert client.delete(f"/api/content/{c2}", headers=bakery_headers).status_code == 200
    assert client.get(f"/api/media/{media_id}", headers=bakery_headers).status_code == 404
    get_settings.cache_clear()
