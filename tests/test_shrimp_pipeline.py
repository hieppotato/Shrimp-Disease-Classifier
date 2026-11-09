import csv
import unittest
from pathlib import Path

from shrimp_pipeline import allocate_counts, assert_no_leakage, parse_identity


class IdentityTests(unittest.TestCase):
    def test_original_views_share_group(self):
        first = parse_identity(Path("BG/BG-1-img-1.jpg"), "original")
        third = parse_identity(Path("BG/BG-1-img-3.jpg"), "original")
        self.assertEqual(first[0], "BG/BG-1")
        self.assertEqual(first[0], third[0])

    def test_augmented_derivative_joins_original_group(self):
        original = parse_identity(Path("WSSV/WSSV-7-img-2.jpg"), "original")
        augmented = parse_identity(Path("WSSV/aug_123_WSSV-7-img-2.jpg"), "augmented")
        self.assertEqual(original, augmented)


class SplitTests(unittest.TestCase):
    def test_allocation_sums_to_total(self):
        for total in range(3, 200):
            counts = allocate_counts(total)
            self.assertEqual(sum(counts.values()), total)
            self.assertGreater(counts["validation"], 0)
            self.assertGreater(counts["test"], 0)

    def test_generated_manifest_has_no_leakage(self):
        path = Path("artifacts/data/manifest.csv")
        self.assertTrue(path.is_file(), "Run shrimp_pipeline.py first")
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            row["is_valid"] = row["is_valid"].casefold() == "true"
            row["is_augmented"] = row["is_augmented"].casefold() == "true"
        result = assert_no_leakage(rows)
        self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()
