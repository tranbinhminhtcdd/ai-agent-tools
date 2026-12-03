---
name: video-editing
description: Unified AI agent video production suite covering DaVinci Resolve timeline/VFX automation, programmatic FFmpeg motion graphics, headless webapp screencasts, and four-rung explainer videos.
license: MIT
metadata:
  version: "1.0.0"
---

# Video Editing

A modular, multi-level video production toolkit organized by rendering engine and workflow stage. Pick the pipeline matching your target output rather than ad-hoc scripts.

## Pipeline Routing

| Pipeline | Use when | Entry point |
|---|---|---|
| **DaVinci Resolve NLE & VFX** | Automating multi-track NLE edits, audio-beat marker analysis, Multicam OTIO unwrapping, or keyframed Fusion Adjustment Clip VFX (`V2`/`V3`/`V4`) | `pipelines/davinci-resolve/SKILL.md` |
| **Motion Graphics** | Rendering deterministic 60fps data charts, kinetic typography, or composited HUD overlays directly to MP4 via FFmpeg pipes | `pipelines/motion-graphics/SKILL.md` |
| **Screencast Capture** | Recording clean browser-surface app demos via headless Chrome CDP (`Page.startScreencast`) without window chrome | `pipelines/screencast-capture/SKILL.md` |
| **Explainer Video** | Teaching technical concepts step-by-step via controlled prose, diagrams, interactive HTML, and narrated video | `pipelines/explainer-video/SKILL.md` |

## Shared References

- Beat quantization & pacing curves: `references/audio-beat-sync-spec.md`
- DaVinci Resolve OTIO, Multicam & Fusion cache rules: `references/davinci-resolve-api-notes.md`
- Literature survey on AI video editing, shot detection & AV sync: `references/video-ai-research.md`

## Non-Negotiable Quality Gates

1. **Non-destructive timeline edits**: Build VFX and tonal shifts (e.g., isolated black-and-white scenes) strictly on overlay Adjustment Clip tracks (`V2`/`V3`/`V4`) rather than mutating source `V1` clips or global color grades unless requested.
2. **Audio sync first**: Compute beat grids and low-frequency kick/808 onsets before placing cuts or transient VFX hits.
3. **Visual frame verification**: Never assume an edit or render succeeded from script exit code alone—export rendered test frames / video segments and inspect them visually before delivery.
4. **Public hygiene**: Keep all scripts free of personal paths, local machine usernames, and client project identifiers; validate with `scripts/public_hygiene_check.py`.
