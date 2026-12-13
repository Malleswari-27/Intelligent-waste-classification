"""OpenCV image decoding and preprocessing for MobileNetV2 inference."""

from dataclasses import dataclass

import cv2
import numpy as np
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

TARGET_SIZE = (224, 224)


@dataclass
class PreprocessedImage:
    model_input: np.ndarray
    width: int
    height: int
    channels: int
    blur_score: float


class InvalidImageError(ValueError):
    """Raised when uploaded bytes cannot be decoded as a valid image."""


def preprocess_image_bytes(image_bytes: bytes) -> PreprocessedImage:
    """Decode raw bytes using OpenCV, extract metadata, and prepare MobileNetV2 tensor."""
    if not image_bytes:
        raise InvalidImageError("Uploaded file is empty.")

    np_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    bgr_image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)
    if bgr_image is None:
        raise InvalidImageError("Unable to decode image. Upload a valid JPG, PNG, or WEBP file.")

    height, width, channels = bgr_image.shape
    if height < 16 or width < 16:
        raise InvalidImageError("Image resolution is too small (minimum 16x16 pixels).")

    # Measure image sharpness via Laplacian variance (useful diagnostic for camera captures)
    gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
    blur_score = float(round(cv2.Laplacian(gray, cv2.CV_64F).var(), 2))

    # Convert BGR -> RGB, resize to MobileNetV2 input dimensions, and normalize to [-1, 1]
    rgb_image = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb_image, TARGET_SIZE, interpolation=cv2.INTER_AREA)
    tensor = resized.astype(np.float32)
    tensor = preprocess_input(tensor)
    batched = np.expand_dims(tensor, axis=0)

    return PreprocessedImage(
        model_input=batched,
        width=int(width),
        height=int(height),
        channels=int(channels),
        blur_score=blur_score,
    )
