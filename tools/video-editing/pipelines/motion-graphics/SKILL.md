---
name: motion-graphics
description: Generate deterministic 60fps data-driven motion graphics, composited photo scrims, and HUD videos via Pillow/NumPy piped to FFmpeg x264.
license: MIT
metadata:
  version: "1.0.0"
---

# Motion Graphics Pipeline

Stream 1920x1080 60fps RGB frames directly from Pillow/NumPy into an `ffmpeg` `libx264` stdin pipe—eliminating intermediate PNG disk bloat and ensuring smooth Ken Burns pan/zoom, cubic easing, and legibility scrims over real photo/video backgrounds.

## Module

- `frame_renderer.py`: Provides `clamp01`, `progress`, `ease_out_cubic`, `ease_in_out_cubic`, `make_vignette_scrim` (asymmetric clarity windows so background subjects remain visible behind HUD panels), and `stream_encode_mp4`.

## Design & QA Checklist

1. Pre-scale high-resolution photo backgrounds once to an even `16:9` master canvas (e.g. `2240x1260`) before subtle Ken Burns zoom (`1.00 -> 1.08`) so frames never jitter on fractional pixels.
2. Render subtle frosted glass scrims (`alpha ~0.36..0.88`) with higher contrast behind typography and clearer windows over visual focal areas.
3. Verify rendered MP4 duration, stream resolution (`1920x1080`, even dimensions), and extracted contact frames across intro/mid/peak timestamps before delivery.
