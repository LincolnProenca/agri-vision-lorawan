"""Baseline frame-to-frame line-crossing grape bunch counter (YOLOv10/YOLO).

Kept for historical comparison against the YOLOv12 + ByteTrack + PolygonZone
pipeline (``src/vision/track_and_count.py``). Unlike ByteTrack, this baseline
uses naive centroid/corner proximity across consecutive frames, which is prone
to double-counting under camera shake, occlusion, or variable walking speed.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
from ultralytics import YOLO


def run_line_counter(
    weights_path: Path,
    source: str,
    confidence: float = 0.4,
    line_ratio: float = 0.5,
    distance_px: int = 10,
    target_class: int = 0,
    width: int = 640,
    height: int = 360,
) -> int:
    capture_source: int | str = int(source) if source.isdigit() else source
    cap = cv2.VideoCapture(capture_source)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video source: {source}")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    model = YOLO(str(weights_path))
    line_x = int(width * line_ratio)
    previous_detections: list[tuple[float, float, float, float]] = []
    count = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.resize(frame, (width, height))
            results = model(frame, verbose=False)
            annotated = results[0].plot()
            cv2.line(annotated, (line_x, 0), (line_x, height), (0, 255, 0), 2)

            current_detections: list[tuple[float, float, float, float]] = []
            for box in results[0].boxes:
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                if cls != target_class or conf < confidence:
                    continue

                x1, y1, x2, y2 = (float(v) for v in box.xyxy[0])
                center_x = (x1 + x2) / 2.0

                if center_x > line_x and (x1 < line_x or x2 < line_x):
                    is_new = all(
                        abs(x1 - px1) >= distance_px or abs(y1 - py1) >= distance_px
                        for px1, py1, _, _ in previous_detections
                    )
                    if is_new:
                        count += 1

                current_detections.append((x1, y1, x2, y2))

            previous_detections = current_detections
            cv2.putText(
                annotated,
                f"Count: {count}",
                (width - 170, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (255, 255, 255),
                2,
            )
            cv2.imshow("Baseline Line Counter", annotated)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return count


def main() -> None:
    parser = argparse.ArgumentParser(description="Baseline YOLO line-crossing counter.")
    parser.add_argument("--weights", type=Path, required=True, help="Path to YOLO .pt weights.")
    parser.add_argument("--source", type=str, default="0", help="Camera index or video path.")
    parser.add_argument("--conf", type=float, default=0.4, help="Confidence threshold.")
    parser.add_argument("--line-ratio", type=float, default=0.5, help="Vertical line X position ratio [0..1].")
    parser.add_argument("--distance-px", type=int, default=10, help="Naive deduplication threshold in pixels.")
    parser.add_argument("--class-id", type=int, default=0, help="Target class ID to count.")
    args = parser.parse_args()

    total = run_line_counter(
        weights_path=args.weights,
        source=args.source,
        confidence=args.conf,
        line_ratio=args.line_ratio,
        distance_px=args.distance_px,
        target_class=args.class_id,
    )
    print(f"Baseline count: {total}")


if __name__ == "__main__":
    main()
