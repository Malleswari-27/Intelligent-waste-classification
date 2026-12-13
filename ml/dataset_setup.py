"""Dataset setup and validation helper for the TrashNet dataset.

Expected directory layout after setup:
    ml/data/trashnet/
        cardboard/
        glass/
        metal/
        paper/
        plastic/
        trash/
"""

import argparse
import shutil
from pathlib import Path

from config import DATA_DIR, WASTE_CLASSES

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def prepare_directories(target_dir: Path) -> None:
    """Create the expected TrashNet class subdirectories if missing."""
    for class_name in WASTE_CLASSES:
        (target_dir / class_name).mkdir(parents=True, exist_ok=True)


def organize_from_source(source_dir: Path, target_dir: Path, copy: bool = True) -> None:
    """Copy or move class folders from an extracted TrashNet archive into target_dir."""
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

    # Handle archives that extract an extra nested directory such as dataset-resized/
    candidate_root = source_dir
    nested = source_dir / "dataset-resized"
    if nested.is_dir():
        candidate_root = nested

    prepare_directories(target_dir)

    for class_name in WASTE_CLASSES:
        src_class_dir = candidate_root / class_name
        dst_class_dir = target_dir / class_name
        if not src_class_dir.is_dir():
            print(f"[WARN] Missing class folder in source: {src_class_dir}")
            continue

        count = 0
        for file_path in src_class_dir.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in IMAGE_EXTENSIONS:
                destination = dst_class_dir / file_path.name
                if copy:
                    shutil.copy2(file_path, destination)
                else:
                    shutil.move(str(file_path), str(destination))
                count += 1
        print(f"[OK] {class_name}: {count} images")


def verify_dataset(target_dir: Path) -> dict[str, int]:
    """Count images per TrashNet class and report readiness."""
    counts: dict[str, int] = {}
    total = 0

    print(f"Checking dataset at: {target_dir}")
    for class_name in WASTE_CLASSES:
        class_dir = target_dir / class_name
        if not class_dir.is_dir():
            counts[class_name] = 0
            print(f"  - {class_name:<10}: MISSING folder")
            continue

        images = [
            p for p in class_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        ]
        counts[class_name] = len(images)
        total += len(images)
        print(f"  - {class_name:<10}: {len(images)} images")

    print(f"Total images found: {total}")
    if total == 0:
        print(
            "\nNo images found. Download TrashNet (dataset-resized) from:\n"
            "  https://github.com/garythung/trashnet (data/dataset-resized.zip)\n"
            "  or Kaggle: 'feyzazkefe/trashnet'\n"
            f"Then place the 6 class folders inside: {target_dir}"
        )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare and verify TrashNet dataset.")
    parser.add_argument(
        "--source",
        type=Path,
        default=None,
        help="Optional path to extracted TrashNet folder (e.g. dataset-resized).",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=DATA_DIR,
        help=f"Target dataset directory (default: {DATA_DIR}).",
    )
    parser.add_argument(
        "--move",
        action="store_true",
        help="Move files instead of copying when --source is provided.",
    )
    args = parser.parse_args()

    prepare_directories(args.target)
    if args.source is not None:
        organize_from_source(args.source, args.target, copy=not args.move)
    verify_dataset(args.target)


if __name__ == "__main__":
    main()
