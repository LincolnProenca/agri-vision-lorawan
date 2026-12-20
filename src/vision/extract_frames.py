"""Extract periodic frames from vineyard field videos for dataset annotation."""

from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def extract_frames(video_path: Path, output_dir: Path, interval_seconds: float = 4.0) -> int:
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frame_interval = max(1, int(round(fps * interval_seconds)))

    frame_idx = 0
    saved_count = 0
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % frame_interval == 0:
                out_file = output_dir / f"{video_path.stem}_frame_{frame_idx:06d}.jpg"
                cv2.imwrite(str(out_file), frame)
                saved_count += 1
            frame_idx += 1
    finally:
        cap.release()

    return saved_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract frames from video at a fixed time interval.")
    parser.add_argument("--video", type=Path, required=True, help="Input video path.")
    parser.add_argument("--output", type=Path, default=Path("data/extracted_frames"), help="Output directory.")
    parser.add_argument("--interval", type=float, default=4.0, help="Seconds between extracted frames.")
    args = parser.parse_args()

    count = extract_frames(args.video, args.output, interval_seconds=args.interval)
    print(f"Extracted {count} frames to {args.output}")


if __name__ == "__main__":
    main()
