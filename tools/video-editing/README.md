# Video Editing (`tools/video-editing`)

Unified video production and editing toolkit for AI agents. Consolidates NLE timeline scripting (DaVinci Resolve + OTIO + Fusion), programmatic FFmpeg motion graphics, headless CDP webapp screencasting, and multi-rung explainer video generation into one clean, extensible hierarchy.

## Directory Layout

```text
tools/video-editing/
├── LICENSE
├── README.md
├── SKILL.md
├── requirements.txt
├── pipelines/
│   ├── davinci-resolve/      # Beat detection, OTIO Multicam unwrapping, Fusion Adjustment VFX
│   ├── motion-graphics/      # Easing math, scrim compositing, raw RGB -> libx264 FFmpeg pipe
│   ├── screencast-capture/   # Headless Chrome CDP Page.startScreencast recorder
│   └── explainer-video/      # Four-rung educational explainer pipeline
├── references/
│   ├── audio-beat-sync-spec.md
│   ├── davinci-resolve-api-notes.md
│   └── video-ai-research.md
├── scripts/
│   └── public_hygiene_check.py
└── tests/
    └── test_video_editing.py
```

## Quick Validation

```bash
python3 tools/video-editing/scripts/public_hygiene_check.py
python3 -m unittest discover -s tools/video-editing/tests -v
python3 -m py_compile \
  tools/video-editing/pipelines/davinci-resolve/*.py \
  tools/video-editing/pipelines/motion-graphics/*.py \
  tools/video-editing/pipelines/screencast-capture/scripts/*.py \
  tools/video-editing/tests/*.py
```

## Extending

Add new engines under `pipelines/<engine-name>/` with a focused `SKILL.md` and importable Python modules, then register unit coverage in `tests/test_video_editing.py`. Every pipeline should stay strictly portable (CLI arguments or config files, no hardcoded local paths or project identifiers).

## License

MIT — see [LICENSE](LICENSE).
