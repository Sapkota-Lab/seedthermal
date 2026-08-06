"""SeedThermal phenotyping library.

Core functions for extracting canopy temperature from FLIR ONE
radiometric JPGs.  Built for side-view imaging of tomato plants.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FlirCapture:
    """Everything we extract from one radiometric JPG."""

    path: Path
    celsius: np.ndarray  # shape (rows, cols), dtype float


@dataclass(frozen=True)
class RoiRect:
    """A rectangle on the pixel grid (origin = top-left)."""

    roi_id: str
    x: int       # column of top-left corner
    y: int       # row of top-left corner
    width: int   # columns wide
    height: int  # rows tall


@dataclass(frozen=True)
class RoiTemperatureStats:
    """Temperature statistics for one ROI on one image."""

    roi_id: str
    mean_c: float
    min_c: float
    max_c: float
    std_c: float
    pixel_count: int


@dataclass(frozen=True)
class PairMetadata:
    """Left/right treatment metadata for one paired image."""

    session_id: str
    pair_id: str
    position: int
    variety: str
    left_group: str
    right_group: str
    control_water_ml: float
    regular_water_ml: float
    notes: str = ""


@dataclass(frozen=True)
class MaskTemperatureStats:
    """Temperature statistics for an arbitrary binary plant mask."""

    mean_c: float
    median_c: float
    min_c: float
    max_c: float
    std_c: float
    p10_c: float
    p90_c: float
    pixel_count: int


# ---------------------------------------------------------------------------
# Session 2 — Load one image as numbers
# ---------------------------------------------------------------------------

def load_flir_radiometric(path: Path | str) -> FlirCapture:
    """Read a radiometric FLIR JPG and return per-pixel °C."""
    import flyr

    path = Path(path).expanduser().resolve()
    thermogram = flyr.unpack(str(path))
    celsius = np.asarray(thermogram.celsius, dtype=np.float64)
    return FlirCapture(path=path, celsius=celsius)


# ---------------------------------------------------------------------------
# Session 3 — ROI statistics
# ---------------------------------------------------------------------------

def roi_temperature_stats(celsius: np.ndarray, roi: RoiRect) -> RoiTemperatureStats:
    """Compute temperature statistics for *roi* on a °C grid."""
    rows, cols = celsius.shape
    x2, y2 = roi.x + roi.width, roi.y + roi.height
    if roi.x < 0 or roi.y < 0 or x2 > cols or y2 > rows:
        raise ValueError(
            f"ROI {roi.roi_id!r} outside array shape {celsius.shape}: "
            f"x={roi.x} y={roi.y} w={roi.width} h={roi.height}"
        )
    patch = celsius[roi.y:y2, roi.x:x2]
    return RoiTemperatureStats(
        roi_id=roi.roi_id,
        mean_c=float(patch.mean()),
        min_c=float(patch.min()),
        max_c=float(patch.max()),
        std_c=float(patch.std()),
        pixel_count=int(patch.size),
    )


# ---------------------------------------------------------------------------
# Session 4 — Batch pipeline helpers
# ---------------------------------------------------------------------------

_FILENAME_RE = re.compile(
    r"^S(\d{8})_P(\d+)_(.+?)(?:_[A-Za-z])?\.jpe?g$",
    re.IGNORECASE,
)


def parse_filename(name: str) -> dict:
    """Extract session date, position, and genotype from the naming convention.

    Expected pattern: ``S{YYYYMMDD}_P{##}_{genotype}[_A].JPG``

    >>> parse_filename("S20260713_P01_NC264G_A.JPG")
    {'session_date': '2026-07-13', 'position': 1, 'genotype': 'NC264G'}
    """
    m = _FILENAME_RE.match(name)
    if not m:
        return {}
    d = m.group(1)
    return {
        "session_date": f"{d[:4]}-{d[4:6]}-{d[6:8]}",
        "position": int(m.group(2)),
        "genotype": m.group(3),
    }


def discover_thermal_jpgs(input_dir: Path) -> list[Path]:
    """Return sorted list of .jpg/.jpeg files in *input_dir*."""
    input_dir = Path(input_dir).expanduser().resolve()
    return sorted(
        p for p in input_dir.iterdir()
        if p.suffix.lower() in (".jpg", ".jpeg")
        and not p.name.startswith(".")
    )


def load_roi_config(
    path: Path,
) -> tuple[Optional[RoiRect], list[RoiRect]]:
    """Parse a JSON ROI config file.

    Returns ``(reference_roi_or_None, [plant_rois...])``.
    Accepts both ``"width"`` and ``"w"`` keys (likewise for height).
    """
    path = Path(path).expanduser().resolve()
    with open(path) as f:
        data = json.load(f)

    reference: Optional[RoiRect] = None
    ref_data = data.get("reference_roi")
    if ref_data:
        reference = RoiRect(
            roi_id=ref_data.get("id", "reference"),
            x=ref_data["x"],
            y=ref_data["y"],
            width=ref_data.get("width", ref_data.get("w")),
            height=ref_data.get("height", ref_data.get("h")),
        )

    rois: list[RoiRect] = []
    for r in data.get("rois", []):
        rois.append(
            RoiRect(
                roi_id=r["id"],
                x=r["x"],
                y=r["y"],
                width=r.get("width", r.get("w")),
                height=r.get("height", r.get("h")),
            )
        )
    return reference, rois


# ---------------------------------------------------------------------------
# Pair metadata and plant masks
# ---------------------------------------------------------------------------

def load_pair_metadata(path: Path | str) -> dict[int, PairMetadata]:
    """Load pair metadata keyed by image position.

    Expected CSV columns:
    session_id,pair_id,position,variety,left_group,right_group,
    control_water_ml,regular_water_ml,notes
    """
    path = Path(path).expanduser().resolve()
    pairs: dict[int, PairMetadata] = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            position = int(row["position"])
            pairs[position] = PairMetadata(
                session_id=row["session_id"],
                pair_id=row["pair_id"],
                position=position,
                variety=row["variety"],
                left_group=row["left_group"],
                right_group=row["right_group"],
                control_water_ml=float(row["control_water_ml"]),
                regular_water_ml=float(row["regular_water_ml"]),
                notes=row.get("notes", ""),
            )
    return pairs


def water_ml_for_group(pair: PairMetadata, group: str) -> float:
    """Return watering amount for a treatment group in a pair."""
    normalized = group.strip().lower()
    if normalized == "control":
        return pair.control_water_ml
    if normalized == "regular":
        return pair.regular_water_ml
    raise ValueError(f"Unknown treatment group: {group!r}")


def load_binary_mask(mask_path: Path | str, shape: tuple[int, int]) -> np.ndarray:
    """Load a mask image and return a boolean array matching ``shape``.

    ``shape`` is ``(rows, cols)`` from the Celsius grid. If the mask image uses
    the larger visible JPG dimensions, it is resized to the thermal grid with
    nearest-neighbor sampling so mask labels remain binary.
    """
    from PIL import Image

    mask_path = Path(mask_path).expanduser().resolve()
    rows, cols = shape
    with Image.open(mask_path) as im:
        gray = im.convert("L")
        if gray.size != (cols, rows):
            gray = gray.resize((cols, rows), Image.Resampling.NEAREST)
        arr = np.asarray(gray)
    return arr > 0


def mask_temperature_stats(
    celsius: np.ndarray,
    mask: np.ndarray,
) -> MaskTemperatureStats:
    """Compute temperature statistics for pixels selected by ``mask``."""
    if mask.shape != celsius.shape:
        raise ValueError(
            f"Mask shape {mask.shape} does not match Celsius shape "
            f"{celsius.shape}"
        )
    values = celsius[mask]
    if values.size == 0:
        raise ValueError("Mask contains zero selected pixels")
    return MaskTemperatureStats(
        mean_c=float(values.mean()),
        median_c=float(np.median(values)),
        min_c=float(values.min()),
        max_c=float(values.max()),
        std_c=float(values.std()),
        p10_c=float(np.percentile(values, 10)),
        p90_c=float(np.percentile(values, 90)),
        pixel_count=int(values.size),
    )


def expected_mask_path(mask_dir: Path, image_stem: str, side: str) -> Path:
    """Return the conventional mask path for one image side."""
    return Path(mask_dir) / f"{image_stem}_{side}_mask.png"


def run_masked_pair_analysis(
    input_dir: Path,
    pair_metadata_path: Path,
    mask_dir: Path,
    output_root: Path,
    analysis_id: str,
    min_pixels: int = 50,
) -> dict:
    """Extract plant-level temperatures from left/right binary masks.

    Writes one row per plant side. Missing masks are recorded with
    ``qc_flag=mask_missing`` rather than treated as fatal errors.
    """
    input_dir = Path(input_dir).expanduser().resolve()
    pair_metadata_path = Path(pair_metadata_path).expanduser().resolve()
    mask_dir = Path(mask_dir).expanduser().resolve()
    output_root = Path(output_root).expanduser().resolve()

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / analysis_id / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    pairs = load_pair_metadata(pair_metadata_path)
    jpgs = discover_thermal_jpgs(input_dir)
    rows: list[dict] = []
    errors: list[dict] = []

    for jpg_path in jpgs:
        meta = parse_filename(jpg_path.name)
        position = meta.get("position")
        pair = pairs.get(position)
        if pair is None:
            errors.append(
                {
                    "file": jpg_path.name,
                    "error": f"No pair metadata for position {position}",
                }
            )
            continue

        try:
            capture = load_flir_radiometric(jpg_path)
        except Exception as exc:
            errors.append({"file": jpg_path.name, "error": str(exc)})
            continue

        for side, group in (
            ("left", pair.left_group),
            ("right", pair.right_group),
        ):
            mask_path = expected_mask_path(mask_dir, jpg_path.stem, side)
            row: dict = {
                "analysis_id": analysis_id,
                "session_id": pair.session_id,
                "pair_id": pair.pair_id,
                "position": pair.position,
                "variety": pair.variety,
                "side": side,
                "group": group,
                "water_ml": f"{water_ml_for_group(pair, group):.1f}",
                "source_file": jpg_path.name,
                "mask_file": mask_path.name,
                "mean_c": "",
                "median_c": "",
                "min_c": "",
                "max_c": "",
                "std_c": "",
                "p10_c": "",
                "p90_c": "",
                "pixel_count": 0,
                "qc_flag": "ok",
                "notes": pair.notes,
            }

            if not mask_path.exists():
                row["qc_flag"] = "mask_missing"
                rows.append(row)
                continue

            try:
                mask = load_binary_mask(mask_path, capture.celsius.shape)
                stats = mask_temperature_stats(capture.celsius, mask)
                row.update(
                    {
                        "mean_c": f"{stats.mean_c:.3f}",
                        "median_c": f"{stats.median_c:.3f}",
                        "min_c": f"{stats.min_c:.3f}",
                        "max_c": f"{stats.max_c:.3f}",
                        "std_c": f"{stats.std_c:.3f}",
                        "p10_c": f"{stats.p10_c:.3f}",
                        "p90_c": f"{stats.p90_c:.3f}",
                        "pixel_count": stats.pixel_count,
                    }
                )
                if stats.pixel_count < min_pixels:
                    row["qc_flag"] = "too_few_pixels"
            except Exception as exc:
                row["qc_flag"] = "mask_error"
                row["notes"] = str(exc)
            rows.append(row)

    plant_csv = run_dir / "plant_temperature_results.csv"
    fieldnames = [
        "analysis_id",
        "session_id",
        "pair_id",
        "position",
        "variety",
        "side",
        "group",
        "water_ml",
        "source_file",
        "mask_file",
        "mean_c",
        "median_c",
        "min_c",
        "max_c",
        "std_c",
        "p10_c",
        "p90_c",
        "pixel_count",
        "qc_flag",
        "notes",
    ]
    with open(plant_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    delta_rows: list[dict] = []
    by_pair: dict[str, list[dict]] = {}
    for row in rows:
        by_pair.setdefault(row["pair_id"], []).append(row)
    for pair_id, pair_rows in sorted(by_pair.items()):
        valid = {
            row["group"]: row
            for row in pair_rows
            if row["qc_flag"] == "ok" and row["mean_c"]
        }
        if "Control" not in valid or "Regular" not in valid:
            delta_rows.append(
                {
                    "analysis_id": analysis_id,
                    "session_id": pair_rows[0]["session_id"],
                    "pair_id": pair_id,
                    "variety": pair_rows[0]["variety"],
                    "control_mean_c": "",
                    "regular_mean_c": "",
                    "regular_minus_control_c": "",
                    "qc_flag": "incomplete_pair",
                }
            )
            continue
        control = float(valid["Control"]["mean_c"])
        regular = float(valid["Regular"]["mean_c"])
        delta_rows.append(
            {
                "analysis_id": analysis_id,
                "session_id": valid["Control"]["session_id"],
                "pair_id": pair_id,
                "variety": valid["Control"]["variety"],
                "control_mean_c": f"{control:.3f}",
                "regular_mean_c": f"{regular:.3f}",
                "regular_minus_control_c": f"{regular - control:.3f}",
                "qc_flag": "ok",
            }
        )

    delta_csv = run_dir / "pair_delta_results.csv"
    with open(delta_csv, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "analysis_id",
                "session_id",
                "pair_id",
                "variety",
                "control_mean_c",
                "regular_mean_c",
                "regular_minus_control_c",
                "qc_flag",
            ],
        )
        writer.writeheader()
        writer.writerows(delta_rows)

    manifest = {
        "analysis_id": analysis_id,
        "timestamp": timestamp,
        "input_dir": str(input_dir),
        "pair_metadata": str(pair_metadata_path),
        "mask_dir": str(mask_dir),
        "images_discovered": len(jpgs),
        "plant_rows_written": len(rows),
        "pairs_written": len(delta_rows),
        "plant_results": str(plant_csv),
        "pair_results": str(delta_csv),
        "output_dir": str(run_dir),
        "errors": errors,
    }
    with open(run_dir / "masked_analysis_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
    return manifest


# ---------------------------------------------------------------------------
# Preview images
# ---------------------------------------------------------------------------

def _iron_lut() -> np.ndarray:
    """Build a 256×3 uint8 look-up table approximating the FLIR Iron palette."""
    lut = np.zeros((256, 3), dtype=np.uint8)
    for i in range(256):
        t = i / 255.0
        if t < 0.25:
            s = t / 0.25
            r, g, b = int(s * 100), 0, int(s * 150)
        elif t < 0.50:
            s = (t - 0.25) / 0.25
            r, g, b = int(100 + s * 155), int(s * 50), int(150 - s * 50)
        elif t < 0.75:
            s = (t - 0.50) / 0.25
            r, g, b = 255, int(50 + s * 180), int(100 * (1 - s))
        else:
            s = (t - 0.75) / 0.25
            r, g, b = 255, int(230 + s * 25), int(s * 255)
        lut[i] = [min(r, 255), min(g, 255), min(b, 255)]
    return lut


_IRON = _iron_lut()


def save_capture_previews(
    capture: FlirCapture,
    out_dir: Path,
    stem: str,
) -> list[Path]:
    """Write preview images for QC and ROI tuning.

    Saves:
      - ``{stem}_thermal.png``  — false-color thermal from the °C grid
      - ``{stem}_msx.jpg``      — copy of the original FLIR JPG (MSX overlay)
    """
    from PIL import Image

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # --- Thermal false-color from celsius data ---
    c = capture.celsius
    vmin, vmax = float(c.min()), float(c.max())
    if vmax - vmin < 0.01:
        gray = np.zeros_like(c, dtype=np.uint8)
    else:
        gray = ((c - vmin) / (vmax - vmin) * 255).astype(np.uint8)

    h, w = gray.shape
    rgb = np.empty((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = _IRON[gray, 0]
    rgb[..., 1] = _IRON[gray, 1]
    rgb[..., 2] = _IRON[gray, 2]

    thermal_path = out_dir / f"{stem}_thermal.png"
    Image.fromarray(rgb, mode="RGB").save(str(thermal_path))
    saved.append(thermal_path)

    # --- Copy original MSX JPG as-is (useful for ROI overlay) ---
    msx_path = out_dir / f"{stem}_msx.jpg"
    shutil.copy2(str(capture.path), str(msx_path))
    saved.append(msx_path)

    return saved


# ---------------------------------------------------------------------------
# Full batch pipeline
# ---------------------------------------------------------------------------

def run_thermal_batch(
    input_dir: Path,
    output_root: Path,
    plate_id: str,
    roi_config_path: Optional[Path] = None,
) -> dict:
    """Process every radiometric JPG in *input_dir*.

    Writes to ``output_root / plate_id / <timestamp>/``:
      - ``plate_temperature_timeseries.csv``
      - ``thermal_run_manifest.json``
      - ``previews/`` with thermal + MSX images
    """
    input_dir = Path(input_dir).expanduser().resolve()
    output_root = Path(output_root).expanduser().resolve()

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / plate_id / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)
    previews_dir = run_dir / "previews"
    previews_dir.mkdir(exist_ok=True)

    # Discover images
    jpgs = discover_thermal_jpgs(input_dir)
    if not jpgs:
        return {"error": "No JPG files found", "input_dir": str(input_dir)}

    # Load ROI config (if provided)
    reference_roi: Optional[RoiRect] = None
    plant_rois: list[RoiRect] = []
    if roi_config_path:
        reference_roi, plant_rois = load_roi_config(roi_config_path)
    use_full_frame = not plant_rois

    # Process each image
    rows: list[dict] = []
    errors: list[dict] = []

    for jpg_path in jpgs:
        try:
            capture = load_flir_radiometric(jpg_path)
            stem = jpg_path.stem

            # Parse filename metadata
            meta = parse_filename(jpg_path.name)

            # Save previews
            save_capture_previews(capture, previews_dir, stem)

            # Compute reference once per image
            ref_mean: Optional[float] = None
            if reference_roi:
                try:
                    ref_stats = roi_temperature_stats(
                        capture.celsius, reference_roi
                    )
                    ref_mean = ref_stats.mean_c
                except ValueError as exc:
                    errors.append(
                        {
                            "file": jpg_path.name,
                            "roi": reference_roi.roi_id,
                            "error": str(exc),
                        }
                    )

            # Build ROI list for this image
            if use_full_frame:
                h, w = capture.celsius.shape
                rois_to_run = [
                    RoiRect("full_frame", x=0, y=0, width=w, height=h)
                ]
            else:
                rois_to_run = plant_rois

            for roi in rois_to_run:
                try:
                    stats = roi_temperature_stats(capture.celsius, roi)
                    row: dict = {
                        "plate_id": plate_id,
                        "source_file": jpg_path.name,
                        "roi_id": stats.roi_id,
                        "mean_c": f"{stats.mean_c:.3f}",
                        "min_c": f"{stats.min_c:.3f}",
                        "max_c": f"{stats.max_c:.3f}",
                        "std_c": f"{stats.std_c:.3f}",
                        "pixel_count": stats.pixel_count,
                    }
                    if meta.get("session_date"):
                        row["session_date"] = meta["session_date"]
                    if meta.get("position") is not None:
                        row["position"] = meta["position"]
                    if meta.get("genotype"):
                        row["genotype"] = meta["genotype"]
                    if ref_mean is not None:
                        row["reference_mean_c"] = f"{ref_mean:.3f}"
                        row["relative_mean_c"] = (
                            f"{stats.mean_c - ref_mean:.3f}"
                        )
                    rows.append(row)
                except ValueError as exc:
                    errors.append(
                        {
                            "file": jpg_path.name,
                            "roi": roi.roi_id,
                            "error": str(exc),
                        }
                    )
        except Exception as exc:
            errors.append({"file": jpg_path.name, "error": str(exc)})

    # Write CSV
    csv_path = run_dir / "plate_temperature_timeseries.csv"
    if rows:
        fieldnames = list(rows[0].keys())
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    # Write manifest
    manifest: dict = {
        "plate_id": plate_id,
        "timestamp": timestamp,
        "input_dir": str(input_dir),
        "roi_config": str(roi_config_path) if roi_config_path else None,
        "images_discovered": len(jpgs),
        "images_processed": len(jpgs) - len(
            [e for e in errors if "roi" not in e]
        ),
        "rows_written": len(rows),
        "output_dir": str(run_dir),
        "errors": errors,
    }
    manifest_path = run_dir / "thermal_run_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    return manifest
