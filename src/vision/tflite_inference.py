"""Edge-deployment prototype running exported TFLite models on Raspberry Pi / CPU.

Supports both ``float16`` and ``float32`` TensorFlow Lite artifacts exported via
Ultralytics (``model.export(format="tflite")``). Refactored from early edge
benchmarking scripts.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
from ultralytics import YOLO


def run_tflite_stream(model_path: Path, source: str, confidence: float = 0.4, imgsz: int = 320) -> None:
    if not model_path.exists():
        raise FileNotFoundError(f"TFLite model not found: {model_path}")

    model = YOLO(str(model_path))
    capture_source: int | str = int(source) if source.isdigit() else source
    cap = cv2.VideoCapture(capture_source)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open source: {source}")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            t0 = time.perf_counter()
            results = model(frame, imgsz=imgsz, conf=confidence, verbose=False)
            latency_ms = (time.perf_counter() - t0) * 1000.0
            fps = 1000.0 / latency_ms if latency_ms > 0 else 0.0

            annotated = results[0].plot()
            cv2.putText(
                annotated,
                f"TFLite {latency_ms:.1f} ms ({fps:.1f} FPS)",
                (16, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2,
            )
            cv2.imshow("Edge TFLite Inference", annotated)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark/run TFLite YOLO inference on edge CPU.")
    parser.add_argument("--model", type=Path, required=True, help="Path to exported .tflite model.")
    parser.add_argument("--source", type=str, default="0", help="Camera index or video path.")
    parser.add_argument("--conf", type=float, default=0.4, help="Confidence threshold.")
    parser.add_argument("--imgsz", type=int, default=320, help="Inference image size.")
    args = parser.parse_args()

    run_tflite_stream(args.model, args.source, confidence=args.conf, imgsz=args.imgsz)


if __name__ == "__main__":
    main()
