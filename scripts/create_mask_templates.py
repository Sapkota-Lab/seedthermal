#!/usr/bin/env python3
"""Create thermal-grid template images for manual plant mask annotation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw

from seedthermal.phenotype import discover_thermal_jpgs, load_flir_radiometric


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create 480x640 visible templates aligned to thermal grids"
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Folder of radiometric JPGs",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "processed" / "mask_templates" / "S20260713",
        help="Folder for template PNGs",
    )
    parser.add_argument(
        "--draw-split",
        action="store_true",
        help="Draw the left/right center split line",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    for jpg in discover_thermal_jpgs(args.input):
        capture = load_flir_radiometric(jpg)
        rows, cols = capture.celsius.shape
        with Image.open(jpg) as im:
            template = im.convert("RGB").resize(
                (cols, rows),
                Image.Resampling.LANCZOS,
            )
        if args.draw_split:
            draw = ImageDraw.Draw(template)
            x = cols // 2
            draw.line([(x, 0), (x, rows)], fill=(0, 255, 255), width=2)
            draw.text((8, 8), "left", fill=(0, 255, 255))
            draw.text((x + 8, 8), "right", fill=(0, 255, 255))
        template.save(args.output_dir / f"{jpg.stem}_template.png")
        count += 1

    print(f"templates_written={count}")
    print(f"output_dir={args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
