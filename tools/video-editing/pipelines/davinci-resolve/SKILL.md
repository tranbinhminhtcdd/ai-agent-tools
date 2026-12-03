---
name: davinci-resolve
description: Automate DaVinci Resolve timelines, audio-beat marker analysis, Multicam OTIO unwrapping, and GPU Fusion Adjustment Clip VFX layers.
license: MIT
metadata:
  version: "1.0.0"
---

# DaVinci Resolve Pipeline

Automate high-tempo music video and recap edits in DaVinci Resolve while keeping original camera cuts (`V1`), source field audio (`A1`), and user color grades completely untouched.

## Modules

- `beat_analyzer.py`: Extracts BPM, beat frames, onset frames, and low-frequency (`30–130 Hz`) bass/808 hits with `librosa`, plus prioritized marker placement (`Red` drop > `Blue` downbeat > `Cyan` beat > `Yellow` accent > `Cream` tonal boundary).
- `otio_builder.py`: Manipulates exported `.otio` timelines—sanitizes overlapping events per track, converts frame-accurate Adjustment Clip ranges into Gap/Clip sequences, and unwraps `Stack.1` Multicam cuts back into direct `Clip.2` items for clean OTIO import with `importSourceClips=False`.
- `fusion_fx.py`: Builds keyframed GPU Fusion compositions inside Edit-page Adjustment Clips (`VSTREAK_90`, `NEG_STROBE`, `PRISM_RGB`, `BASS_SLAM`, `WHIP_CUT`, `DUTCH_SNAP`, `FLASH_HIT`, `BLACKOUT`, `CRASH_BUILD`, `BW_SCENE`) using safe pre/post-Lock `MediaOut` wiring.

## Standard Build Sequence

1. Export the reference timeline via `timeline.Export(..., resolve.EXPORT_OTIO)` and capture an `Adjustment Clip` OTIO prototype from a throwaway empty timeline (delete scratch timeline afterwards).
2. Analyze the master audio (`beat_analyzer.py audio.wav --fps 24 --out beats.json`) to pinpoint kick drops and snare transients.
3. Build overlay Adjustment Clip tracks (`V2` kinetic transforms, `V3` streaks/strobes/prisms, `V4` isolated B&W scenes) using `otio_builder.sanitize_track_events` + `otio_builder.events_to_otio_children`.
4. Import into a new timeline with `importSourceClips=False` and `sourceClipsFolders` spanning the project's Media Pool folders, then copy any existing Color grades from source `V1` via `CopyGrades`.
5. Wire each Adjustment Clip's Fusion comp via `fusion_fx.wire_fusion_fx`, verify zero disconnected `MediaOut` nodes, and visually inspect exported stills plus a short `StartRendering` verification clip.
