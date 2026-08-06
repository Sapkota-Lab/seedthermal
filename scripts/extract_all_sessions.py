import os
import sys
import glob
import subprocess
import csv
from pathlib import Path
import flyr
import numpy as np
import cv2
from PIL import Image

sys.path.insert(0, "/Users/lenquanhone/SapkotaLab/SeedThermal")
from seedthermal.phenotype import _IRON

PROJECT_ROOT = Path("/Users/lenquanhone/SapkotaLab/SeedThermal")
INPUT_DIR = PROJECT_ROOT / "input"
PROCESSED_DIR = PROJECT_ROOT / "processed"
MASKS_DIR = PROCESSED_DIR / "masks"
PREVIEWS_DIR = PROCESSED_DIR / "previews"
OUTPUT_CSV = PROCESSED_DIR / "thermal_data_all_sessions.csv"

MASKS_DIR.mkdir(parents=True, exist_ok=True)
(MASKS_DIR / "S20260715").mkdir(exist_ok=True)
PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

VARIETY_GROUPS = {
    "NC264G": "breeding_line",
    "25203G": "breeding_line",
    "25317G": "breeding_line",
    "26-016": "breeding_line",
    "26-018": "breeding_line",
    "25-014": "breeding_line",
    "25-013": "breeding_line",
    "25-12": "breeding_line",
    "26-037": "breeding_line",
    "26-033": "breeding_line",
    "NC261G": "breeding_line",
    "CherokeePurple": "named_cultivar",
    "MountainGem": "named_cultivar",
    "MountainGirl": "named_cultivar",
    "AilsaCraig": "named_cultivar",
    "MountainHeritage": "named_cultivar",
}

# Metadata for paired sessions
S20260713_PAIRS = {
    "P01": {"variety": "NC264G", "left": "Control", "right": "Regular"},
    "P02": {"variety": "25203G", "left": "Regular", "right": "Control"},
    "P03": {"variety": "25317G", "left": "Control", "right": "Regular"},
    "P04": {"variety": "26-016", "left": "Regular", "right": "Control"},
    "P05": {"variety": "26-018", "left": "Control", "right": "Regular"},
    "P06": {"variety": "25-014", "left": "Regular", "right": "Control"},
    "P07": {"variety": "25-013", "left": "Control", "right": "Regular"},
    "P08": {"variety": "CherokeePurple", "left": "Regular", "right": "Control"},
    "P09": {"variety": "25-12", "left": "Control", "right": "Regular"},
    "P10": {"variety": "MountainGem", "left": "Regular", "right": "Control"},
    "P11": {"variety": "26-037", "left": "Control", "right": "Regular"},
    "P12": {"variety": "26-033", "left": "Regular", "right": "Control"},
    "P13": {"variety": "MountainGirl", "left": "Control", "right": "Regular"},
    "P14": {"variety": "AilsaCraig", "left": "Regular", "right": "Control"},
    "P15": {"variety": "NC261G", "left": "Control", "right": "Regular"},
    "P16": {"variety": "MountainHeritage", "left": "Regular", "right": "Control"},
}
S20260714_PAIRS = S20260713_PAIRS

def get_flir_time(image_path):
    try:
        res = subprocess.run(["exiftool", "-FLIR:DateTimeOriginal", "-s", "-S", str(image_path)], capture_output=True, text=True)
        return res.stdout.strip()
    except Exception:
        return ""

