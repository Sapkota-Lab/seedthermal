# SeedThermal Builder’s Guide

A step-by-step guide for learning Python by building a tomato thermal phenotyping pipeline.

**Project home:** `/Users/lenquanhone/SapkotaLab/SeedThermal`

---

## How this guide teaches

Every actionable step uses the same four labels:

| Label | Meaning |
|-------|---------|
| **What** | The concrete action you take |
| **Why** | The reason — science, data quality, or programming concept |
| **Do** | Exact commands or code to type |
| **Check** | How you know the step worked (or what to do if it did not) |

Read one **Session** at a time (~1–2 hours). Do not skip the **Check** steps — they are how you learn whether you understood the step.

---

## Snapshot: what is in your directory right now

This table was written against the actual state of `/Users/lenquanhone/SapkotaLab/SeedThermal` on **2026-06-30**. If you are unsure, run `ls -la` in the project folder and compare.

| Path | Status | What it means |
|------|--------|---------------|
| `BUILDERS_GUIDE.md` | **Exists** | This document |
| `requirements.txt` | **Exists** | Lists Python packages the project needs |
| `requirements` | **Exists (empty, 0 bytes)** | Accidental empty file — safe to delete: `rm requirements` |
| `.venv/` | **Exists** | Isolated Python environment for this project only |
| `.venv` packages | **Installed** | `flyr 5.1.0`, `numpy 2.4.4`, `pillow 11.1.0`, Python 3.9.6 |
| `seedthermal/__init__.py` | **Exists (empty)** | Marks `seedthermal` as a Python package — no logic yet |
| `seedthermal/phenotype.py` | **Missing** | **Your first code file** — you will create this in Session 2 |
| `scripts/` | **Empty folder** | Terminal “buttons” go here later |
| `tests/` | **Empty folder** | Automated checks go here later |
| `examples/` | **Empty folder** | Sample config files go here later |
| `configs/` | **Empty folder** | Your plant ROI box definitions go here later |
| `studies/` | **Empty folder** | Experiment metadata (CSV) goes here later |
| `input/` | **Empty folder** | Place to copy FLIR Ignite downloads (not committed to git) |
| `processed/` | **Empty folder** | Pipeline outputs (CSVs, previews) land here |
| `.gitignore` | **Missing** | You will create this in Session 1 |
| `README.md` | **Missing** | Short run instructions — you write this after the pipeline works |
| Git repository | **Not initialized** | Optional; you can run `git init` when ready |

**Bottom line:** Environment and folder skeleton are done. **No Python logic exists yet.** Your learning path starts with understanding what you have, then writing `seedthermal/phenotype.py` one function at a time.

---

## The big picture (science + software)

### What you are measuring (science)

