# Experiment Log

Consolidated record of all training and evaluation runs documented in the notebooks and saved logs (`results/`).

## 1. Grape Bunch Detection — `YOLOv10n` vs. `YOLOv11s` vs. `YOLOv12s`

### 1.1 `YOLOv11s` (Best target-domain result on `cacho-roxo`)

**Artifacts**: [`results/bunch_yolov11s/args.yaml`](../results/bunch_yolov11s/args.yaml) · [`results/bunch_yolov11s/results.csv`](../results/bunch_yolov11s/results.csv)  
**Config**: `yolo11s.pt` (COCO-pretrained), `cacho-roxo-2`, `imgsz=640`, `batch=16`, `epochs=100`, `copy_paste=0.0`, `amp=True`, `seed=0`.

| Milestone | Epoch | Precision | Recall | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|---:|
| Best `mAP@50` | 48 | 0.732 | 0.672 | **0.742** | 0.482 |
| Best `mAP@50-95` | 68 | 0.729 | 0.662 | 0.736 | **0.498** |
| Final epoch | 100 | 0.740 | 0.655 | 0.733 | 0.487 |

| `YOLOv11s` Training Curves | `YOLOv11s` PR Curve |
|---|---|
| ![YOLOv11s curves](assets/yolov11s_training_curves.png) | ![YOLOv11s PR](assets/yolov11s_pr_curve.png) |

### 1.2 `YOLOv12s` Turbo — 4-Stage Curriculum (`copy_paste=0.1`)

**Artifacts**: [`results/bunch_yolov12s_turbo/`](../results/bunch_yolov12s_turbo/)  
**Config**: `yolov12s.yaml` (from scratch), `imgsz=640`, `batch=16`, `copy_paste=0.1`, `copy_paste_mode=flip`, `amp=True`.

| Stage | Dataset | Epochs | Best mAP@50 (ep) | Best mAP@50-95 (ep) | Final P / R |
|---|---|---:|---:|---:|---:|
| 1 | `cacho-roxo-2` | 30 | 0.686 (28) | 0.419 (29) | 0.692 / 0.617 |
| 2 | `LABINM` | 30 | 0.862 (27) | 0.693 (30) | 0.797 / 0.778 |
| 3 | `grapes_dataset-1` | 30 | **0.946 (30)** | **0.725 (30)** | 0.892 / 0.892 |
| 4 | `cacho-roxo-3` | 15 | 0.714 (14) | 0.443 (15) | 0.689 / 0.650 |

| `YOLOv12s` Turbo Curves (Stage 4) | Normalized Confusion Matrix (Stage 4) |
|---|---|
| ![YOLOv12s turbo curves](assets/yolov12s_turbo_stage4_curves.png) | ![YOLOv12s turbo CM](assets/yolov12s_turbo_stage4_cm.png) |

### 1.3 `YOLOv12s` (Notebook `01`) — 4-Stage Curriculum

**Notebook**: [`notebooks/01_yolov12_bunch_training.ipynb`](../notebooks/01_yolov12_bunch_training.ipynb)  
**Environment**: Google Colab · NVIDIA Tesla T4 (15 GB) · Python 3.11.11 · PyTorch 2.5.1+cu124 · Ultralytics 8.3.63 (`sunsmarterjie/yolov12`)  
**Architecture**: `YOLOv12s` — 465 layers (352 fused), **9,231,267 fused parameters**, **21.2 GFLOPs**, stripped checkpoint `18.9 MB`  
**Runtime note**: `FlashAttention` unavailable on Turing (T4); automatic fallback to `scaled_dot_product_attention`.  
**Hyperparameters**: `imgsz=640`, `batch=16`, `AdamW(lr=0.002, momentum=0.9)` via `optimizer=auto`.

