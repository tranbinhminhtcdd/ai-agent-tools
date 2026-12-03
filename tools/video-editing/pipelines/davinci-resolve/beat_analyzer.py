#!/usr/bin/env python3
"""Portable audio beat, onset, and low-frequency bass peak detector for NLE timelines.

Computes kick/808 energy (30-130 Hz) and upper snare/vocal transients (1.5-6 kHz)
to produce frame-quantized JSON beat grids and prioritized Resolve timeline markers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


MARKER_COLORS = {
    5: "Red",     # Drop, hook entry, major section transition
    4: "Blue",    # Bar downbeat (Beat 1)
    3: "Cyan",    # Main beat grid (Beats 2/3/4)
    2: "Yellow",  # Vocal accent, SFX, micro snare hit
    1: "Cream",   # Tonal/Adjustment scene boundary
}


def compute_band_envelopes(path: str | Path, sr: int = 44100, hop_length: int = 256) -> dict[str, Any]:
    """Load audio and return time array plus kick (30-130 Hz) and snare (1.5-6 kHz) flux."""
    import librosa
    import numpy as np

    y, sample_rate = librosa.load(str(path), sr=sr, mono=True)
    spec = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop_length))
    freqs = librosa.fft_frequencies(sr=sample_rate, n_fft=2048)
    times = librosa.frames_to_time(np.arange(spec.shape[1]), sr=sample_rate, hop_length=hop_length)

    kick_band = spec[(freqs >= 30) & (freqs <= 130), :]
    snare_band = spec[(freqs >= 1500) & (freqs <= 6000), :]

    kick_env = kick_band.mean(axis=0) if kick_band.size else np.zeros(spec.shape[1])
    snare_env = snare_band.mean(axis=0) if snare_band.size else np.zeros(spec.shape[1])

    kick_flux = np.maximum(0.0, np.diff(kick_env, prepend=kick_env[:1]))
    snare_flux = np.maximum(0.0, np.diff(snare_env, prepend=snare_env[:1]))

    return {
        "y": y,
        "sr": sample_rate,
        "times": times,
        "kick": kick_env,
        "snare": snare_env,
        "kick_flux": kick_flux,
        "snare_flux": snare_flux,
    }


def snap_to_transient(
    target_sec: float,
    times: list[float] | Any,
    flux: list[float] | Any,
    max_shift_s: float = 0.045,
    min_flux: float = 1.0,
) -> float:
    """Snap a theoretical beat time within +/- max_shift_s to the strongest local flux peak."""
    best_idx = -1
    best_val = float("-inf")
    for idx, (t, f_val) in enumerate(zip(times, flux)):
        if target_sec - max_shift_s <= t <= target_sec + max_shift_s and f_val > best_val:
            best_val = float(f_val)
            best_idx = idx
    if best_idx >= 0 and best_val > min_flux:
        return float(times[best_idx])
    return float(target_sec)


def prioritize_markers(
    candidates: list[dict[str, Any]],
    start_frame: int = 86400,
    end_frame: int | None = None,
) -> dict[int, dict[str, Any]]:
    """Deduplicate timeline markers per frame, keeping the highest priority event."""
    markers: dict[int, dict[str, Any]] = {}
    for item in candidates:
        frame = int(item["frame"])
        if frame < start_frame:
            continue
        if end_frame is not None and frame > end_frame:
            continue
        prio = int(item.get("priority", 1))
        existing = markers.get(frame)
        if existing and existing["priority"] >= prio:
            continue
        markers[frame] = {
            "frame": frame,
            "priority": prio,
            "color": item.get("color") or MARKER_COLORS.get(prio, "Blue"),
            "name": str(item.get("name", f"Beat {frame}")),
            "note": str(item.get("note", "")),
        }
    return markers


def analyze_audio(
    path: str | Path,
    fps: float = 24.0,
    timeline_start_frame: int = 86400,
    audio_offset_frames: int = 0,
    bass_percentile: float = 82.0,
) -> dict[str, Any]:
    """Analyze audio into BPM, quantized beat frames, onset frames, and heavy bass hit frames."""
    import librosa
    import numpy as np

    env = compute_band_envelopes(path)
    y = env["y"]
    sr = env["sr"]
    times = env["times"]
    kick_flux = env["kick_flux"]

    tempo_arr, beat_idx = librosa.beat.beat_track(y=y, sr=sr, units="time")
    tempo = float(np.atleast_1d(tempo_arr)[0])
    onset_times = librosa.onset.onset_detect(y=y, sr=sr, units="time")

    base_frame = timeline_start_frame + audio_offset_frames
    beat_frames = sorted({base_frame + int(round(float(t) * fps)) for t in beat_idx})
    onset_frames = sorted({base_frame + int(round(float(t) * fps)) for t in onset_times})

    pos_flux = kick_flux[kick_flux > 0]
    thresh = float(np.percentile(pos_flux, bass_percentile)) if pos_flux.size else 0.0
    bass_hits: list[int] = []
    min_gap_frames = max(3, int(round(fps * 0.25)))
    last_f = -10_000
    for t_val, k_val in zip(times, kick_flux):
        if k_val >= thresh > 0:
            fr = base_frame + int(round(float(t_val) * fps))
            if fr - last_f >= min_gap_frames:
                bass_hits.append(fr)
                last_f = fr

    return {
        "tempo": round(tempo, 4),
        "fps": fps,
        "timeline_start_frame": timeline_start_frame,
        "audio_offset_frames": audio_offset_frames,
        "beat_frames": beat_frames,
        "onset_frames": onset_frames,
        "bass_hit_frames": bass_hits,
    }


def apply_markers_to_timeline(timeline: Any, markers_by_frame: dict[int, dict[str, Any]], tl_start_frame: int) -> int:
    """Write prioritized markers onto a Resolve Timeline using relative frame offsets."""
    written = 0
    for abs_frame in sorted(markers_by_frame):
        m = markers_by_frame[abs_frame]
        rel_frame = int(abs_frame) - int(tl_start_frame)
        if rel_frame < 0:
            continue
        if timeline.AddMarker(rel_frame, m["color"], m["name"], m["note"], 1):
            written += 1
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze audio beats and bass transients for Resolve timelines.")
    parser.add_argument("audio_path", help="Path to input WAV/MP3 audio file")
    parser.add_argument("--fps", type=float, default=24.0, help="Timeline frame rate (default: 24.0)")
    parser.add_argument("--start-frame", type=int, default=86400, help="Timeline start frame (default: 86400)")
    parser.add_argument("--offset-frames", type=int, default=0, help="Audio start offset relative to timeline start")
    parser.add_argument("--out", required=True, help="Output JSON path")
    args = parser.parse_args(argv)

    result = analyze_audio(
        args.audio_path,
        fps=args.fps,
        timeline_start_frame=args.start_frame,
        audio_offset_frames=args.offset_frames,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} (tempo={result['tempo']} BPM, beats={len(result['beat_frames'])}, bass_hits={len(result['bass_hit_frames'])})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
