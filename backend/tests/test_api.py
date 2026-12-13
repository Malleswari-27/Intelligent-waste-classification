"""Tests for FastAPI waste classification and analytics endpoints."""

from datetime import datetime, timezone
from io import BytesIO

import cv2
import numpy as np
from bson import ObjectId
from fastapi.testclient import TestClient

from app.main import app
from app.routes import analytics as analytics_route
from app.routes import classify as classify_route
from app.services.classifier import PredictionResult
from app.services.preprocessing import preprocess_image_bytes
from app.waste_rules import get_waste_guidance


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeCursor:
    def __init__(self, docs):
        self.docs = list(docs)

    def sort(self, field, direction):
        reverse = direction == -1
        self.docs.sort(key=lambda d: d[field], reverse=reverse)
        return self

    def limit(self, n):
        self.docs = self.docs[:n]
        return self

    def __iter__(self):
        return iter(self.docs)


class FakeCollection:
    def __init__(self):
        self.docs = []

    def insert_one(self, doc):
        stored = dict(doc)
        stored["_id"] = ObjectId()
        self.docs.append(stored)
        return FakeInsertResult(stored["_id"])

    def count_documents(self, query_filter):
        return len(self._filter(query_filter))

    def find(self, query_filter):
        return FakeCursor(self._filter(query_filter))

    def delete_one(self, query):
        target_id = query.get("_id")
        for idx, doc in enumerate(self.docs):
            if doc["_id"] == target_id:
                self.docs.pop(idx)
                return type("DeleteResult", (), {"deleted_count": 1})()
        return type("DeleteResult", (), {"deleted_count": 0})()

    def aggregate(self, pipeline):
        if not self.docs:
            return []
        group_stage = pipeline[0]["$group"]
        if group_stage["_id"] is None:
            total = len(self.docs)
            recyclable = sum(1 for d in self.docs if d["recyclable"])
            avg_conf = sum(d["confidence"] for d in self.docs) / total
            return [{"_id": None, "total": total, "recyclable_count": recyclable, "avg_confidence": avg_conf}]
        if group_stage["_id"] == "$category":
            grouped = {}
            for d in self.docs:
                grouped.setdefault(d["category"], []).append(d["confidence"])
            return [
                {"_id": k, "count": len(v), "avg_confidence": sum(v) / len(v)}
                for k, v in grouped.items()
            ]
        if group_stage["_id"] == "$source":
            grouped = {}
            for d in self.docs:
                grouped[d["source"]] = grouped.get(d["source"], 0) + 1
            return [{"_id": k, "count": v} for k, v in grouped.items()]
        # daily_trend
        grouped = {}
        for d in self.docs:
            day = d["created_at"].strftime("%Y-%m-%d")
            entry = grouped.setdefault(day, {"_id": day, "total": 0, "recyclable": 0})
            entry["total"] += 1
            if d["recyclable"]:
                entry["recyclable"] += 1
        return list(grouped.values())

    def _filter(self, query_filter):
        results = self.docs
        if "category" in query_filter:
            results = [d for d in results if d["category"] == query_filter["category"]]
        if "recyclable" in query_filter:
            results = [d for d in results if d["recyclable"] == query_filter["recyclable"]]
        return results


def _make_sample_png_bytes() -> bytes:
    img = np.full((120, 120, 3), 180, dtype=np.uint8)
    ok, encoded = cv2.imencode(".png", img)
    assert ok
    return encoded.tobytes()


def test_waste_rules():
    plastic = get_waste_guidance("plastic")
    trash = get_waste_guidance("trash")
    assert plastic.recyclable is True
    assert trash.recyclable is False


def test_opencv_preprocessing():
    raw = _make_sample_png_bytes()
    processed = preprocess_image_bytes(raw)
    assert processed.model_input.shape == (1, 224, 224, 3)
    assert processed.width == 120
    assert processed.height == 120


def test_classify_and_analytics_flow(monkeypatch):
    fake_collection = FakeCollection()

    monkeypatch.setattr(classify_route.db_manager, "get_collection", lambda: fake_collection)
    monkeypatch.setattr(analytics_route.db_manager, "get_collection", lambda: fake_collection)
    monkeypatch.setattr(
        classify_route.classifier_service,
        "predict",
        lambda _tensor: PredictionResult(
            category="plastic",
            confidence=0.94,
            probabilities={
                "plastic": 0.94,
                "glass": 0.03,
                "metal": 0.01,
                "paper": 0.01,
                "cardboard": 0.005,
                "trash": 0.005,
            },
            is_demo=False,
        ),
    )

    client = TestClient(app)
    img_bytes = _make_sample_png_bytes()

    resp = client.post(
        "/api/classify",
        files={"image": ("bottle.png", BytesIO(img_bytes), "image/png")},
        data={"source": "upload"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["category"] == "plastic"
    assert body["recyclable"] is True
    assert body["stored_in_db"] is True
    assert len(body["recommendations"]) >= 1

    analytics_resp = client.get("/api/analytics")
    assert analytics_resp.status_code == 200
    stats = analytics_resp.json()
    assert stats["total_classifications"] == 1
    assert stats["recyclable_count"] == 1
    assert stats["recyclable_rate"] == 100.0

    history_resp = client.get("/api/history")
    assert history_resp.status_code == 200
    assert history_resp.json()["total"] == 1
