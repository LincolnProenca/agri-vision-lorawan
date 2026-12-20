# Datasets & Data Engineering

Raw datasets (images/labels) are **not versioned** in Git (see `.gitignore`). This document tracks lineage, splits, preprocessing, and known limitations.

## 1. Dataset Summary

| Dataset | Task | Classes | Splits (Images) | Val Instances | Notes |
|---|---|---|---|---:|---|
| `cacho-roxo` (v1) | Bunch detection | `cacho` | val=63 (1,546 files in archive) | 1,193 | Target vineyard dataset (YOLOv10n baseline) |
| `cacho-roxo` (v2 / v3) | Bunch detection | `cacho` | train=936 (36 bg), val=88 (2,150 files in v3) | 1,666 | Expanded target dataset (`YOLOv11s`, `YOLOv12s`) |
| `LABINM-grape-detection-danper` (v1) | Bunch detection | `grapeBunch` | val=88 | 621 | Public Roboflow dataset (Stage 2 transfer) |
| `grapes_dataset` (v1) | Bunch detection | `grapes` | val=19 | 37 | Public Roboflow dataset (Stage 3 transfer) |
| `fungal_detection` (v1) | Fungal detection | `Folha`, `Fungo` | train=2,148 · val=204 · test=103 (**2,455 total**) | 1,898 (209 leaf, 1,689 fungus) | Roboflow export (MIT), 3× offline aug |

## 2. Fungal Disease Dataset (`fungal_detection`)

Sanitized configuration: [`configs/datasets/fungal_detection.yaml`](../configs/datasets/fungal_detection.yaml).

**Export preprocessing:**
- Auto-orientation (EXIF stripped).
- Resize to **300×300 (stretch)**.

**Offline augmentation (3× per source image):**
- Horizontal flip (50%) and vertical flip (50%).
- Random 90° rotation (none, CW, CCW, 180°).
- Random crop (0–15%).
- Fine rotation (-15° to +15°) and shear (-10° to +10°).
- Gaussian blur (0–1.5 px) and salt-and-pepper noise (1% of pixels).

**Known limitations:**
- **Aspect-ratio distortion (*stretch*)**: Downscaling leaves to `300×300` stretched destroys fine lesion texture for powdery/downy mildew.
- **Scale & domain imbalance**: Leaves fill most of the frame (`AP@50 = 0.978`), while fungal lesions are tiny and low-contrast (`AP@50 = 0.520`). Many images are isolated leaves on uniform backgrounds, creating domain shift against real canopy footage.
- **Class granularity**: Powdery mildew and downy mildew are merged into a single `Fungo` class.

## 3. Field Frame Extraction

Frames from GoPro vineyard recordings were sampled periodically with [`src/vision/extract_frames.py`](../src/vision/extract_frames.py) (default 4-second interval to reduce temporal redundancy prior to labeling).
