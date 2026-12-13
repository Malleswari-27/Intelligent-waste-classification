"""Train MobileNetV2 on the TrashNet dataset using TensorFlow/Keras and OpenCV."""

import json
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

from config import (
    ARTIFACTS_DIR,
    BATCH_SIZE,
    CLASS_INDICES_PATH,
    DATA_DIR,
    FINE_TUNE_EPOCHS,
    FINE_TUNE_LEARNING_RATE,
    IMAGE_SIZE,
    INITIAL_EPOCHS,
    INITIAL_LEARNING_RATE,
    MODEL_PATH,
    MODELS_DIR,
    RANDOM_SEED,
    TEST_SPLIT,
    VALIDATION_SPLIT,
    WASTE_CLASSES,
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def load_image_paths_and_labels(data_dir: Path) -> tuple[list[Path], np.ndarray, dict[int, str]]:
    """Collect image paths and integer labels across TrashNet folders."""
    paths: list[Path] = []
    labels: list[int] = []
    idx_to_class: dict[int, str] = {}

    for idx, class_name in enumerate(WASTE_CLASSES):
        idx_to_class[idx] = class_name
        class_dir = data_dir / class_name
        if not class_dir.is_dir():
            raise FileNotFoundError(
                f"Expected class directory '{class_dir}' not found. "
                "Run dataset_setup.py first to prepare TrashNet."
            )

        class_images = sorted(
            p for p in class_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )
        paths.extend(class_images)
        labels.extend([idx] * len(class_images))

    if not paths:
        raise ValueError(f"No images found under {data_dir}. Run dataset_setup.py first.")

    return paths, np.array(labels, dtype=np.int32), idx_to_class


def load_and_preprocess_cv2(path_bytes: bytes) -> np.ndarray:
    """Read image with OpenCV, convert BGR->RGB, resize, and apply MobileNetV2 preprocessing."""
    path_str = path_bytes.decode("utf-8")
    image = cv2.imread(path_str)
    if image is None:
        raise ValueError(f"OpenCV failed to read image: {path_str}")
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
    image = image.astype(np.float32)
    return preprocess_input(image)


def build_tf_dataset(
    paths: list[Path],
    labels: np.ndarray,
    training: bool = False,
) -> tf.data.Dataset:
    """Create a performant tf.data.Dataset backed by OpenCV preprocessing."""
    str_paths = [str(p) for p in paths]
    ds = tf.data.Dataset.from_tensor_slices((str_paths, labels))

    if training:
        ds = ds.shuffle(buffer_size=len(str_paths), seed=RANDOM_SEED, reshuffle_each_iteration=True)

    def _map_fn(path_tensor: tf.Tensor, label_tensor: tf.Tensor):
        img = tf.numpy_function(load_and_preprocess_cv2, [path_tensor], tf.float32)
        img.set_shape((*IMAGE_SIZE, 3))
        return img, label_tensor

    ds = ds.map(_map_fn, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    return ds


def build_mobilenetv2_model(num_classes: int) -> tuple[tf.keras.Model, tf.keras.Model]:
    """Construct MobileNetV2 transfer learning classifier with data augmentation."""
    data_augmentation = models.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.15),
            layers.RandomZoom(0.15),
            layers.RandomContrast(0.1),
        ],
        name="augmentation",
    )

    base_model = MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = layers.Input(shape=(*IMAGE_SIZE, 3), name="image_input")
    x = data_augmentation(inputs)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.2)(x)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(x)

    model = models.Model(inputs=inputs, outputs=outputs, name="waste_mobilenetv2")
    return model, base_model


