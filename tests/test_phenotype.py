"""Tests for seedthermal.phenotype — no FLIR files required."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

from seedthermal.phenotype import (
    PairMetadata,
    RoiRect,
    mask_temperature_stats,
    roi_temperature_stats,
    parse_filename,
    water_ml_for_group,
)


class TestRoiStats(unittest.TestCase):
    """Test roi_temperature_stats on synthetic arrays."""

    def test_uniform_patch(self):
        grid = np.full((10, 10), 25.0)
        roi = RoiRect("t", x=2, y=2, width=3, height=3)
        stats = roi_temperature_stats(grid, roi)
        self.assertAlmostEqual(stats.mean_c, 25.0)
        self.assertEqual(stats.pixel_count, 9)
        self.assertAlmostEqual(stats.std_c, 0.0)

    def test_known_stats(self):
        grid = np.arange(100, dtype=np.float64).reshape(10, 10)
        roi = RoiRect("block", x=0, y=0, width=2, height=2)
        stats = roi_temperature_stats(grid, roi)
        # pixels: 0, 1, 10, 11
        self.assertAlmostEqual(stats.mean_c, (0 + 1 + 10 + 11) / 4)
        self.assertAlmostEqual(stats.min_c, 0.0)
        self.assertAlmostEqual(stats.max_c, 11.0)
        self.assertEqual(stats.pixel_count, 4)

    def test_full_frame(self):
        grid = np.ones((640, 480)) * 24.5
        roi = RoiRect("full", x=0, y=0, width=480, height=640)
        stats = roi_temperature_stats(grid, roi)
        self.assertEqual(stats.pixel_count, 640 * 480)
        self.assertAlmostEqual(stats.mean_c, 24.5)

    def test_out_of_bounds_raises(self):
        grid = np.zeros((10, 10))
        roi = RoiRect("bad", x=8, y=8, width=5, height=5)
        with self.assertRaises(ValueError):
            roi_temperature_stats(grid, roi)

    def test_negative_origin_raises(self):
        grid = np.zeros((10, 10))
        roi = RoiRect("neg", x=-1, y=0, width=3, height=3)
        with self.assertRaises(ValueError):
            roi_temperature_stats(grid, roi)


class TestParseFilename(unittest.TestCase):
    """Test filename parsing for the S{date}_P{pos}_{genotype}[_A].JPG pattern."""

    def test_standard_name(self):
        result = parse_filename("S20260713_P01_NC264G_A.JPG")
        self.assertEqual(result["session_date"], "2026-07-13")
        self.assertEqual(result["position"], 1)
        self.assertEqual(result["genotype"], "NC264G")

    def test_multi_word_genotype(self):
        result = parse_filename("S20260713_P08_CherokeePurple_A.JPG")
        self.assertEqual(result["genotype"], "CherokeePurple")

    def test_hyphenated_genotype(self):
        result = parse_filename("S20260713_P04_26-016_A.JPG")
        self.assertEqual(result["genotype"], "26-016")

    def test_no_suffix(self):
        result = parse_filename("S20260713_P01_NC264G.JPG")
        self.assertEqual(result["genotype"], "NC264G")

    def test_unrecognised_name(self):
        result = parse_filename("random_photo.jpg")
        self.assertEqual(result, {})


class TestMaskStats(unittest.TestCase):
    """Test mask-based temperature summaries."""

    def test_mask_temperature_stats(self):
        grid = np.array(
            [
                [20.0, 21.0, 22.0],
                [23.0, 24.0, 25.0],
                [26.0, 27.0, 28.0],
            ]
        )
        mask = np.array(
            [
                [False, True, False],
                [False, True, False],
                [False, True, False],
            ]
        )
        stats = mask_temperature_stats(grid, mask)
        self.assertAlmostEqual(stats.mean_c, 24.0)
        self.assertAlmostEqual(stats.median_c, 24.0)
        self.assertEqual(stats.pixel_count, 3)
        self.assertAlmostEqual(stats.min_c, 21.0)
        self.assertAlmostEqual(stats.max_c, 27.0)

    def test_empty_mask_raises(self):
        grid = np.ones((3, 3))
        mask = np.zeros((3, 3), dtype=bool)
        with self.assertRaises(ValueError):
            mask_temperature_stats(grid, mask)

    def test_shape_mismatch_raises(self):
        grid = np.ones((3, 3))
        mask = np.ones((2, 2), dtype=bool)
        with self.assertRaises(ValueError):
            mask_temperature_stats(grid, mask)


class TestPairMetadataHelpers(unittest.TestCase):
    """Test treatment helper behavior."""

    def test_water_ml_for_group(self):
        pair = PairMetadata(
            session_id="S20260713",
            pair_id="P01",
            position=1,
            variety="NC264G",
            left_group="Control",
            right_group="Regular",
            control_water_ml=0.0,
            regular_water_ml=100.0,
        )
        self.assertEqual(water_ml_for_group(pair, "Control"), 0.0)
        self.assertEqual(water_ml_for_group(pair, "Regular"), 100.0)

    def test_unknown_group_raises(self):
        pair = PairMetadata(
            session_id="S20260713",
            pair_id="P01",
            position=1,
            variety="NC264G",
            left_group="Control",
            right_group="Regular",
            control_water_ml=0.0,
            regular_water_ml=100.0,
        )
        with self.assertRaises(ValueError):
            water_ml_for_group(pair, "Other")


if __name__ == "__main__":
    unittest.main()
