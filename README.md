# Agri-Vision LoRaWAN

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![YOLOv12](https://img.shields.io/badge/YOLOv12-Ultralytics-00B4D8)
![YOLOv11](https://img.shields.io/badge/YOLOv11-Ultralytics-26A69A)
![YOLOv10](https://img.shields.io/badge/YOLOv10-Baseline-5C6BC0)
![ByteTrack](https://img.shields.io/badge/Tracking-ByteTrack%20%2B%20Supervision-7C4DFF)
![LoRaWAN](https://img.shields.io/badge/Field%20IoT-LoRaWAN%20%2B%20MQTT-2E7D32)

End-to-end research project for automated vineyard monitoring combining **computer vision** (grape bunch detection/counting and fungal disease detection) with **field IoT telemetry** (star-topology LoRaWAN sensor network forwarding environmental data to the lab via MQTT).

---

## Overview

Manual yield estimation and disease scouting in vineyards are labor-intensive, slow, and prone to human error. Because fungal diseases such as **powdery mildew (*oídio*)** and **downy mildew (*míldio*)** spread rapidly under specific microclimate conditions (temperature, humidity, and light), pairing **automated visual inspection** with **continuous environmental sensing** enables faster agronomic decisions, targeted spraying, and more reliable yield forecasting.

**What this repository provides:**
- **YOLOv12 + ByteTrack + PolygonZone pipeline** for cumulative grape bunch counting on 4K vineyard video (`src/vision/track_and_count.py`).
- **Three-generation YOLO benchmark** (`YOLOv10n` baseline vs. COCO-pretrained `YOLOv11s` vs. 4-stage curriculum `YOLOv12s`).
- **Fungal disease detection proof of concept** (`Folha` vs. `Fungo` — powdery & downy mildew) with class-wise metrics, PR/F1 curves, and confusion-matrix error analysis.
- **GoPro field-capture utilities** and an edge **TFLite** inference prototype for Raspberry Pi / CPU deployment.
- **High-level architecture documentation** covering both the computer vision pipeline and the field LoRaWAN → aggregator → MQTT sensing layer.

---

## Architecture

The system integrates two streams converging at the lab: the **computer vision pipeline** and the **field environmental sensing network** (high-level overview in [`docs/iot-sensing-system.md`](docs/iot-sensing-system.md)).

```mermaid
flowchart LR
    subgraph Field["Vineyard (Field)"]
        GP["GoPro (4K / UDP Stream)"]
        S1["LoRaWAN Sensor Node 1<br/>(DHT22 / BMP280 / Soil)"]
        S2["LoRaWAN Sensor Node 2<br/>(ESP8266 Deep-Sleep)"]
        S3["LoRaWAN Sensor Node N<br/>(Weather Station)"]
        AGG["Aggregator Node<br/>(Farm Gateway)"]
    end

    subgraph Vision["Computer Vision Pipeline"]
        EXT["Frame Extraction<br/>& Dataset (Roboflow)"]
        TRN["Multi-Stage Training<br/>YOLOv10n / YOLOv11s / YOLOv12s"]
        CNT["Inference + ByteTrack<br/>+ PolygonZone ROI"]
    end

    subgraph Lab["Lab"]
        MQTT["MQTT Broker"]
        BE["Ingestion Backend<br/>(FastAPI · RabbitMQ · MongoDB)"]
    end

    GP --> EXT --> TRN --> CNT
    GP -. "UDP Stream / Video" .-> CNT

    S1 -- "LoRa (Star)" --> AGG
    S2 -- "LoRa (Star)" --> AGG
    S3 -- "LoRa (Star)" --> AGG
    AGG -- "MQTT" --> MQTT --> BE
```

**Repository layout:**
- `notebooks/` — Training, evaluation, and tracking notebooks.
- `src/vision/` — Modular CLI scripts for ByteTrack counting, baseline line counter, fungal inference, TFLite edge inference, and frame extraction.
- `src/capture/` — Async GoPro USB/network controller and UDP webcam stream wrapper.
- `configs/` — YAML ROI tracking configuration and dataset metadata.
- `docs/` — Architecture, dataset lineage, full experimental log, and IoT sensing documentation.
- `results/` — Exported training logs (`results.csv`, `args.yaml`).

---

## Results

### 1. Grape Bunch Detection & Counting (`YOLOv10n` vs. `YOLOv11s` vs. `YOLOv12s`)

Three YOLO generations were evaluated on the target vineyard dataset (`cacho-roxo`), including a **4-stage transfer-learning curriculum** on Tesla T4 (`imgsz=640`, `batch=16`) for `YOLOv12s` (two runs: notebook `01` and a *turbo* run with `copy_paste=0.1`) and a **100-epoch** COCO-pretrained `YOLOv11s` run.

| Experiment | Model | Initialization | Dataset (Val) | ImgSz | Epochs | Precision | Recall | mAP@50 | mAP@50-95 |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Initial baseline | YOLOv10n | `yolov10n.pt` (COCO) | `cacho-roxo-1` (63 img) | 320 | 47/200\* | 0.671 | 0.616 | 0.668 | 0.375 |
| **Target (best mAP)** | **YOLOv11s** | **`yolo11s.pt` (COCO)** | **`cacho-roxo-2` (88 img)** | **640** | **100 (ep 48 / 68)\*\*** | **0.732** | **0.672** | **0.742** | **0.498** |
| YOLOv12s (nb) — Stage 1 | YOLOv12s | `yolov12s.yaml` (scratch) | `cacho-roxo-2` (88 img) | 640 | 30 | 0.670 | 0.648 | 0.701 | 0.430 |
| YOLOv12s (nb) — Stage 2 | YOLOv12s | Stage 1 `best.pt` | `LABINM` (88 img) | 640 | 30 | 0.780 | 0.804 | 0.863 | 0.698 |
| YOLOv12s (nb) — Stage 3 | YOLOv12s | Stage 2 `best.pt` | `grapes_dataset-1` (19 img) | 640 | 30 | 0.934 | 0.811 | 0.934 | 0.720 |
| YOLOv12s (nb) — Stage 4 | YOLOv12s | Stage 3 `best.pt` | `cacho-roxo-2` (88 img) | 640 | 15 | 0.700 | 0.655 | 0.713 | 0.453 |
| YOLOv12s (turbo) — Stage 3 | YOLOv12s | Stage 2 `best.pt` | `grapes_dataset-1` | 640 | 30 (ep 30) | 0.892 | 0.892 | **0.946** | **0.725** |
| YOLOv12s (turbo) — Stage 4 | YOLOv12s | Stage 3 `best.pt` | `cacho-roxo-3` | 640 | 15 (ep 14/15) | 0.680 | 0.665 | 0.714 | 0.443 |

*\*The YOLOv10n baseline accidentally ran on CPU (Intel Xeon 2.2 GHz) and was stopped at epoch 49/200; best checkpoint was at epoch 47.*  
*\*\*In `YOLOv11s` (`results/bunch_yolov11s/results.csv`), peak **mAP@50 = 0.742** occurred at epoch 48 (`mAP@50-95 = 0.482`) and peak **mAP@50-95 = 0.498** occurred at epoch 68 (`P = 0.729`, `R = 0.662`, `mAP@50 = 0.736`).*

> **Key engineering finding**: On the target vineyard domain (`cacho-roxo`), **COCO-pretrained `YOLOv11s`** outperformed **from-scratch 4-stage `YOLOv12s`** (`mAP@50`: **0.742 vs. 0.714**; `mAP@50-95`: **0.498 vs. 0.453**). Likely drivers: (1) COCO initialization + 100 continuous epochs on the target domain vs. from-scratch training without `FlashAttention` on T4, and (2) potential catastrophic forgetting across sequential fine-tunes before returning to the target set for only 15 epochs.

On an independent **test-split** evaluation via `supervision.metrics.MeanAveragePrecision` (YOLOv12s Stage 4, notebook `01`), the model reached **mAP@50 = 0.619**, **mAP@75 = 0.462**, and **mAP@50:95 = 0.411**, highlighting the scale gap: **mAP@50 = 0.71** for medium bunches vs. **0.55** for small bunches.

| YOLOv11s Curves (`cacho-roxo-2`, 100 ep) | YOLOv12s Turbo Curves (Stage 4) |
|---|---|
| ![YOLOv11s training curves](docs/assets/yolov11s_training_curves.png) | ![YOLOv12s turbo stage 4 curves](docs/assets/yolov12s_turbo_stage4_curves.png) |

| YOLOv12s Test mAP by Scale | 4K Field Tracking Frame |
|---|---|
| ![YOLOv12 mAP by scale](docs/assets/yolov12_map_plot.png) | ![YOLOv12 tracking frame](docs/assets/yolov12_tracking_frame.png) |

| Field Bunch Detection Sample | YOLOv12s Inference (`cacho-roxo`) |
|---|---|
| ![Field bunch counting](docs/assets/bunch_counting_field.png) | ![YOLOv12s inference sample](docs/assets/yolov12_inference_sample.png) |

---

### 2. Fungal Disease Detection (`YOLOv10n` — Powdery & Downy Mildew)

Trained at `imgsz=320`, `batch=32`, 101 logged epochs on a Tesla T4 GPU over **2,455 images** (train: 2,148 · valid: 204 · test: 103).

| Class | Val Images | Instances | Precision | Recall | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|---:|---:|
| `Folha` (leaf) | 204 | 209 | 0.953 | 0.961 | 0.978 | 0.867 |
| `Fungo` (fungus) | 204 | 1,689 | 0.601 | 0.491 | 0.520 | 0.274 |
| **All** | **204** | **1,898** | **0.777** | **0.726** | **0.749** | **0.570** |

> Peak across the 101-epoch log (`results/fungal_yolov10/results.csv`): **mAP@50 = 0.753** at epoch 90 (`P = 0.804`, `R = 0.713`, `mAP@50-95 = 0.584`), inference speed **1.7 ms/img** on Tesla T4 (`320×320`).

| Training Curves (`results.png`) | Normalized Confusion Matrix |
|---|---|
| ![Fungal training curves](docs/assets/fungal_training_curves.png) | ![Fungal confusion matrix](docs/assets/fungal_confusion_matrix.png) |

| Validation Predictions (`val_batch1_pred.jpg`) |
|---|
| ![Fungal validation predictions](docs/assets/fungal_val_predictions.jpg) |

*(Full experiment logs and metrics in [`docs/experiments.md`](docs/experiments.md).)*

---

## Technical Challenges

1. **Duplicate bunch counts under camera shake and occlusion**
   - *Problem*: The initial baseline (`line_counter_baseline.py`) relied on naive pixel proximity between consecutive frames, causing double-counting whenever camera motion or walking speed varied.
   - *Solution*: Replaced with **ByteTrack** + `supervision.PolygonZone` over the upper canopy band, deduplicating with a `counted_ids` set keyed by persistent `tracker_id` — also filtering out distant background vines in the lower frame.

2. **Small, dark, heavily occluded grape bunches in real lighting**
   - *Problem*: Purple grape bunches in deep shade blend into foliage and trunks, and the local dataset (`cacho-roxo`) is dominated by small/medium targets (`mAP@50 = 0.55` on *small* vs. `0.71` on *medium*; `Large = 0.00`).
   - *Solution*: Built a **4-stage transfer-learning curriculum** bridging two external grape datasets (`LABINM` and `grapes_dataset-1`) back to the target domain, and benchmarked it against a COCO-pretrained **YOLOv11s** baseline to avoid assuming newer = better without empirical validation.

3. **Tiny fungal lesions and domain shift (`Folha` vs. `Fungo`)**
   - *Problem*: The normalized confusion matrix showed **97% recall on `Folha`**, but only **48% on `Fungo`** (52% missed into background plus frequent background→Fungo false positives). Aggressive `300×300` *stretch* resizing degraded fine lesion texture and amplified domain shift between isolated lab leaves and field canopy.
   - *Solution*: Tracked per-class PR/F1 curves and confusion matrices to isolate the bottleneck and scope the next iteration (higher resolution, tiling, and *in-situ* sampling).

4. **Hardware constraints: FlashAttention & edge deployment**
   - *Problem*: YOLOv12 targets **FlashAttention**, which is unavailable on pre-Ampere GPUs such as Colab's Tesla T4 (Turing), and full PyTorch inference is too heavy for Raspberry Pi real-time use.
   - *Solution*: Validated training with the automatic `scaled_dot_product_attention` fallback and prototyped **TFLite** (`float16`/`float32`) inference for edge CPUs (`src/vision/tflite_inference.py`).

5. **Packaging research code into a reproducible pipeline**
   - *Problem*: Original experiments lived across standalone Colab notebooks, duplicated scripts, and large raw artifact directories.
   - *Solution*: Refactored the counting, fungal inference, TFLite, and frame-extraction flows into clean, YAML-configured CLI modules under `src/`, separated config/docs/results, and configured environment-variable loading via `.env.example`.

---

## What I'd do differently

- **Unified dataset & leakage-free splits**: Instead of sequential fine-tuning across heterogeneous datasets (risking catastrophic forgetting), merge all grape datasets under a single class schema (`grape_bunch`), use *letterbox* resizing instead of *stretch*, and split **by video/row** to prevent near-duplicate frames from leaking across train/val.
- **Higher resolution & tiling for fungal lesions**: Replace `300×300` with **640×640 or 1024×1024** plus tiled inference (e.g., SAHI), and split `powdery_mildew` vs. `downy_mildew` into separate classes instead of collapsing them into `Fungo`.
- **Count-level evaluation metrics**: Measure actual counting accuracy (MAE, MAPE, signed bias per row/video) against human ground truth rather than relying solely on frame-level mAP.
- **Experiment tracking & data versioning**: Adopt MLflow or Weights & Biases from day one (fixed seeds, versioned hyperparameters, latency/FPS logs) alongside DVC or Git LFS for datasets and checkpoints.
- **Automated tests & CI**: Add unit tests for ROI polygon scaling, YAML config loading, and frame extraction utilities.
- **Tighter vision–IoT fusion**: Define a unified JSON/MQTT event schema linking per-row visual counts and disease detections with microclimate windows (temperature, humidity, dew point) to trigger predictive disease-risk alerts.

---

## How to run

### 1. Setup & installation

```bash
git clone https://github.com/LincolnProenca/agri-vision-lorawan.git
cd agri-vision-lorawan

python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
# For YOLOv12 (upstream fork used in the notebooks):
pip install git+https://github.com/sunsmarterjie/yolov12.git
```

### 2. Environment variables (only needed to re-run training notebooks)

```bash
cp .env.example .env
# Set ROBOFLOW_API_KEY in .env
```

### 3. Bunch counting on video (YOLOv12 + ByteTrack + PolygonZone)

Place trained weights in `models/` (see [`models/README.md`](models/README.md)) and run:

```bash
python -m src.vision.track_and_count \
  --weights models/yolov12s_bunch_best.pt \
  --source data/videos/vineyard_sample.mp4 \
  --output outputs/counted.mp4 \
  --config configs/tracking_zone.yaml
```

### 4. Other utilities

```bash
# Extract video frames every 4 seconds for annotation
python -m src.vision.extract_frames --video data/videos/vineyard_sample.mp4 --output data/extracted_frames --interval 4.0

# Fungal disease inference (image, video, or webcam)
python -m src.vision.fungal_inference --weights models/yolov10_fungal_best.pt --source 0 --conf 0.25

# Baseline line-crossing counter (for comparison against ByteTrack)
python -m src.vision.line_counter_baseline --weights models/yolov10_bunch_field.pt --source 0

# Edge TFLite inference prototype
python -m src.vision.tflite_inference --model models/cachos_float16.tflite --source 0 --imgsz 320
```

### 5. Reproducing experiments via notebooks

1. [`notebooks/01_yolov12_bunch_training.ipynb`](notebooks/01_yolov12_bunch_training.ipynb) — 4-stage YOLOv12s training and `supervision` evaluation.
2. [`notebooks/02_yolov12_tracking_and_counting.ipynb`](notebooks/02_yolov12_tracking_and_counting.ipynb) — ByteTrack + PolygonZone counting pipeline.
3. [`notebooks/03_yolov10_bunch_baseline.ipynb`](notebooks/03_yolov10_bunch_baseline.ipynb) — YOLOv10n bunch-counting baseline.
4. [`notebooks/04_yolov10_fungal_detection.ipynb`](notebooks/04_yolov10_fungal_detection.ipynb) — YOLOv10n leaf & fungal disease detection.

---

## Additional Documentation

- [`docs/architecture.md`](docs/architecture.md) — Detailed end-to-end architecture.
- [`docs/datasets.md`](docs/datasets.md) — Dataset lineage, splits, preprocessing, and limitations.
- [`docs/experiments.md`](docs/experiments.md) — Full hyperparameters and metrics per experiment.
- [`docs/iot-sensing-system.md`](docs/iot-sensing-system.md) — High-level overview of the LoRaWAN field network, aggregator, and MQTT ingestion.
- [`src/capture/README.md`](src/capture/README.md) — GoPro capture and streaming utilities.
