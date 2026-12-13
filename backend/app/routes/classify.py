"""Image classification endpoint."""

from datetime import datetime, timezone
import logging

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from pymongo.errors import PyMongoError

from ..config import get_settings
from ..database import db_manager
from ..schemas import ClassProbability, ClassificationResponse, ImageMetadata
from ..services.classifier import ModelNotReadyError, classifier_service
from ..services.preprocessing import InvalidImageError, preprocess_image_bytes
from ..waste_rules import get_waste_guidance

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Classification"])

ALLOWED_SOURCES = {"upload", "camera"}


@router.post("/classify", response_model=ClassificationResponse)
async def classify_waste_image(
    image: UploadFile = File(..., description="Waste item image (JPG, PNG, WEBP)"),
    source: str = Form("upload", description="Input source: 'upload' or 'camera'"),
) -> ClassificationResponse:
    settings = get_settings()
    clean_source = source.lower().strip()
    if clean_source not in ALLOWED_SOURCES:
        clean_source = "upload"

    image_bytes = await image.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )

    try:
        preprocessed = preprocess_image_bytes(image_bytes)
    except InvalidImageError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    try:
        prediction = classifier_service.predict(preprocessed.model_input)
    except ModelNotReadyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    guidance = get_waste_guidance(prediction.category)
    created_at = datetime.now(timezone.utc)
    sorted_probs = [
        ClassProbability(category=cat, probability=prob)
        for cat, prob in sorted(
            prediction.probabilities.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]

    record_id: str | None = None
    stored_in_db = False
    collection = db_manager.get_collection()
    if collection is not None:
        doc = {
            "filename": image.filename or "captured-frame.jpg",
            "source": clean_source,
            "category": guidance.category,
            "display_name": guidance.display_name,
            "confidence": prediction.confidence,
            "recyclable": guidance.recyclable,
            "recyclable_status": guidance.recyclable_status,
            "bin_type": guidance.bin_type,
            "all_probabilities": prediction.probabilities,
            "image_metadata": {
                "width": preprocessed.width,
                "height": preprocessed.height,
                "channels": preprocessed.channels,
                "blur_score": preprocessed.blur_score,
            },
            "is_demo": prediction.is_demo,
            "created_at": created_at,
        }
        try:
            insert_result = collection.insert_one(doc)
            record_id = str(insert_result.inserted_id)
            stored_in_db = True
        except PyMongoError as exc:
            logger.warning("Failed to persist classification to MongoDB: %s", exc)

    return ClassificationResponse(
        id=record_id,
        filename=image.filename or "captured-frame.jpg",
        source=clean_source,
        category=guidance.category,
        display_name=guidance.display_name,
        confidence=prediction.confidence,
        recyclable=guidance.recyclable,
        recyclable_status=guidance.recyclable_status,
        bin_type=guidance.bin_type,
        bin_color=guidance.bin_color,
        recommendations=guidance.recommendations,
        avoid=guidance.avoid,
        environmental_note=guidance.environmental_note,
        all_probabilities=sorted_probs,
        image_metadata=ImageMetadata(
            width=preprocessed.width,
            height=preprocessed.height,
            channels=preprocessed.channels,
            blur_score=preprocessed.blur_score,
        ),
        is_demo=prediction.is_demo,
        stored_in_db=stored_in_db,
        created_at=created_at,
    )
