"""Fungal disease detection inference script (Folha / Fungo — Oidium & Downy Mildew).

Refactored from the legacy prototype scripts in ``FazendaVisao/testes/``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2
from ultralytics import YOLO


def run_inference(weights_path: Path, source: str, confidence: float = 0.25, save_path: Path | None = None) -> None:
    if not weights_path.exists():
        raise FileNotFoundError(f"Model weights not found: {weights_path}")

    model = YOLO(str(weights_path))
    source_path = Path(source)

    # Single-image inference path
    if source_path.exists() and source_path.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
        results = model.predict(str(source_path), conf=confidence)
        annotated = results[0].plot()
        if save_path is not None:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(save_path), annotated)
            print(f"Saved annotated image to {save_path}")
        else:
            cv2.imshow("Fungal Detection", annotated)
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        return

    # Stream / webcam / video inference path
    capture_source: int | str = int(source) if source.isdigit() else source
    cap = cv2.VideoCapture(capture_source)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open source: {source}")

    writer = None
    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        writer = cv2.VideoWriter(str(save_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            results = model(frame, conf=confidence, verbose=False)
            annotated = results[0].plot()
            if writer is not None:
                writer.write(annotated)
            else:
                cv2.imshow("Fungal Detection", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        cap.release()
        if writer is not None:
            writer.release()
        cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run grapevine fungal disease detection.")
    parser.add_argument("--weights", type=Path, required=True, help="Path to trained fungal YOLO .pt weights.")
    parser.add_argument("--source", type=str, default="0", help="Image path, video path, or camera index.")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold.")
    parser.add_argument("--save", type=Path, default=None, help="Optional output path for annotated image/video.")
    args = parser.parse_args()

    run_inference(args.weights, args.source, confidence=args.conf, save_path=args.save)


if __name__ == "__main__":
    main()
