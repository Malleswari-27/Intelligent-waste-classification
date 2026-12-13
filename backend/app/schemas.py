"""Pydantic schemas for FastAPI endpoints."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ClassProbability(BaseModel):
    category: str
    probability: float


class ImageMetadata(BaseModel):
    width: int
    height: int
    channels: int
    blur_score: float


class ClassificationResponse(BaseModel):
    id: Optional[str] = None
    filename: str
    source: str
    category: str
    display_name: str
    confidence: float
    recyclable: bool
    recyclable_status: str
    bin_type: str
    bin_color: str
    recommendations: list[str]
    avoid: str
    environmental_note: str
    all_probabilities: list[ClassProbability]
    image_metadata: ImageMetadata
    is_demo: bool = False
    stored_in_db: bool = True
    created_at: datetime


class CategoryStat(BaseModel):
    category: str
    display_name: str
    count: int
    percentage: float
    recyclable: bool
    avg_confidence: float


class DailyTrendPoint(BaseModel):
    date: str
    total: int
    recyclable: int
    non_recyclable: int


class AnalyticsResponse(BaseModel):
    total_classifications: int
    recyclable_count: int
    non_recyclable_count: int
    recyclable_rate: float
    average_confidence: float
    category_breakdown: list[CategoryStat]
    source_breakdown: dict[str, int]
    daily_trend: list[DailyTrendPoint]


class HistoryItem(BaseModel):
    id: str
    filename: str
    source: str
    category: str
    display_name: str
    confidence: float
    recyclable: bool
    recyclable_status: str
    bin_type: str
    is_demo: bool = False
    created_at: datetime


class HistoryResponse(BaseModel):
    items: list[HistoryItem] = Field(default_factory=list)
    total: int


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    demo_mode: bool
    model_path: str
    mongodb_connected: bool
    mongodb_error: Optional[str] = None
