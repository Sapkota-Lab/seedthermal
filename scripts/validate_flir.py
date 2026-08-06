#!/usr/bin/env python3
"""Print radiometric summary for one FLIR Ignite JPG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from seedthermal.phenotype import load_flir_radiometric, parse_filename


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate one radiometric FLIR JPG"
    )
    parser.add_argument("image", type=Path, help="Path to .jpg / .JPG")
    args = parser.parse_args()

    capture = load_flir_radiometric(args.image)
    temps = capture.celsius

    print(f"file:         {capture.path}")
    print(f"shape:        {temps.shape}")
    print(f"celsius_min:  {float(temps.min()):.3f}")
    print(f"celsius_max:  {float(temps.max()):.3f}")
    print(f"celsius_mean: {float(temps.mean()):.3f}")
    print(f"celsius_std:  {float(temps.std()):.3f}")

    meta = parse_filename(capture.path.name)
    if meta:
        print(f"session_date: {meta.get('session_date', '?')}")
        print(f"position:     {meta.get('position', '?')}")
        print(f"genotype:     {meta.get('genotype', '?')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