You photograph tomato plants with a **FLIR ONE Edge** thermal camera. Each **radiometric JPG** from [FLIR Ignite](https://ignite.flir.com) is not just a picture — it embeds a hidden grid of **temperature in °C**, one number per pixel.

Your biological question, over weeks:

1. **Control vs regular** tomato lines  
2. Across **growth stages** (seedling → vegetative → fruiting)  
3. Using **canopy temperature** as a phenotype  

### What you are building (software)

A small Python program that does reliable file processing:

```
Folder of Ignite JPGs
    → read hidden °C grid from each file
    → average temperature inside a rectangle (ROI) per plant
    → write CSV + preview images + a run summary
```

No phone app. No machine learning. Just transparent steps you can read, test, and trust.

### Why two code locations (`seedthermal/` vs `scripts/`)?

| Folder | Role | Analogy |
|--------|------|---------|
| `seedthermal/` | **Library** — reusable functions (`load_flir_radiometric`, ROI math) | The engine |
| `scripts/` | **Scripts** — thin files you run from the terminal | The ignition key |

You test the library with `tests/`. You run the scripts with `python scripts/something.py`. This separation is standard in Python and makes the project easier to grow.

### Target layout (when Sessions 1–6 are done)

```
/Users/lenquanhone/SapkotaLab/SeedThermal/
  BUILDERS_GUIDE.md
  README.md                      ← you write after first successful batch
  requirements.txt
  .gitignore
  .venv/
  seedthermal/
    __init__.py                  ← exists (empty)
    phenotype.py                 ← YOU BUILD (core engine)
    export_naming.py             ← YOU BUILD (output paths)
  scripts/
    validate_flir.py             ← YOU BUILD (test one image)
    run_thermal_phenotype.py     ← YOU BUILD (process a folder)
  tests/
    test_phenotype.py            ← YOU BUILD
  examples/
    rois.example.json            ← YOU BUILD
  configs/
    my_plants.json               ← YOU CREATE (your bench geometry)
  studies/
    tomato_2026/
      session_log.csv
      observation_units.csv
  input/                         ← your Ignite downloads
  processed/
    runs/<plate_id>/<timestamp>/ ← CSV + previews per run
```

---

# Session 1 — Understand and verify your setup

Most of Session 1 is already done on disk. You are **confirming** each piece so you know *what* it is and *why* it is there — not blindly re-running setup.

---

## Step 1.1 — Open a terminal in the project folder

**What:** Change directory to the project root.

**Why:** Every command in this guide assumes your “current folder” is the project root. Paths like `seedthermal/phenotype.py` only work when you are here.

**Do:**

```bash
cd /Users/lenquanhone/SapkotaLab/SeedThermal
pwd
```

**Check:** `pwd` prints exactly:

```text
/Users/lenquanhone/SapkotaLab/SeedThermal
```

If not, you are in the wrong folder — fix `cd` before continuing.

---

## Step 1.2 — See what files exist

**What:** List everything in the project (including hidden files).

**Why:** Programming starts with reading state. You should be able to answer “does this file exist?” without guessing.

**Do:**

```bash
ls -la
```

**Check:** You should see at least:

- `BUILDERS_GUIDE.md`
- `requirements.txt`
- `.venv/` (directory)
- `seedthermal/` (directory)
- `scripts/`, `tests/`, `configs/`, `input/`, `processed/`, `studies/`, `examples/` (empty directories)

You should **not** see `phenotype.py` anywhere yet.

**Optional cleanup:** Delete the stray empty file:

```bash
rm requirements    # only if `ls -la` shows a 0-byte file named `requirements`
```

---

## Step 1.3 — Activate the virtual environment

**What:** Turn on the project’s private Python environment (`.venv`).

**Why:** Your Mac has a system Python used by the OS. This project needs specific package versions (`flyr`, `numpy`, `Pillow`). A **virtual environment** installs those packages *only inside `.venv`* so they do not conflict with other projects.

**Do:**

```bash
source .venv/bin/activate
```

**Check:** Your shell prompt gains a `(.venv)` prefix, for example:

```text
(.venv) user@machine SeedThermal %
```

**If `source` fails:** Create the environment once, then activate again:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## Step 1.4 — Confirm Python and packages

**What:** Verify which Python runs and which libraries are installed.

**Why:** `ModuleNotFoundError: flyr` is the most common beginner error — almost always “forgot to activate `.venv`”. This step proves your environment is ready *before* you write code.

**Do:**

```bash
which python
python --version
pip list | grep -iE 'flyr|numpy|pillow'
```

**Check:** You should see something like:

```text
.../SeedThermal/.venv/bin/python
Python 3.9.6
flyr        5.1.0
numpy       2.4.4
pillow      11.1.0
```

The `which python` path **must** contain `.venv` — not `/usr/bin/python`.

**If packages are missing:**

```bash
pip install -r requirements.txt
```

**What `requirements.txt` is:** A shopping list. Each line is `package_name>=minimum_version`. `pip install -r requirements.txt` reads that list and installs everything.

| Package | Why this project needs it |
|---------|---------------------------|
| **flyr** | Reads the hidden radiometric data inside FLIR JPGs and returns °C arrays |
| **numpy** | Stores the temperature grid as a 2D table of numbers; computes mean/min/max |
| **Pillow** | Saves preview images (optical + false-color thermal) for ROI tuning |

---

## Step 1.5 — Understand the empty folders

**What:** Know what each empty directory is for — you will fill them over the next sessions.

**Why:** Folder names are part of the design. Putting Ignite files in `input/` and outputs in `processed/` keeps science data separate from code.

| Folder | You will put here | Why |
|--------|-------------------|-----|
| `seedthermal/` | Python library code | Reusable engine |
| `scripts/` | `validate_flir.py`, `run_thermal_phenotype.py` | Commands you run |
| `tests/` | `test_phenotype.py` | Prove ROI math without a camera |
| `configs/` | `my_plants.json` | Pixel rectangles per plant |
| `examples/` | `rois.example.json` | Template for lab mates |
| `studies/` | `session_log.csv`, `observation_units.csv` | Room temp, plant IDs, growth stage |
| `input/` | Downloaded Ignite JPGs | Raw captures (large; stay local) |
| `processed/` | `runs/.../plate_temperature_timeseries.csv` | Derived numbers |

**Check:** Run `ls scripts` — it should print nothing (empty). That is correct for today.

---

## Step 1.6 — Create `.gitignore`

**What:** Add a file that tells git which paths never to commit.

**Why:** FLIR JPGs are large and contain lab data. Outputs in `processed/` are reproducible from inputs. `.venv/` is machine-specific. None of these belong in version control.

**Do:** Create `.gitignore` in the project root with:

```gitignore
.venv/
__pycache__/
*.pyc
processed/
input/
*.jpg
*.jpeg
*.mp4
.pytest_cache/
.DS_Store
```

**Check:**

```bash
cat .gitignore
```

You should see the lines above. (Initializing git with `git init` is optional and can wait.)

---

## Step 1.7 — Get one real radiometric JPG

**What:** Download at least one **still radiometric** image from FLIR Ignite to your Mac.

**Why:** Every function you write will be tested against real camera data. Screenshots, Photos app exports, and MP4 frames **do not** contain the hidden temperature grid — `flyr` will fail on them.

**Do:**

1. Capture a still on the FLIR ONE app (see **Session 7 — Field protocol** for settings).
2. Let it upload to Ignite.
3. Download the JPG to a folder such as `~/Downloads/my_ignite_batch/`.

**Check:** You have a `.JPG` or `.jpg` file on disk. Note the full path — you will use it in Session 2.

**Do not** copy it into `input/` yet unless you want to; `~/Downloads/...` is fine for first tests.

---

### Session 1 complete when

- [ ] `pwd` shows `/Users/lenquanhone/SapkotaLab/SeedThermal`
- [ ] `(.venv)` appears in your prompt after `source .venv/bin/activate`
- [ ] `pip list` shows `flyr`, `numpy`, `pillow`
- [ ] `.gitignore` exists
- [ ] You have one Ignite radiometric JPG path written down

**Your next session:** Write code that reads temperatures from that JPG.

---

# Session 2 — Read one image as numbers

**Goal:** Create `seedthermal/phenotype.py` with one working function: `load_flir_radiometric`.  
**Prerequisite:** Session 1 complete; one JPG path ready.

---

## Step 2.1 — What is a “temperature image” in code?

**What:** Learn the data structure before typing Python.

**Why:** A FLIR radiometric JPG looks like a normal photo on screen. Inside, it is a **2D array**: rows × columns of floating-point °C values. Every later step (ROI mean, CSV export) operates on this array.

Concept:

```text
         column 0   column 1   ...   column 479
row 0      26.1       26.0     ...      25.8
row 1      26.2       26.1     ...      25.9
...
row 639    24.0       24.1     ...      24.3
```

For FLIR ONE Edge stills, shape is often `(640, 480)` — **640 rows**, **480 columns**.  
Access one pixel: `temps[row, col]` → e.g. `temps[100, 200]` is the °C at row 100, column 200.

**Check:** You can explain to yourself: “ROI = rectangle cut from this table.”

---

## Step 2.2 — Create `seedthermal/phenotype.py` (minimal version)

**What:** Write the smallest function that loads °C from one file.

**Why:** **Make it work before adding features.** One function, one file, one test — then grow. This is how professional code is written too.

**Do:** Create `seedthermal/phenotype.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class FlirCapture:
    """Everything we extract from one radiometric JPG."""

    path: Path
    celsius: np.ndarray  # shape (rows, cols), dtype float


def load_flir_radiometric(path: Path | str) -> FlirCapture:
    import flyr

    path = Path(path).expanduser().resolve()
    thermogram = flyr.unpack(str(path))
    celsius = np.asarray(thermogram.celsius, dtype=np.float64)
    return FlirCapture(path=path, celsius=celsius)
```

**Line-by-line (why each piece exists):**

| Code | Why |
|------|-----|
| `from __future__ import annotations` | Lets you write `Path \| str` type hints on older Python 3.9 |
| `@dataclass` / `FlirCapture` | Groups `path` + `celsius` together instead of loose variables |
| `Path(path).expanduser().resolve()` | Turns `~/Downloads/...` into an absolute path that always works |
| `import flyr` inside the function | flyr is only needed when loading images — keeps import errors localized |
| `flyr.unpack(...)` | Reads radiometric metadata + per-pixel °C from the JPG |
| `np.asarray(..., dtype=np.float64)` | Ensures a NumPy grid for `.mean()`, slicing, etc. |

**About `seedthermal/__init__.py`:** It already exists and is empty. That is enough — Python treats `seedthermal/` as a package. You do not need to add code there yet.

**Check:**

```bash
cd /Users/lenquanhone/SapkotaLab/SeedThermal
source .venv/bin/activate
python -c "from seedthermal.phenotype import load_flir_radiometric; print('import ok')"
```

Expected: `import ok` with no error.

---

## Step 2.3 — Test in interactive Python

**What:** Call your function on a real JPG and inspect the array.

**Why:** The REPL (read-eval-print loop) lets you explore one line at a time — faster than editing a script when learning.

**Do:**

```bash
python
```

```python
from pathlib import Path
from seedthermal.phenotype import load_flir_radiometric

path = Path.home() / "Downloads/my_ignite_batch/IMG_2449.JPG"  # ← YOUR file name
capture = load_flir_radiometric(path)
temps = capture.celsius

print(capture.path)
print(temps.shape)
print(temps.dtype)
print(float(temps.min()), float(temps.max()), float(temps.mean()))
print(temps[100, 200])   # one pixel
```

Type `exit()` to leave.

**Check:** You see:

- A real path printed  
- `shape` like `(640, 480)` (exact numbers may vary by camera/settings)  
- `float64` dtype  
- Min, max, mean in a plausible room/plant range (often ~20–35 °C for bench work)  
- One pixel value as a float  

**If it fails:**

| Error | Likely cause | Fix |
|-------|--------------|-----|
| `FileNotFoundError` | Wrong path | `ls ~/Downloads/my_ignite_batch/` and fix the filename |
| `ModuleNotFoundError: seedthermal` | Not in project root or venv off | `cd` to project; `source .venv/bin/activate` |
| `Not a readable radiometric FLIR file` | Not a true Ignite radiometric JPG | Re-download from Ignite; do not use a screenshot |
| `ModuleNotFoundError: flyr` | venv not active | `source .venv/bin/activate`; `pip install flyr` |

---

## Step 2.4 — Create `scripts/validate_flir.py`

**What:** A small script that prints a human-readable summary of one JPG.

**Why:** You will run this dozens of times while debugging. A script saves you from retyping REPL commands. It is also the first “button” lab mates can press.

**Do:** Create `scripts/validate_flir.py`:

```python
#!/usr/bin/env python3
"""Print radiometric summary for one FLIR Ignite JPG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from seedthermal.phenotype import load_flir_radiometric


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate one radiometric FLIR JPG")
    parser.add_argument("image", type=Path, help="Path to .jpg / .JPG")
    args = parser.parse_args()

    capture = load_flir_radiometric(args.image)
    temps = capture.celsius

    print(f"file: {capture.path}")
    print(f"shape: {temps.shape}")
    print(f"celsius_min: {float(temps.min()):.3f}")
    print(f"celsius_max: {float(temps.max()):.3f}")
    print(f"celsius_mean: {float(temps.mean()):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

**Why `sys.path.insert(0, ROOT)`:** When you run `python scripts/validate_flir.py`, Python’s default search path does not include the project root. This line adds it so `from seedthermal.phenotype import ...` works.

**Do (run it):**

```bash
python scripts/validate_flir.py ~/Downloads/my_ignite_batch/IMG_2449.JPG
```

**Check:** Output similar to:

```text
file: /Users/.../IMG_2449.JPG
shape: (640, 480)
celsius_min: 24.016
celsius_max: 27.943
celsius_mean: 26.370
```

Numbers differ per image — shape and three stats should print without error.

**Exercise:** Run validation on every JPG in your test folder. Write down which file has the highest `celsius_mean` and why you think that is (sun? hand? closer distance?).

---

### Session 2 complete when

- [ ] `seedthermal/phenotype.py` exists with `load_flir_radiometric`
- [ ] Interactive Python prints `temps.shape` for your JPG
- [ ] `python scripts/validate_flir.py <your.jpg>` succeeds

---

# Session 3 — Regions of interest (plant boxes)

**Goal:** Average temperature inside a rectangle on the grid — the core phenotyping operation.  
**Prerequisite:** Session 2 complete.

---

## Step 3.1 — What is an ROI?

**What:** Define a **region of interest** — a rectangle on the pixel grid.

**Why:** Full-frame mean temperature mixes soil, bench, pots, and canopy. Biology cares about **canopy** temperature. An ROI is how you point the software at one plant.

Coordinates (pixels, origin top-left):

| Field | Meaning |
|-------|---------|
| `x` | Column of top-left corner |
| `y` | Row of top-left corner |
| `width` | How many columns wide |
| `height` | How many rows tall |
| `roi_id` | Name, e.g. `TOM-C-01` — must match your plant registry later |

**Remember:** `temps.shape == (rows, cols)`. Slicing is `temps[y : y+height, x : x+width]`.

---

## Step 3.2 — Add `RoiRect` and `roi_temperature_stats` to `phenotype.py`

**What:** Extend the library with ROI types and statistics.

**Why:** Separating “define rectangle” from “compute stats” makes unit tests easy — you can test math on a 10×10 fake array without any camera file.

**Do:** Add to `seedthermal/phenotype.py` (below `FlirCapture`):

```python
@dataclass(frozen=True)
class RoiRect:
    roi_id: str
    x: int
    y: int
    width: int
    height: int


@dataclass(frozen=True)
class RoiTemperatureStats:
    roi_id: str
    mean_c: float
    min_c: float
    max_c: float
    std_c: float
    pixel_count: int


def roi_temperature_stats(celsius: np.ndarray, roi: RoiRect) -> RoiTemperatureStats:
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
```

**Why `std_c`:** High standard deviation inside one plant ROI often means the box includes hot soil and cool leaves — a QC hint later.

**Check:** Create a scratch file `play_roi.py` in the project root:

```python
from pathlib import Path

from seedthermal.phenotype import load_flir_radiometric, RoiRect, roi_temperature_stats

path = Path("~/Downloads/my_ignite_batch/IMG_2449.JPG").expanduser()
capture = load_flir_radiometric(path)

# Start with full frame to verify slicing works
h, w = capture.celsius.shape
roi = RoiRect("full_frame", x=0, y=0, width=w, height=h)
print(roi_temperature_stats(capture.celsius, roi))
```

```bash
python play_roi.py
```

You should see a `RoiTemperatureStats(...)` with `pixel_count == h * w`.

Then shrink the box (change `x`, `y`, `width`, `height`) and confirm `mean_c` changes.

---

## Step 3.3 — Save ROI definitions in JSON

**What:** Store plant boxes in `configs/my_plants.json` instead of hard-coding numbers in Python.

**Why:** Bench layout changes; plants move. JSON lets you tune boxes **without editing code** — safer for reproducibility and lab mates.

**Do:**

```bash
mkdir -p configs   # already exists; harmless if run again
```

Create `configs/my_plants.json`:

```json
{
  "reference_roi": {
    "id": "background",
    "x": 20,
    "y": 20,
    "w": 60,
    "h": 60,
    "label": "bench_reference"
  },
  "rois": [
    {
      "id": "TOM-C-01",
      "x": 120,
      "y": 80,
      "width": 90,
      "height": 110,
      "label": "control_plant_1"
    }
  ]
}
```

**Why `reference_roi`:** A small patch on stable bench material (e.g. matte black foam) gives a per-image baseline. Later CSV columns can include `relative_mean_c = plant_mean - reference_mean` to reduce drift from ambient changes.

**Check:** Open the optical preview (you will generate previews in Session 4) and adjust coordinates until the box covers **canopy only**. For now, guess and refine after Session 4.

---

### Session 3 complete when

- [ ] `RoiRect` and `roi_temperature_stats` work in `play_roi.py`
- [ ] `configs/my_plants.json` exists with at least one plant ROI

---

# Session 4 — Process a whole folder (batch pipeline)

**Goal:** Loop over many JPGs, write CSV + previews + manifest.  
**Prerequisite:** Sessions 2–3 complete.

This is the largest session. Build functions in `phenotype.py` first, then the `run_thermal_phenotype.py` script.

---

## Step 4.1 — Understand the pipeline story

**What:** Memorize the processing order before implementing.

**Why:** When something breaks on image 17 of 40, you need to know which stage failed (discovery? load? ROI? write CSV?).

```text
1. discover_thermal_jpgs(input_dir)     → sorted list of .jpg paths
2. for each image:
       load_flir_radiometric()         → celsius array
       for each ROI:
           roi_temperature_stats()     → mean, min, max, std
       save_capture_previews()         → optical + thermal images for QC
3. write plate_temperature_timeseries.csv
4. write thermal_run_manifest.json      → run metadata + errors
```

**Output location (convention you will implement):**

```text
/Users/lenquanhone/SapkotaLab/SeedThermal/processed/runs/<plate_id>/<YYYYMMDDTHHMMSSZ>/
```

| File | Purpose |
|------|---------|
| `plate_temperature_timeseries.csv` | One row per image × ROI — main science table |
| `thermal_run_manifest.json` | What ran, which ROI config, any failures |
| `previews/*_optical.jpg` | Visible photo — use this to draw ROI boxes |
| `previews/*_thermal.png` | False-color thermal — QC for exposure/emissivity |

**`plate_id` naming:** Use `{group}_{stage}_{date}`, e.g. `control_seedling_2026-06-30`, so folders sort chronologically.

---

## Step 4.2 — Functions to add to `phenotype.py`

**What:** Implement discovery, ROI loading, previews, and `run_thermal_batch`.

**Why:** Keeping batch logic in the **library** means `run_thermal_phenotype.py` stays ~30 lines — parse args, call one function, print summary.

**Do:** Extend `phenotype.py` incrementally. Suggested order:

1. `discover_thermal_jpgs(input_dir: Path) -> list[Path]` — glob `*.jpg`, `*.JPG`, sorted  
2. `load_roi_config(path: Path) -> tuple[RoiRect | None, list[RoiRect]]` — parse JSON from Step 3.3  
3. `save_capture_previews(capture, out_dir: Path, stem: str)` — use Pillow + flyr’s RGB overlay if available, or normalize `celsius` to 8-bit grayscale PNG  
4. `run_thermal_batch(input_dir, output_root, plate_id, roi_config_path=None) -> dict` — orchestrate loop + CSV + manifest  

**CSV columns (minimum):**  
`plate_id`, `source_file`, `roi_id`, `mean_c`, `min_c`, `max_c`, `std_c`, `pixel_count`, `capture_time_utc` (if available from flyr metadata later).

**Check after each function:** Write a 5-line scratch script or REPL snippet that calls **only** that function before moving on.

---

## Step 4.3 — Create `scripts/run_thermal_phenotype.py`

**What:** CLI wrapper around `run_thermal_batch`.

**Why:** argparse teaches how terminal flags map to Python variables — a skill you will reuse in every data project.

**Do:** Create `scripts/run_thermal_phenotype.py`:

```python
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from seedthermal.phenotype import run_thermal_batch


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch thermal phenotyping for FLIR Ignite JPGs")
    parser.add_argument("--input", type=Path, required=True, help="Folder of radiometric JPGs")
    parser.add_argument("--plate-id", required=True, help="Label for this run, e.g. control_seedling_2026-06-30")
    parser.add_argument("--roi-config", type=Path, default=None, help="JSON file with plant ROIs")
    parser.add_argument("--output-root", type=Path, default=ROOT / "processed" / "runs")
    args = parser.parse_args()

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
```

**Run:**

```bash
python scripts/run_thermal_phenotype.py \
  --input ~/Downloads/my_ignite_batch \
  --plate-id control_seedling_2026-06-30 \
  --roi-config configs/my_plants.json
```

**Check:**

1. New folder under `processed/runs/control_seedling_2026-06-30/<timestamp>/`  
2. `plate_temperature_timeseries.csv` opens in Excel/Numbers with one row per image × ROI  
3. `previews/` contains images you can use to fix ROI coordinates  
4. JSON summary printed to terminal with `images_processed` count  

**Tune ROIs:** Open `previews/*_optical.jpg`, edit `configs/my_plants.json`, re-run until canopy boxes look right.

---

### Session 4 complete when

- [ ] Batch command processes your test folder end-to-end  
- [ ] CSV contains `roi_id` = `TOM-C-01` (not only `full_frame`)  
- [ ] You have opened a preview image and adjusted at least one ROI coordinate

---

# Session 5 — Tests (safety net)

**Goal:** Prove ROI math on tiny fake arrays — no camera required.  
**Prerequisite:** `roi_temperature_stats` exists.

---

## Step 5.1 — Why tests matter

**What:** Add `tests/test_phenotype.py` using `unittest`.

**Why:** You will change ROI code many times. Tests catch off-by-one slice bugs **before** you trust CSV numbers for a paper. Tests also document expected behavior for future you.

**Do:** Example test:

```python
import unittest
import numpy as np

from seedthermal.phenotype import RoiRect, roi_temperature_stats


class TestRoiStats(unittest.TestCase):
    def test_uniform_patch(self):
        grid = np.full((10, 10), 25.0)
        roi = RoiRect("t", x=2, y=2, width=3, height=3)
        stats = roi_temperature_stats(grid, roi)
        self.assertEqual(stats.mean_c, 25.0)
        self.assertEqual(stats.pixel_count, 9)

    def test_out_of_bounds_raises(self):
        grid = np.zeros((10, 10))
        roi = RoiRect("bad", x=8, y=8, width=5, height=5)
        with self.assertRaises(ValueError):
            roi_temperature_stats(grid, roi)


if __name__ == "__main__":
    unittest.main()
```

**Run:**

```bash
python -m unittest discover -s tests -v
```

**Check:** `OK` with 2 tests passed.

**Habit:** When you add a feature, add a test that fails before the feature and passes after.

---

# Session 6 — Read and extend the CLI script

**Goal:** Understand how `scripts/run_thermal_phenotype.py` connects to the library.  
**Prerequisite:** Session 4 complete.

---

## Step 6.1 — Trace the script

**What:** Open `scripts/run_thermal_phenotype.py` and identify three parts.

**Why:** Most data pipelines are “parse user input → call library → report results”. Recognizing that pattern lets you read unfamiliar repos quickly.

| Part | What it does |
|------|----------------|
| `argparse` | Defines `--input`, `--plate-id`, etc. |
| `run_thermal_batch(...)` | All science/logic |
| `print(json.dumps(summary))` | Human-readable run report |

---

## Step 6.2 — Exercise: add `--dry-run`

**What:** Add a flag that lists JPGs without processing.

**Why:** Fast sanity check on path typos before a 40-image run.

**Do:** In the script:

```python
parser.add_argument("--dry-run", action="store_true", help="List JPGs only")
```

If `args.dry_run`: call `discover_thermal_jpgs(args.input)`, print count and filenames, `return 0`.

**Check:**

```bash
python scripts/run_thermal_phenotype.py --input ~/Downloads/my_ignite_batch --plate-id test --dry-run
```

Prints file list, creates **no** new folder under `processed/`.

---

# Session 7 — Field protocol (science + data quality)

Lock these for the whole tomato study so CSV numbers are comparable across weeks.

### FLIR ONE app (capture)

| Setting | Value | Why |
|---------|--------|-----|
| Mode | **MSX** | Visible edges help frame the plant consistently |
| Color | **Iron** | Standard palette for QC review |
| Auto / Manual | **Automatic** | Consistent exposure across a session |
| Quality / Performance | **Quality** | Sharper MSX alignment |
| Emissivity | **Matte (0.95)** | Matches tomato leaf-ish surfaces; wrong emissivity biases °C |
| Capture | **Still image** → Ignite upload | Only stills carry full radiometric grid |
| Measurements | **Off** before save | On-screen spot meters do not replace per-pixel export |

### Bench

| Item | Value | Why |
|------|--------|-----|
| Angle | **Top-down** | Consistent view of canopy |
| Height | 50–80 cm seedling; 1–1.2 m vegetative/fruiting | FOV covers plant with minimal distortion |
| Background | Matte black foam board (optional) | Stable `reference_roi` |
| Room temp | Log each session with thermo-hygrometer at plant height | Enables `CT_minus_air` later |

### Do not use for numbers

- MP4 video (no per-frame radiometric export in this pipeline)  
- Screenshots or Photos/Messages exports  
- Full-frame ROI for biology (use canopy boxes)

---

# Session 8 — Experiment tracking (metadata)

The pipeline writes per-run CSVs. Longitudinal analysis needs **metadata that is not inside JPGs**.

---

## Step 8.1 — Session log

**What:** `studies/tomato_2026/session_log.csv`

**Why:** Canopy °C drifts with room conditions. Logging air temp and humidity lets you compute **`CT_minus_air = mean_c - room_temp_c`**, which is often fairer across days than raw temperature.

```csv
session_id,date,start_time,room_temp_c,rh_pct,lights,watered_today,notes
S2026-06-30,2026-06-30,10:35,24.2,58,off,no,test round
```

Log **once per imaging day** before the first photo.

---

## Step 8.2 — Plant registry

**What:** `studies/tomato_2026/observation_units.csv`

**Why:** Links ROI names to biology (genotype, replicate, stage).

```csv
obs_unit_id,group,replicate,bench_slot,growth_stage
TOM-C-01,control,1,A1,seedling
TOM-R-01,regular,1,A2,seedling
```

**Rule:** `roi_id` in JSON **must equal** `obs_unit_id` here.

---

## Step 8.3 — Input folder convention

**What:** Organize downloads under `input/`:

```text
input/control/seedling/2026-06-30/
input/regular/vegetative/2026-07-15/
```

**Why:** Matches how you will merge runs and plot by group/stage later.

---

## Step 8.4 — Future coding projects (after pipeline works)

| Order | Feature | Why |
|-------|---------|-----|
| 1 | `merge_runs.py` | One combined CSV from all `processed/runs/` |
| 2 | Join `session_log.csv` | Add `room_temp_c`, compute `CT_minus_air` |
| 3 | CLI flags `--group`, `--growth-stage` | Metadata on every row at processing time |
| 4 | `qc_thermal.py` | Flag bad ROIs (e.g. `max_c - min_c > 8`) |
| 5 | matplotlib time series | Visualize control vs regular |

---

# Eight-week practice plan

| Week | Focus | You will have |
|------|--------|----------------|
| 1 | Sessions 1–2 | Environment verified; one JPG reads as numbers |
| 2 | Session 3–4 | ROI JSON; first full batch + CSV |
| 3 | Session 5 | Tests passing on ROI math |
| 4 | Session 8 metadata | `session_log.csv` + `observation_units.csv` |
| 5 | `merge_runs.py` | One long combined table |
| 6 | `--group` on CLI | Control vs regular in data |
| 7 | Join room temp + plot | First figure |
| 8 | QC rule in code | Bad captures flagged, not silently trusted |

**Pace:** ~2 hours twice per week beats one exhausting day.

---

# When something breaks

| Error | Likely cause |
|-------|----------------|
| `ModuleNotFoundError: flyr` | `.venv` not activated, or `pip install -r requirements.txt` not run |
| `ModuleNotFoundError: seedthermal` | Not in project root; or missing `sys.path.insert` in scripts |
| `Not a readable radiometric FLIR file` | File is not an Ignite radiometric JPG |
| `ROI ... outside the thermal array` | Box coordinates too large for image shape |
| `No JPG files found` | Wrong `--input` path or empty folder |
| `FileNotFoundError` on config | Typo in `--roi-config` path |

**Debug order:**

1. `validate_flir.py` on **one** file  
2. Read the **full** traceback (bottom line is symptom; lines above show where)  
3. `print()` one variable in the function you suspect  
4. Run **one** unit test  

---

# Glossary

| Term | Meaning |
|------|---------|
| **Radiometric JPG** | FLIR still with hidden per-pixel °C |
| **ROI** | Rectangle where you measure temperature |
| **MSX** | Blends visible edges onto thermal for framing |
| **flyr** | Python library that reads FLIR thermal data |
| **Virtual environment** | Isolated Python + packages in `.venv/` |
| **plate_id** | Label for one batch run |
| **manifest** | JSON summary of one processing run |
| **relative_mean_c** | Plant ROI mean minus reference patch mean |
| **CT_minus_air** | Canopy mean minus room air temp (after metadata join) |

---

# Where you are now — start here

Based on the directory snapshot at the top of this guide:

| Already done | Your next action |
|--------------|------------------|
| `.venv` + packages installed | Session 1, Step 1.3–1.4 — **verify** (do not reinstall blindly) |
| Empty folders created | Session 1, Step 1.5 — read what each is for |
| `seedthermal/__init__.py` empty | No action needed |
| No `phenotype.py` yet | **Session 2, Step 2.2** — create it |
| No scripts yet | **Session 2, Step 2.4** — after `phenotype.py` works |
| No `.gitignore` yet | **Session 1, Step 1.6** |

```bash
cd /Users/lenquanhone/SapkotaLab/SeedThermal
source .venv/bin/activate
# Session 1: verify packages, add .gitignore, locate one Ignite JPG
# Session 2: create seedthermal/phenotype.py, then scripts/validate_flir.py
```

When `validate_flir.py` prints real min/max/mean for your JPG, you have crossed from “setup” into “building” — everything after that extends the same pattern: **one function, test it, then the next.**

---

## Related docs (add later)

| File | Purpose |
|------|---------|
| `README.md` | Short install + run commands for lab mates |
| `docs/CAPTURE_SOP.md` | Printable bench checklist |
| `studies/tomato_2026/study_manifest.json` | Experiment description (MIAPPE-style) |

This guide is the learning path; `README.md` is the quick reference once the project feels familiar.
