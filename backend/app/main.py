"""FastAPI application entrypoint for the Intelligent Waste Classification System."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import db_manager
from .routes import analytics, classify
from .schemas import HealthResponse
from .services.classifier import classifier_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    db_manager.connect()
    classifier_service.load()
    yield
    db_manager.close()


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Deep-learning waste classification API powered by MobileNetV2, OpenCV, and MongoDB.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(classify.router)
app.include_router(analytics.router)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model_loaded=classifier_service.is_loaded,
        demo_mode=classifier_service.is_demo,
        model_path=str(settings.resolved_model_path()),
        mongodb_connected=db_manager.connected,
        mongodb_error=db_manager.last_error,
    )