def create_preview(celsius_array, output_path):
    vmin, vmax = float(celsius_array.min()), float(celsius_array.max())
    if vmax - vmin < 0.01:
        gray = np.zeros_like(celsius_array, dtype=np.uint8)
    else:
        gray = ((celsius_array - vmin) / (vmax - vmin) * 255).astype(np.uint8)
    h, w = gray.shape
    rgb = np.empty((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = _IRON[gray, 0]
    rgb[..., 1] = _IRON[gray, 1]
    rgb[..., 2] = _IRON[gray, 2]
    Image.fromarray(rgb, mode="RGB").save(str(output_path))

def get_stats(celsius_array, mask=None):
    if mask is not None:
        values = celsius_array[mask]
    else:
        values = celsius_array
    
    if values.size == 0:
        return None
        
    return {
        "mean_c": float(values.mean()),
        "median_c": float(np.median(values)),
        "min_c": float(values.min()),
        "max_c": float(values.max()),
        "std_c": float(values.std()),
        "p10_c": float(np.percentile(values, 10)),
        "p90_c": float(np.percentile(values, 90)),
        "mtd_c": float(values.max() - values.min()),
        "pixel_count": int(values.size),
        "delta_t_air": float(values.mean() - 25.0)
    }

def auto_segment(celsius_array):
    img_norm = cv2.normalize(celsius_array, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    _, mask = cv2.threshold(img_norm, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = np.ones((5,5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    return mask > 0

results = []

def process_file(img_path, session_id, plant_id, variety, treatment, roi_type, is_july15=False):
    thermogram = flyr.unpack(str(img_path))
    celsius = np.asarray(thermogram.celsius, dtype=np.float64)
    
    capture_time = get_flir_time(img_path)
    
    # Previews
    create_preview(celsius, PREVIEWS_DIR / f"{img_path.stem}_thermal.png")
    
    mask = None
    if is_july15:
        # Auto segment
        mask = auto_segment(celsius)
        mask_img = Image.fromarray((mask * 255).astype(np.uint8))
        mask_img.save(str(MASKS_DIR / "S20260715" / f"{img_path.stem}_mask.png"))
        
        stats = get_stats(celsius, mask)
        roi_type = "auto_mask"
    else:
        stats = get_stats(celsius)
        roi_type = "full_frame"
        
    if stats:
        group_type = VARIETY_GROUPS.get(variety, "unknown")
        # For paired treatment name formatting
        row = {
            "session_id": session_id,
            "plant_id": plant_id,
            "variety": variety,
            "treatment": treatment,
            "group_type": group_type,
            "source_file": img_path.name,
            "capture_time": capture_time,
            **stats,
            "roi_type": roi_type,
            "session_date": session_id[1:5] + "-" + session_id[5:7] + "-" + session_id[7:9]
        }
        results.append(row)

# Process S20260713
for img in sorted(glob.glob(str(INPUT_DIR / "S20260713_IMAGES" / "*.JPG"))):
    img_path = Path(img)
    parts = img_path.stem.split("_")
    plant_id = parts[1]
    variety = parts[2]
    meta = S20260713_PAIRS.get(plant_id, {})
    treatment = f"paired(L:{meta.get('left')},R:{meta.get('right')})"
    process_file(img_path, "S20260713", plant_id, variety, treatment, "full_frame")

# Process S20260714
for img in sorted(glob.glob(str(INPUT_DIR / "S20260714_IMAGES" / "*.JPG"))):
    img_path = Path(img)
    parts = img_path.stem.split("_")
    plant_id = parts[1]
    variety = parts[2]
    meta = S20260714_PAIRS.get(plant_id, {})
    treatment = f"paired(L:{meta.get('left')},R:{meta.get('right')})"
    process_file(img_path, "S20260714", plant_id, variety, treatment, "full_frame")

# Process S20260715
for img in sorted(glob.glob(str(INPUT_DIR / "S20260715_IMAGES" / "*.JPG"))):
    img_path = Path(img)
    parts = img_path.stem.split("_")
    plant_id = parts[1]
    variety = parts[2]
    treatment = parts[3]
    process_file(img_path, "S20260715", plant_id, variety, treatment, "auto_mask", is_july15=True)

fields = ["session_id", "plant_id", "variety", "treatment", "group_type", "source_file", "capture_time", "mean_c", "median_c", "min_c", "max_c", "std_c", "p10_c", "p90_c", "mtd_c", "pixel_count", "delta_t_air", "roi_type", "session_date"]

with open(OUTPUT_CSV, "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(results)

print(f"Processed {len(results)} images. Data saved to {OUTPUT_CSV}")
