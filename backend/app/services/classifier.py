"""TensorFlow/Keras MobileNetV2 classifier service."""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import tensorflow as tf
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import decode_predictions

from ..config import get_settings
from ..waste_rules import ALL_CATEGORIES

logger = logging.getLogger(__name__)

# Keyword heuristics used ONLY when DEMO_MODE=true and TrashNet weights are not yet trained.
_IMAGENET_TO_TRASHNET_KEYWORDS: dict[str, tuple[str, ...]] = {
    "cardboard": ("carton", "box", "crate", "cardboard", "corrugated"),
    "glass": ("bottle", "wine", "beer", "jar", "goblet", "glass", "beaker", "pitcher"),
    "metal": ("can", "tin", "kettle", "pot", "pan", "foil", "lighter", "wrench", "screw", "bucket"),
    "paper": ("paper", "book", "envelope", "notebook", "newspaper", "menu", "tissue", "origami"),
    "plastic": ("water_bottle", "jug", "tub", "plastic", "bucket", "cup", "pill_bottle", "syringe"),
}


@dataclass
class PredictionResult:
    category: str
    confidence: float
    probabilities: dict[str, float]
    is_demo: bool


class ModelNotReadyError(RuntimeError):
    """Raised when inference is requested before a model is trained or loaded."""


class WasteClassifierService:
    def __init__(self) -> None:
        self.model: Optional[tf.keras.Model] = None
        self.demo_model: Optional[tf.keras.Model] = None
        self.class_names: list[str] = list(ALL_CATEGORIES)
        self.is_loaded: bool = False
        self.is_demo: bool = False

    def load(self) -> None:
        settings = get_settings()
        model_path = settings.resolved_model_path()
        class_indices_path = settings.resolved_class_indices_path()

        if model_path.exists():
            self.model = tf.keras.models.load_model(model_path)
            self.class_names = self._load_class_names(class_indices_path)
            self.is_loaded = True
            self.is_demo = False
            logger.info("Loaded trained TrashNet MobileNetV2 model from %s", model_path)
            return

        if settings.demo_mode:
            logger.warning(
                "Trained model not found at %s. Loading ImageNet MobileNetV2 in DEMO_MODE.",
                model_path,
            )
            self.demo_model = MobileNetV2(weights="imagenet")
            self.is_loaded = True
            self.is_demo = True
            return

        self.model = None
        self.demo_model = None
        self.is_loaded = False
        self.is_demo = False
        logger.warning(
            "Model file not found at %s. Train the model with ml/train_mobilenetv2.py "
            "or set DEMO_MODE=true for preview mode.",
            model_path,
        )

    @staticmethod
    def _load_class_names(class_indices_path: Path) -> list[str]:
        if not class_indices_path.exists():
            return list(ALL_CATEGORIES)
        raw = json.loads(class_indices_path.read_text(encoding="utf-8"))
        return [raw[str(i)] for i in range(len(raw))]

    def predict(self, preprocessed_tensor: np.ndarray) -> PredictionResult:
        if not self.is_loaded:
            settings = get_settings()
            raise ModelNotReadyError(
                f"Trained model not found at '{settings.resolved_model_path()}'. "
                "Run 'python ml/train_mobilenetv2.py' first, or set DEMO_MODE=true in backend/.env."
            )

        if self.model is not None and not self.is_demo:
            preds = self.model.predict(preprocessed_tensor, verbose=0)[0]
            probs = {
                name: round(float(preds[idx]), 4)
                for idx, name in enumerate(self.class_names)
            }
            best_idx = int(np.argmax(preds))
            return PredictionResult(
                category=self.class_names[best_idx],
                confidence=round(float(preds[best_idx]), 4),
                probabilities=probs,
                is_demo=False,
            )

        return self._predict_demo(preprocessed_tensor)

    def _predict_demo(self, preprocessed_tensor: np.ndarray) -> PredictionResult:
        assert self.demo_model is not None
        raw_preds = self.demo_model.predict(preprocessed_tensor, verbose=0)
        decoded = decode_predictions(raw_preds, top=5)[0]

        scores: dict[str, float] = {cat: 0.02 for cat in ALL_CATEGORIES}
        for _, label, prob in decoded:
            lower_label = label.lower()
            matched = False
            for trashnet_cat, keywords in _IMAGENET_TO_TRASHNET_KEYWORDS.items():
                if any(kw in lower_label for kw in keywords):
                    scores[trashnet_cat] += float(prob)
                    matched = True
            if not matched:
                scores["trash"] += float(prob) * 0.4

        total = sum(scores.values()) or 1.0
        probs = {cat: round(val / total, 4) for cat, val in scores.items()}
        best_cat = max(probs, key=probs.get)

        return PredictionResult(
            category=best_cat,
            confidence=probs[best_cat],
            probabilities=probs,
            is_demo=True,
        )


classifier_service = WasteClassifierService()
