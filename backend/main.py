"""MarketUp AI FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.database import check_mongo_health, close_mongo_client
from backend.routes import auth, business, campaigns, content, dashboard, media, planner

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    close_mongo_client()


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="AI-powered marketing assistant for small businesses, local shops, startups, and entrepreneurs.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(business.router)
app.include_router(content.router)
app.include_router(media.router)
app.include_router(planner.router)
app.include_router(campaigns.router)
app.include_router(dashboard.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict:
    mongo_configured, mongo_connected, mongo_error = check_mongo_health()
    return {
        "status": "ok",
        "app": settings.app_name,
        "mongodb_configured": mongo_configured,
        "mongodb_connected": mongo_connected,
        "mongodb_detail": mongo_error,
        "groq_configured": settings.is_groq_configured,
        "groq_model": settings.groq_model,
        "groq_vision_model": settings.groq_vision_model,
    }


if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/{page_name}.html", include_in_schema=False)
    def serve_html_page(page_name: str) -> FileResponse:
        candidate = (FRONTEND_DIR / f"{page_name}.html").resolve()
        if candidate.parent == FRONTEND_DIR.resolve() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIR / "index.html")
