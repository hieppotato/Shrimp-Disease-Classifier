"""Reproducible audit and leakage-safe manifest builder for the shrimp dataset.

Runtime dependencies: Python 3.9+ and Pillow.  The implementation intentionally
does not require pandas, scikit-learn, TensorFlow, or a GPU.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from PIL import Image


SEED = 42
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
DEFAULT_ORIGINAL_ROOT = Path("ShrimpImages") / "ShrimpImages"
DEFAULT_AUGMENTED_ROOT = Path("Augmented_shrimp")
DEFAULT_OUTPUT_DIR = Path("artifacts") / "data"
SPLIT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
AUGMENT_PREFIX_RE = re.compile(r"^aug_\d+_(.+)$", flags=re.IGNORECASE)
VIEW_SUFFIX_RE = re.compile(r"^(.+)-img-\d+$", flags=re.IGNORECASE)


@dataclass
class UnionFind:
    parent: dict[str, str]

    def find(self, item: str) -> str:
        self.parent.setdefault(item, item)
        if self.parent[item] != item:
            self.parent[item] = self.find(self.parent[item])
        return self.parent[item]

    def union(self, left: str, right: str) -> None:
        left_root, right_root = self.find(left), self.find(right)
        if left_root != right_root:
            # Lexicographic rooting makes canonical IDs independent of scan order.
            keep, merge = sorted((left_root, right_root))
            self.parent[merge] = keep


def relative_posix(path: Path, project_root: Path) -> str:
    return path.resolve().relative_to(project_root.resolve()).as_posix()


def parse_identity(path: Path, source: str) -> tuple[str, str]:
    """Return (semantic_group_id, original_image_stem).

    Examples:
      BG-1-img-2.jpg -> BG/BG-1, BG-1-img-2
      aug_120_BG-1-img-2.jpg -> BG/BG-1, BG-1-img-2

    Removing the view suffix deliberately keeps img-1/2/3 together.  Removing
    the augmentation prefix attaches every aug_* derivative to that same group.
    """
    stem = path.stem
    if source == "augmented":
        match = AUGMENT_PREFIX_RE.match(stem)
        if match:
            stem = match.group(1)
    original_image_stem = stem
    view_match = VIEW_SUFFIX_RE.match(stem)
    subject_stem = view_match.group(1) if view_match else stem
    label = path.parent.name
    return f"{label}/{subject_stem}", original_image_stem


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_image(path: Path) -> dict[str, object]:
    result: dict[str, object] = {
        "is_valid": False,
        "error": "",
        "width": "",
        "height": "",
        "channels": "",
        "mode": "",
        "format": "",
    }
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
            result.update(
                is_valid=True,
                width=image.width,
                height=image.height,
                channels=len(image.getbands()),
                mode=image.mode,
                format=image.format or "",
            )
    except Exception as exc:  # Pillow uses several exception types for bad files.
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def inventory_root(root: Path, source: str, project_root: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    if not root.is_dir():
        raise FileNotFoundError(f"Dataset root not found: {root}")
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix().casefold()):
        if not path.is_file() or path.suffix.casefold() not in IMAGE_EXTENSIONS:
            continue
        semantic_group_id, original_image_stem = parse_identity(path, source)
        image_info = inspect_image(path)
        row: dict[str, object] = {
            "path": relative_posix(path, project_root),
            "label": path.parent.name,
            "source": source,
            "is_augmented": source == "augmented",
            "extension": path.suffix.casefold(),
            "file_size_bytes": path.stat().st_size,
            "semantic_group_id": semantic_group_id,
            "original_image_stem": original_image_stem,
            "sha256": sha256_file(path),
            **image_info,
        }
        rows.append(row)
    return rows


def assign_canonical_groups(rows: list[dict[str, object]]) -> None:
    """Merge semantic groups linked by exact content hashes."""
    union_find = UnionFind(parent={})
    first_group_by_hash: dict[str, str] = {}
    for row in rows:
        semantic_group = str(row["semantic_group_id"])
        union_find.find(semantic_group)
        if not row["is_valid"]:
            continue
        digest = str(row["sha256"])
        if digest in first_group_by_hash:
            union_find.union(semantic_group, first_group_by_hash[digest])
        else:
            first_group_by_hash[digest] = semantic_group
    for row in rows:
        row["group_id"] = union_find.find(str(row["semantic_group_id"]))


def allocate_counts(total: int) -> dict[str, int]:
    """Largest-remainder allocation for a 70/15/15 group split."""
    raw = {name: total * ratio for name, ratio in SPLIT_RATIOS.items()}
    counts = {name: int(value) for name, value in raw.items()}
    remaining = total - sum(counts.values())
    order = sorted(raw, key=lambda name: (-(raw[name] - counts[name]), name))
    for name in order[:remaining]:
        counts[name] += 1
    if total >= 3:
        for holdout in ("validation", "test"):
            if counts[holdout] == 0:
                counts[holdout] = 1
                counts["train"] -= 1
    return counts


def stratified_group_split(
    group_labels: dict[str, str], seed: int = SEED
) -> dict[str, str]:
    by_label: dict[str, list[str]] = defaultdict(list)
    for group_id, label in group_labels.items():
        by_label[label].append(group_id)
    assignments: dict[str, str] = {}
    for class_offset, label in enumerate(sorted(by_label)):
        groups = sorted(by_label[label])
        random.Random(seed + class_offset).shuffle(groups)
        counts = allocate_counts(len(groups))
        train_end = counts["train"]
        validation_end = train_end + counts["validation"]
        for group_id in groups[:train_end]:
            assignments[group_id] = "train"
        for group_id in groups[train_end:validation_end]:
            assignments[group_id] = "validation"
        for group_id in groups[validation_end:]:
            assignments[group_id] = "test"
    return assignments


def write_csv(path: Path, rows: Iterable[dict[str, object]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def assert_no_leakage(manifest: list[dict[str, object]]) -> dict[str, object]:
    group_splits: dict[str, set[str]] = defaultdict(set)
    hash_splits: dict[str, set[str]] = defaultdict(set)
    for row in manifest:
        group_splits[str(row["group_id"])].add(str(row["split"]))
        hash_splits[str(row["sha256"])].add(str(row["split"]))
        assert bool(row["is_valid"]), f"Invalid image in manifest: {row['path']}"
        assert not Path(str(row["path"])).is_absolute(), "Manifest paths must be relative"
        if row["split"] in {"validation", "test"}:
            assert not bool(row["is_augmented"]), (
                f"Augmented image leaked into {row['split']}: {row['path']}"
            )
    leaking_groups = {key: value for key, value in group_splits.items() if len(value) != 1}
    leaking_hashes = {key: value for key, value in hash_splits.items() if len(value) != 1}
    assert not leaking_groups, f"Groups span splits: {leaking_groups}"
    assert not leaking_hashes, f"Exact hashes span splits: {leaking_hashes}"
    assert any(bool(row["is_augmented"]) for row in manifest if row["split"] == "train"), (
        "Expected at least one augmented image in train"
    )
    labels = {str(row["label"]) for row in manifest}
    for split in SPLIT_RATIOS:
        split_labels = {str(row["label"]) for row in manifest if row["split"] == split}
        assert split_labels == labels, f"Missing classes in {split}: {labels - split_labels}"
    return {
        "passed": True,
        "checks": {
            "one_split_per_group": True,
            "one_split_per_sha256": True,
            "validation_test_original_only": True,
            "train_contains_augmented": True,
            "all_images_valid": True,
            "all_paths_relative": True,
            "all_classes_present_in_each_split": True,
        },
    }


def summarize(
    inventory: list[dict[str, object]],
    manifest: list[dict[str, object]],
    excluded: list[dict[str, object]],
    group_assignments: dict[str, str],
) -> dict[str, object]:
    valid_rows = [row for row in inventory if row["is_valid"]]
    duplicate_hashes = Counter(str(row["sha256"]) for row in valid_rows)
    duplicate_sets = {digest: count for digest, count in duplicate_hashes.items() if count > 1}
    dimensions = Counter(
        f"{row['width']}x{row['height']}x{row['channels']}" for row in valid_rows
    )
    split_sample_counts = Counter(str(row["split"]) for row in manifest)
    split_original_counts = Counter(
        str(row["split"]) for row in manifest if not bool(row["is_augmented"])
    )
    split_augmented_counts = Counter(
        str(row["split"]) for row in manifest if bool(row["is_augmented"])
    )
    split_group_counts = Counter(group_assignments.values())
    source_class_counts: dict[str, dict[str, int]] = {}
    for source in ("original", "augmented"):
        source_class_counts[source] = dict(
            sorted(Counter(str(row["label"]) for row in inventory if row["source"] == source).items())
        )
    by_split_class: dict[str, dict[str, int]] = {}
    groups_by_split_class: dict[str, dict[str, int]] = {}
    for split in SPLIT_RATIOS:
        by_split_class[split] = dict(
            sorted(Counter(str(row["label"]) for row in manifest if row["split"] == split).items())
        )
        unique_group_labels = {
            (str(row["group_id"]), str(row["label"]))
            for row in manifest
            if row["split"] == split
        }
        groups_by_split_class[split] = dict(
            sorted(Counter(label for _, label in unique_group_labels).items())
        )
    total_groups = sum(split_group_counts.values())
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "split_ratios": SPLIT_RATIOS,
        "inventory": {
            "total": len(inventory),
            "valid": len(valid_rows),
            "corrupt": len(inventory) - len(valid_rows),
            "by_source": dict(sorted(Counter(str(row["source"]) for row in inventory).items())),
            "by_class": dict(sorted(Counter(str(row["label"]) for row in inventory).items())),
            "by_source_and_class": source_class_counts,
            "by_extension": dict(sorted(Counter(str(row["extension"]) for row in inventory).items())),
            "dimensions": dict(sorted(dimensions.items(), key=lambda item: (-item[1], item[0]))),
            "exact_duplicate_hash_sets": len(duplicate_sets),
            "files_in_exact_duplicate_sets": sum(duplicate_sets.values()),
        },
        "manifest": {
            "total_samples": len(manifest),
            "samples_by_split": dict(sorted(split_sample_counts.items())),
            "originals_by_split": dict(sorted(split_original_counts.items())),
            "augmented_by_split": dict(sorted(split_augmented_counts.items())),
            "groups_by_split": dict(sorted(split_group_counts.items())),
            "actual_group_ratios": {
                split: round(split_group_counts[split] / total_groups, 6) for split in SPLIT_RATIOS
            },
            "samples_by_split_and_class": by_split_class,
            "groups_by_split_and_class": groups_by_split_class,
        },
        "excluded": {
            "total": len(excluded),
            "by_reason": dict(sorted(Counter(str(row["reason"]) for row in excluded).items())),
        },
    }


def build_pipeline(
    project_root: Path,
    original_root: Path,
    augmented_root: Path,
    output_dir: Path,
) -> dict[str, object]:
    original_root = project_root / original_root
    augmented_root = project_root / augmented_root
    output_dir = project_root / output_dir
    inventory = inventory_root(original_root, "original", project_root)
    inventory.extend(inventory_root(augmented_root, "augmented", project_root))
    assign_canonical_groups(inventory)

    valid_originals = [
        row for row in inventory if row["is_valid"] and not bool(row["is_augmented"])
    ]
    labels_by_group: dict[str, set[str]] = defaultdict(set)
    for row in valid_originals:
        labels_by_group[str(row["group_id"])].add(str(row["label"]))
    conflicted_groups = {group for group, labels in labels_by_group.items() if len(labels) != 1}
    group_labels = {
        group: next(iter(labels))
        for group, labels in labels_by_group.items()
        if group not in conflicted_groups
    }
    assignments = stratified_group_split(group_labels)
    class_names = sorted({str(row["label"]) for row in valid_originals})
    class_to_index = {label: index for index, label in enumerate(class_names)}

    manifest: list[dict[str, object]] = []
    excluded: list[dict[str, object]] = []
    for row in inventory:
        group_id = str(row["group_id"])
        reason = ""
        if not row["is_valid"]:
            reason = "corrupt_or_unreadable"
        elif group_id in conflicted_groups:
            reason = "cross_label_duplicate_group"
        elif group_id not in assignments:
            reason = "orphan_augmented_without_original"
        elif bool(row["is_augmented"]) and assignments[group_id] != "train":
            reason = "augmented_for_holdout_group"
        if reason:
            excluded.append({**row, "reason": reason})
            continue
        manifest.append(
            {
                **row,
                "class_index": class_to_index[str(row["label"])],
                "split": assignments[group_id],
            }
        )

    manifest.sort(key=lambda row: (str(row["split"]), str(row["label"]), str(row["path"])))
    excluded.sort(key=lambda row: (str(row["reason"]), str(row["path"])))
    checks = assert_no_leakage(manifest)
    stats = summarize(inventory, manifest, excluded, assignments)

    inventory_fields = [
        "path", "label", "source", "is_augmented", "extension", "file_size_bytes",
        "semantic_group_id", "group_id", "original_image_stem", "sha256", "is_valid",
        "error", "width", "height", "channels", "mode", "format",
    ]
    manifest_fields = [
        "path", "label", "class_index", "split", "group_id", "semantic_group_id",
        "source", "is_augmented", "original_image_stem", "sha256", "file_size_bytes",
        "width", "height", "channels", "mode", "format", "is_valid",
    ]
    write_csv(output_dir / "inventory.csv", inventory, inventory_fields)
    write_csv(output_dir / "manifest.csv", manifest, manifest_fields)
    for split in SPLIT_RATIOS:
        write_csv(
            output_dir / f"manifest_{split}.csv",
            (row for row in manifest if row["split"] == split),
            manifest_fields,
        )
    write_csv(output_dir / "excluded.csv", excluded, inventory_fields + ["reason"])
    write_json(output_dir / "stats.json", stats)
    write_json(output_dir / "leakage_checks.json", checks)
    write_json(
        output_dir / "class_mapping.json",
        {"class_names": class_names, "class_to_index": class_to_index},
    )
    return {"stats": stats, "checks": checks}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path("."))
    parser.add_argument("--original-root", type=Path, default=DEFAULT_ORIGINAL_ROOT)
    parser.add_argument("--augmented-root", type=Path, default=DEFAULT_AUGMENTED_ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    result = build_pipeline(
        args.project_root.resolve(), args.original_root, args.augmented_root, args.output_dir
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
