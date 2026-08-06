#!/usr/bin/env python3
"""Run pair-aware plant temperature extraction from binary masks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from seedthermal.phenotype import run_masked_pair_analysis


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract plant-level thermal stats using left/right masks"
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Folder of radiometric JPGs",
    )
    parser.add_argument(
        "--pair-metadata",
        type=Path,
        default=ROOT / "studies" / "tomato_2026" / "pair_metadata.csv",
        help="CSV mapping each pair to left/right treatments",
    )
    parser.add_argument(
        "--mask-dir",
        type=Path,
        required=True,
        help="Folder containing {image_stem}_{left|right}_mask.png files",
    )
    parser.add_argument(
        "--analysis-id",
        required=True,
        help="Label for this analysis, e.g. S20260713_masked_v1",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "processed" / "plant_analysis",
        help="Root directory for plant-level analysis outputs",
    )
    parser.add_argument(
        "--min-pixels",
        type=int,
        default=50,
        help="Minimum selected pixels before a mask is flagged",
    )
    args = parser.parse_args()

    manifest = run_masked_pair_analysis(
        input_dir=args.input,
        pair_metadata_path=args.pair_metadata,
        mask_dir=args.mask_dir,
        output_root=args.output_root,
        analysis_id=args.analysis_id,
        min_pixels=args.min_pixels,
    )
    print(json.dumps(manifest, indent=2))
    return 0 if not manifest.get("errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
