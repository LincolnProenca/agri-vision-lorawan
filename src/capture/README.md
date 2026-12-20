# Capture Utilities (GoPro)

Utilities for acquiring vineyard video and imagery using GoPro cameras mounted for field collection.

- [`gopro_controller.py`](gopro_controller.py): Async library (`aiohttp` / `asyncio`) for USB/network discovery, recording control, photo capture, media download, and webcam mode (`ffmpeg` / `v4l2`).
- [`gopro_webcam.py`](gopro_webcam.py): Lightweight synchronous wrapper exposing a UDP stream (`udp://@0.0.0.0:8554`) for real-time OpenCV inference pipelines.

> **Environment note**: Interface discovery (`ip -4`) and virtual video device exposure (`v4l2 /dev/video42`) target Linux hosts (e.g., Raspberry Pi or Linux field laptop with `ffmpeg` installed).
