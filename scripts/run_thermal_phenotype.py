#!/usr/bin/env python3
"""Batch thermal phenotyping for FLIR Ignite JPGs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from seedthermal.phenotype import discover_thermal_jpgs, run_thermal_batch


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Batch thermal phenotyping for FLIR Ignite JPGs"
    )
    parser.add_argument(
        "--input", type=Path, required=True,
        help="Folder of radiometric JPGs",
    )
    parser.add_argument(
        "--plate-id", required=True,
        help="Label for this run, e.g. S20260713_sideview",
    )
    parser.add_argument(
        "--roi-config", type=Path, default=None,
        help="JSON file with plant ROIs",
    )
    parser.add_argument(
        "--output-root", type=Path, default=ROOT / "processed" / "runs",
        help="Root directory for output (default: processed/runs/)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="List JPGs only — do not process",
    )
    args = parser.parse_args()

    if args.dry_run:
        jpgs = discover_thermal_jpgs(args.input)
        print(f"Found {len(jpgs)} JPGs in {args.input}:")
        for p in jpgs:
            print(f"  {p.name}  ({p.stat().st_size / 1024:.0f} KB)")
        return 0

    summary = run_thermal_batch(
        input_dir=args.input,
        output_root=args.output_root,
        plate_id=args.plate_id,
        roi_config_path=args.roi_config,
    )
    print(json.dumps(summary, indent=2))
    return 0 if not summary.get("errors") else 1


if __name__ == "__main__":
    raise SystemExit(main())
