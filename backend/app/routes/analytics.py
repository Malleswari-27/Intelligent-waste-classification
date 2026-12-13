"""Waste statistics, category-wise analytics, and classification history endpoints."""

from typing import Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query, status
from pymongo import DESCENDING

from ..database import db_manager
from ..schemas import (
    AnalyticsResponse,
    CategoryStat,
    DailyTrendPoint,
    HistoryItem,
    HistoryResponse,
)
from ..waste_rules import ALL_CATEGORIES, get_waste_guidance

router = APIRouter(prefix="/api", tags=["Analytics & History"])


def _require_collection():
    collection = db_manager.get_collection()
    if collection is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB is unavailable. Ensure MongoDB is running and MONGODB_URI is configured.",
        )
    return collection


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_waste_analytics() -> AnalyticsResponse:
    collection = _require_collection()

    summary_pipeline = [
        {
            "$group": {
                "_id": None,
                "total": {"$sum": 1},
                "recyclable_count": {
                    "$sum": {"$cond": [{"$eq": ["$recyclable", True]}, 1, 0]}
                },
                "avg_confidence": {"$avg": "$confidence"},
            }
        }
    ]
    summary_docs = list(collection.aggregate(summary_pipeline))
    if not summary_docs:
        empty_categories = [
            CategoryStat(
                category=cat,
                display_name=get_waste_guidance(cat).display_name,
                count=0,
                percentage=0.0,
                recyclable=get_waste_guidance(cat).recyclable,
                avg_confidence=0.0,
            )
            for cat in ALL_CATEGORIES
        ]
        return AnalyticsResponse(
            total_classifications=0,
            recyclable_count=0,
            non_recyclable_count=0,
            recyclable_rate=0.0,
            average_confidence=0.0,
            category_breakdown=empty_categories,
            source_breakdown={"upload": 0, "camera": 0},
            daily_trend=[],
        )

    summary = summary_docs[0]
    total = int(summary["total"])
    recyclable_count = int(summary["recyclable_count"])
    non_recyclable_count = total - recyclable_count
    recyclable_rate = round((recyclable_count / total) * 100, 2) if total else 0.0
    avg_confidence = round(float(summary.get("avg_confidence") or 0.0), 4)

    category_pipeline = [
        {
            "$group": {
                "_id": "$category",
                "count": {"$sum": 1},
                "avg_confidence": {"$avg": "$confidence"},
            }
        }
    ]
    cat_map = {
        doc["_id"]: doc
        for doc in collection.aggregate(category_pipeline)
        if doc.get("_id")
    }

    category_breakdown: list[CategoryStat] = []
    for cat in ALL_CATEGORIES:
        guidance = get_waste_guidance(cat)
        stat = cat_map.get(cat)
        count = int(stat["count"]) if stat else 0
        pct = round((count / total) * 100, 2) if total else 0.0
        cat_avg_conf = round(float(stat["avg_confidence"]), 4) if stat else 0.0
        category_breakdown.append(
            CategoryStat(
                category=cat,
                display_name=guidance.display_name,
                count=count,
                percentage=pct,
                recyclable=guidance.recyclable,
                avg_confidence=cat_avg_conf,
            )
        )

    source_pipeline = [
        {"$group": {"_id": "$source", "count": {"$sum": 1}}}
    ]
    source_breakdown = {"upload": 0, "camera": 0}
    for doc in collection.aggregate(source_pipeline):
        key = doc.get("_id")
        if key in source_breakdown:
            source_breakdown[key] = int(doc["count"])

    daily_pipeline = [
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}
                },
                "total": {"$sum": 1},
                "recyclable": {
                    "$sum": {"$cond": [{"$eq": ["$recyclable", True]}, 1, 0]}
                },
            }
        },
        {"$sort": {"_id": 1}},
        {"$limit": 14},
    ]
    daily_trend = [
        DailyTrendPoint(
            date=doc["_id"],
            total=int(doc["total"]),
            recyclable=int(doc["recyclable"]),
            non_recyclable=int(doc["total"]) - int(doc["recyclable"]),
        )
        for doc in collection.aggregate(daily_pipeline)
    ]

    return AnalyticsResponse(
        total_classifications=total,
        recyclable_count=recyclable_count,
        non_recyclable_count=non_recyclable_count,
        recyclable_rate=recyclable_rate,
        average_confidence=avg_confidence,
        category_breakdown=category_breakdown,
        source_breakdown=source_breakdown,
        daily_trend=daily_trend,
    )


@router.get("/history", response_model=HistoryResponse)
async def get_classification_history(
    category: Optional[str] = Query(default=None),
    recyclable: Optional[bool] = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
) -> HistoryResponse:
    collection = _require_collection()

    query_filter: dict = {}
    if category and category.lower() != "all":
        query_filter["category"] = category.lower()
    if recyclable is not None:
        query_filter["recyclable"] = recyclable

    total = collection.count_documents(query_filter)
    cursor = collection.find(query_filter).sort("created_at", DESCENDING).limit(limit)

    items = [
        HistoryItem(
            id=str(doc["_id"]),
            filename=doc.get("filename", "image.jpg"),
            source=doc.get("source", "upload"),
            category=doc["category"],
            display_name=doc.get("display_name", doc["category"].title()),
            confidence=float(doc["confidence"]),
            recyclable=bool(doc["recyclable"]),
            recyclable_status=doc.get(
                "recyclable_status",
                "Recyclable" if doc["recyclable"] else "Non-Recyclable",
            ),
            bin_type=doc.get("bin_type", ""),
            is_demo=bool(doc.get("is_demo", False)),
            created_at=doc["created_at"],
        )
        for doc in cursor
    ]

    return HistoryResponse(items=items, total=total)


@router.delete("/history/{record_id}", status_code=status.HTTP_200_OK)
async def delete_history_item(record_id: str) -> dict[str, str]:
    collection = _require_collection()
    try:
        object_id = ObjectId(record_id)
    except InvalidId as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid record ID.") from exc

    result = collection.delete_one({"_id": object_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Record not found.")
    return {"status": "deleted", "id": record_id}