| Stage | Initial Checkpoint | Dataset | Epochs | Time | Precision | Recall | mAP@50 | mAP@50-95 | Inf. (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `yolov12s.yaml` (scratch) | `cacho-roxo-2` | 30 | 0.214 h | 0.670 | 0.648 | 0.701 | 0.430 | 6.4 |
| 2 | Stage 1 `best.pt` | `LABINM` | 30 | 0.451 h | 0.780 | 0.804 | 0.863 | 0.698 | 5.8 |
| 3 | Stage 2 `best.pt` | `grapes_dataset-1` | 30 | 0.069 h | 0.934 | 0.811 | 0.934 | 0.720 | 6.0 |
| 4 | Stage 3 `best.pt` | `cacho-roxo-2` | 15 | 0.109 h | 0.700 | 0.655 | 0.713 | 0.453 | 11.0 |

#### Independent Test-Split Evaluation (`supervision.metrics.MeanAveragePrecision`)

Evaluating Stage 4 on the held-out test split:
- **Overall**: `mAP@50 = 0.619` · `mAP@75 = 0.462` · `mAP@50:95 = 0.411`
- **Small**: `mAP@50 = 0.55` · `mAP@75 = 0.39` · `mAP@50:95 = 0.35`
- **Medium**: `mAP@50 = 0.71` · `mAP@75 = 0.63` · `mAP@50:95 = 0.54`
- **Large**: `0.00` (no representative large-scale instances in the test split)

![YOLOv12s mAP by scale](assets/yolov12_map_plot.png)

## 2. Bunch Baseline — `YOLOv10n`

**Notebook**: [`notebooks/03_yolov10_bunch_baseline.ipynb`](../notebooks/03_yolov10_bunch_baseline.ipynb)  
**Architecture**: `YOLOv10n` — 385 layers, 2,707,430 params, 8.4 GFLOPs  
**Config**: `imgsz=320`, `batch=32`, `epochs=200` (ran on CPU Intel Xeon 2.20 GHz; stopped at epoch 49/200)  
**Best observed epoch (47/200, 63 val / 1,193 instances)**: `P = 0.671` · `R = 0.616` · `mAP@50 = 0.668` · `mAP@50-95 = 0.375`

## 3. Fungal Disease Detection — `YOLOv10n`

**Notebook**: [`notebooks/04_yolov10_fungal_detection.ipynb`](../notebooks/04_yolov10_fungal_detection.ipynb)  
**Environment**: Google Colab · NVIDIA Tesla T4 · PyTorch 2.3.1+cu121 · Ultralytics 8.1.34 (`THU-MIG/yolov10`)  
**Architecture**: `YOLOv10n` — 285 fused layers, 2,695,196 params, 8.2 GFLOPs  
**Config & logs**: [`results/fungal_yolov10/args.yaml`](../results/fungal_yolov10/args.yaml) · [`results/fungal_yolov10/results.csv`](../results/fungal_yolov10/results.csv) (101 epochs)

### Per-Class Validation Results (204 images, 1,898 instances)

| Class | Instances | Precision | Recall | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|---:|
| `Folha` (leaf) | 209 | 0.953 | 0.961 | 0.978 | 0.867 |
| `Fungo` (fungus) | 1,689 | 0.601 | 0.491 | 0.520 | 0.274 |
| **All** | **1,898** | **0.777** | **0.726** | **0.749** | **0.570** |

Peak across 101 epochs: Epoch 90 — `P = 0.804`, `R = 0.713`, `mAP@50 = 0.7528`, `mAP@50-95 = 0.5843` (`best mAP@50-95 = 0.5868` at epoch 1).

| Precision-Recall Curve | F1 Curve |
|---|---|
| ![PR curve](assets/fungal_pr_curve.png) | ![F1 curve](assets/fungal_f1_curve.png) |

| Ground Truth (`val_batch1_labels.jpg`) | Predictions (`val_batch1_pred.jpg`) |
|---|---|
| ![Labels](assets/fungal_val_labels.jpg) | ![Predictions](assets/fungal_val_predictions.jpg) |

## 4. Temporal Tracking & Counting

**Notebook**: [`notebooks/02_yolov12_tracking_and_counting.ipynb`](../notebooks/02_yolov12_tracking_and_counting.ipynb)  
**CLI script**: [`src/vision/track_and_count.py`](../src/vision/track_and_count.py)  
**Fused model**: `YOLOv12s` — 376 layers, 9,074,595 params, 19.3 GFLOPs  
**Strategy**: `ByteTrack` + `PolygonZone` (`[[0,0], [3840,0], [3840,900], [0,900]]` on 4K video) + `counted_ids` set for duplicate-free cumulative counting.