def plot_training_history(history_stage1, history_stage2, output_path: Path) -> None:
    """Save accuracy and loss curves across transfer-learning and fine-tuning stages."""
    acc = history_stage1.history["accuracy"] + history_stage2.history["accuracy"]
    val_acc = history_stage1.history["val_accuracy"] + history_stage2.history["val_accuracy"]
    loss = history_stage1.history["loss"] + history_stage2.history["loss"]
    val_loss = history_stage1.history["val_loss"] + history_stage2.history["val_loss"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
    ax1.plot(acc, label="Train Accuracy")
    ax1.plot(val_acc, label="Val Accuracy")
    ax1.axvline(x=len(history_stage1.history["accuracy"]) - 1, color="gray", linestyle="--", label="Fine-tune Start")
    ax1.set_title("Model Accuracy")
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Accuracy")
    ax1.legend()

    ax2.plot(loss, label="Train Loss")
    ax2.plot(val_loss, label="Val Loss")
    ax2.axvline(x=len(history_stage1.history["loss"]) - 1, color="gray", linestyle="--", label="Fine-tune Start")
    ax2.set_title("Model Loss")
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Loss")
    ax2.legend()

    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150)
    plt.close(fig)


def train() -> None:
    tf.keras.utils.set_random_seed(RANDOM_SEED)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    paths, labels, idx_to_class = load_image_paths_and_labels(DATA_DIR)
    print(f"Loaded {len(paths)} total images across {len(idx_to_class)} classes.")

    # Stratified split: train / val / test
    train_paths, temp_paths, train_labels, temp_labels = train_test_split(
        paths,
        labels,
        test_size=VALIDATION_SPLIT + TEST_SPLIT,
        stratify=labels,
        random_state=RANDOM_SEED,
    )
    relative_test_size = TEST_SPLIT / (VALIDATION_SPLIT + TEST_SPLIT)
    val_paths, test_paths, val_labels, test_labels = train_test_split(
        temp_paths,
        temp_labels,
        test_size=relative_test_size,
        stratify=temp_labels,
        random_state=RANDOM_SEED,
    )

    print(f"Splits -> Train: {len(train_paths)}, Val: {len(val_paths)}, Test: {len(test_paths)}")

    # Save test split manifest for evaluate.py
    split_manifest = {
        "test_paths": [str(p) for p in test_paths],
        "test_labels": test_labels.tolist(),
    }
    (ARTIFACTS_DIR / "test_split.json").write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")

    train_ds = build_tf_dataset(train_paths, train_labels, training=True)
    val_ds = build_tf_dataset(val_paths, val_labels, training=False)
    test_ds = build_tf_dataset(test_paths, test_labels, training=False)

    class_weights_arr = compute_class_weight(
        class_weight="balanced",
        classes=np.unique(train_labels),
        y=train_labels,
    )
    class_weight = {int(i): float(w) for i, w in enumerate(class_weights_arr)}

    model, base_model = build_mobilenetv2_model(num_classes=len(idx_to_class))

    # Stage 1: Train classification head with frozen MobileNetV2 backbone
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=INITIAL_LEARNING_RATE),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(MODEL_PATH),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.3,
            patience=3,
            min_lr=1e-6,
        ),
    ]

    print("\n--- Stage 1: Training Classification Head ---")
    history_stage1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=INITIAL_EPOCHS,
        class_weight=class_weight,
        callbacks=callbacks,
    )

    # Stage 2: Unfreeze top MobileNetV2 layers for fine-tuning
    base_model.trainable = True
    fine_tune_at = 100
    for layer in base_model.layers[:fine_tune_at]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=FINE_TUNE_LEARNING_RATE),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )

    print("\n--- Stage 2: Fine-Tuning Top MobileNetV2 Layers ---")
    history_stage2 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=FINE_TUNE_EPOCHS,
        class_weight=class_weight,
        callbacks=callbacks,
    )

    # Load best checkpoint and evaluate on held-out test set
    best_model = tf.keras.models.load_model(MODEL_PATH)
    test_loss, test_acc = best_model.evaluate(test_ds, verbose=1)
    print(f"\nTest Loss: {test_loss:.4f} | Test Accuracy: {test_acc:.4%}")

    # Save class index mapping for FastAPI inference
    CLASS_INDICES_PATH.write_text(
        json.dumps({str(k): v for k, v in idx_to_class.items()}, indent=2),
        encoding="utf-8",
    )
    plot_training_history(history_stage1, history_stage2, ARTIFACTS_DIR / "training_curves.png")
    print(f"Saved trained model to: {MODEL_PATH}")
    print(f"Saved class mapping to: {CLASS_INDICES_PATH}")


if __name__ == "__main__":
    train()
