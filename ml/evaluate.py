"""Evaluate the trained MobileNetV2 model on the held-out test split."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix

from config import ARTIFACTS_DIR, CLASS_INDICES_PATH, MODEL_PATH, WASTE_CLASSES
from train_mobilenetv2 import build_tf_dataset


def evaluate() -> None:
    split_file = ARTIFACTS_DIR / "test_split.json"
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found at {MODEL_PATH}. Run train_mobilenetv2.py first.")
    if not split_file.exists():
        raise FileNotFoundError(f"Test split manifest not found at {split_file}. Run train_mobilenetv2.py first.")

    split_data = json.loads(split_file.read_text(encoding="utf-8"))
    test_paths = [Path(p) for p in split_data["test_paths"]]
    test_labels = np.array(split_data["test_labels"], dtype=np.int32)

    if CLASS_INDICES_PATH.exists():
        idx_map = json.loads(CLASS_INDICES_PATH.read_text(encoding="utf-8"))
        class_names = [idx_map[str(i)] for i in range(len(idx_map))]
    else:
        class_names = WASTE_CLASSES

    model = tf.keras.models.load_model(MODEL_PATH)
    test_ds = build_tf_dataset(test_paths, test_labels, training=False)

    probabilities = model.predict(test_ds, verbose=1)
    y_pred = np.argmax(probabilities, axis=1)

    print("\nClassification Report:")
    print(classification_report(test_labels, y_pred, target_names=class_names, digits=4))

    cm = confusion_matrix(test_labels, y_pred)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Greens",
        xticklabels=class_names,
        yticklabels=class_names,
        ax=ax,
    )
    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("True Label")
    ax.set_title("TrashNet MobileNetV2 Confusion Matrix")
    plt.tight_layout()

    cm_path = ARTIFACTS_DIR / "confusion_matrix.png"
    plt.savefig(cm_path, dpi=150)
    plt.close(fig)
    print(f"Saved confusion matrix plot to: {cm_path}")


if __name__ == "__main__":
    evaluate()
