"""YOLOv12 + ByteTrack + PolygonZone cumulative grape bunch counting pipeline.

Refactored from ``notebooks/02_yolov12_tracking_and_counting.ipynb`` into a
reproducible CLI script suitable for batch evaluation on vineyard video footage.

Usage:
    python -m src.vision.track_and_count \
        --weights models/yolov12s_bunch_best.pt \
        --source path/to/vineyard.mp4 \
        --output outputs/counted.mp4 \
        --config configs/tracking_zone.yaml
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
import supervision as sv
import yaml
from tqdm import tqdm
from ultralytics import YOLO


def load_tracking_config(config_path: Path | None) -> dict:
    """Load ROI polygon and runtime parameters from a YAML configuration file."""
    defaults = {
        "confidence": 0.25,
        "iou": 0.7,
        "class_ids": [0],
        "polygon": [[0, 0], [3840, 0], [3840, 900], [0, 900]],
    }
    if config_path is None:
        return defaults
    with config_path.open("r", encoding="utf-8") as fh:
        loaded = yaml.safe_load(fh) or {}
    defaults.update(loaded)
    return defaults


def scale_polygon(
    polygon: Iterable[Iterable[float]],
    frame_width: int,
    frame_height: int,
    ref_width: int | None = None,
    ref_height: int | None = None,
) -> np.ndarray:
    """Return polygon vertices as int32 array, scaling when reference dims are provided."""
    pts = np.asarray(list(polygon), dtype=np.float32)
    if ref_width and ref_height and (ref_width != frame_width or ref_height != frame_height):
        pts[:, 0] *= frame_width / ref_width
        pts[:, 1] *= frame_height / ref_height
    pts[:, 0] = np.clip(pts[:, 0], 0, frame_width)
    pts[:, 1] = np.clip(pts[:, 1], 0, frame_height)
    return pts.astype(np.int32)


def run_counting_pipeline(
    weights_path: Path,
    source_path: Path,
    output_path: Path,
    polygon_pts: np.ndarray,
    confidence: float = 0.25,
    iou: float = 0.7,
    class_ids: list[int] | None = None,
) -> int:
    """Track grape bunches across a video and count unique IDs entering the ROI zone."""
    if not weights_path.exists():
        raise FileNotFoundError(f"Model weights not found: {weights_path}")
    if not source_path.exists():
        raise FileNotFoundError(f"Source video not found: {source_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(weights_path))
    model.fuse()
    class_names = model.model.names

    video_info = sv.VideoInfo.from_video_path(str(source_path))
    frame_generator = sv.get_video_frames_generator(str(source_path))

    tracker = sv.ByteTrack()
    zone = sv.PolygonZone(polygon=polygon_pts)

    box_annotator = sv.BoxAnnotator(thickness=3)
    label_annotator = sv.LabelAnnotator(text_scale=0.8)
    zone_annotator = sv.PolygonZoneAnnotator(
        zone=zone,
        thickness=3,
        text_thickness=3,
        text_scale=1.5,
    )

    counted_ids: set[int] = set()
    cumulative_count = 0

    with sv.VideoSink(str(output_path), video_info) as sink:
        for frame in tqdm(frame_generator, total=video_info.total_frames, desc="Counting"):
            results = model(frame, conf=confidence, iou=iou, verbose=False)
            detections = sv.Detections.from_ultralytics(results[0])

            if class_ids is not None and len(detections) > 0:
                mask = np.isin(detections.class_id, class_ids)
                detections = detections[mask]

            detections = tracker.update_with_detections(detections)
            in_zone = zone.trigger(detections=detections)

            if detections.tracker_id is not None:
                for idx, is_inside in enumerate(in_zone):
                    if is_inside:
                        tid = int(detections.tracker_id[idx])
                        if tid not in counted_ids:
                            counted_ids.add(tid)
                            cumulative_count += 1

            labels = [
                f"#{int(detections.tracker_id[i])} {class_names[int(detections.class_id[i])]} "
                f"{detections.confidence[i]:.2f}"
                if detections.tracker_id is not None
                else f"{class_names[int(detections.class_id[i])]} {detections.confidence[i]:.2f}"
                for i in range(len(detections))
            ]

            annotated = box_annotator.annotate(scene=frame.copy(), detections=detections)
            annotated = label_annotator.annotate(
                scene=annotated, detections=detections, labels=labels
            )
            annotated = zone_annotator.annotate(scene=annotated)

            cv2.putText(
                annotated,
                f"Cumulative Count: {cumulative_count}",
                (40, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.4,
                (0, 255, 0),
                3,
            )
            sink.write_frame(annotated)

    return cumulative_count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Track and count grape bunches using YOLOv12 + ByteTrack + PolygonZone."
    )
    parser.add_argument("--weights", type=Path, required=True, help="Path to trained YOLO .pt weights.")
    parser.add_argument("--source", type=Path, required=True, help="Path to input video file.")
    parser.add_argument("--output", type=Path, default=Path("outputs/counted.mp4"), help="Output annotated video path.")
    parser.add_argument("--config", type=Path, default=Path("configs/tracking_zone.yaml"), help="Tracking ROI YAML config.")
    parser.add_argument("--conf", type=float, default=None, help="Override confidence threshold.")
    parser.add_argument("--iou", type=float, default=None, help="Override NMS IoU threshold.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_tracking_config(args.config if args.config.exists() else None)
    video_info = sv.VideoInfo.from_video_path(str(args.source))

    ref = cfg.get("reference_resolution") or {}
    polygon_pts = scale_polygon(
        cfg["polygon"],
        frame_width=video_info.width,
        frame_height=video_info.height,
        ref_width=ref.get("width"),
        ref_height=ref.get("height"),
    )

    total = run_counting_pipeline(
        weights_path=args.weights,
        source_path=args.source,
        output_path=args.output,
        polygon_pts=polygon_pts,
        confidence=args.conf if args.conf is not None else float(cfg["confidence"]),
        iou=args.iou if args.iou is not None else float(cfg["iou"]),
        class_ids=cfg.get("class_ids"),
    )
    print(f"Done. Unique bunches counted: {total} | Output saved to: {args.output}")


if __name__ == "__main__":
    main()
