#!/usr/bin/env python3
"""OpenTimelineIO (OTIO) helpers for non-destructive NLE overlay tracks and Multicam unwrapping."""

from __future__ import annotations

import copy
from typing import Any


def make_gap(duration_frames: int | float, fps: float = 24.0) -> dict[str, Any]:
    """Return an OTIO Gap.1 object spanning duration_frames at fps."""
    return {
        "OTIO_SCHEMA": "Gap.1",
        "metadata": {},
        "name": "",
        "source_range": {
            "OTIO_SCHEMA": "TimeRange.1",
            "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": float(duration_frames)},
            "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": 0.0},
        },
        "effects": [],
        "markers": [],
        "enabled": True,
    }


def make_adjustment_clip(proto_clip: dict[str, Any], name: str, duration_frames: int | float) -> dict[str, Any]:
    """Clone an exported Adjustment Clip OTIO prototype to a specific name and frame duration."""
    clip = copy.deepcopy(proto_clip)
    clip["name"] = name
    clip["source_range"]["duration"]["value"] = float(duration_frames)
    clip["source_range"]["start_time"]["value"] = 0.0
    return clip


def sanitize_track_events(
    events: list[tuple[int, int, str, str, dict[str, Any]]],
    max_duration: int,
) -> list[tuple[int, int, str, str, dict[str, Any]]]:
    """Sort events and clamp boundaries so zero Adjustment Clips overlap or overrun timeline end.

    Each event tuple is ``(start_rel, end_rel, fx_type, clip_name, kwargs_dict)``.
    """
    ordered = sorted(events, key=lambda x: (x[0], x[1]))
    clean: list[tuple[int, int, str, str, dict[str, Any]]] = []
    cursor = 0
    for start, end, fx_type, name, params in ordered:
        s = max(int(start), cursor)
        e = min(int(end), int(max_duration))
        if e <= s:
            continue
        clean.append((s, e, fx_type, name, dict(params)))
        cursor = e
    return clean


def events_to_otio_children(
    events: list[tuple[int, int, str, str, dict[str, Any]]],
    adj_proto: dict[str, Any],
    fps: float = 24.0,
) -> list[dict[str, Any]]:
    """Convert non-overlapping ``(start_rel, end_rel, fx_type, name, kw)`` events into OTIO Gap + Clip children."""
    children: list[dict[str, Any]] = []
    cursor = 0
    for start, end, _fx_type, name, _kw in events:
        if start > cursor:
            children.append(make_gap(start - cursor, fps=fps))
        children.append(make_adjustment_clip(adj_proto, name, end - start))
        cursor = end
    return children


def unwrap_multicam_track(v1_track: dict[str, Any], timeline_fps: float = 24.0) -> list[dict[str, Any]]:
    """Resolve Resolve-exported ``Stack.1`` Multicam containers into direct active-angle ``Clip.2`` items.

    Allows clean ``ImportTimelineFromFile`` reconstruction with ``importSourceClips=False``
    so multi-track Adjustment Clip timelines preserve exact V1 cut cadence and camera angles.
    """
    unwrapped: list[dict[str, Any]] = []
    for idx, node in enumerate(v1_track.get("children", [])):
        if node.get("OTIO_SCHEMA") != "Stack.1":
            unwrapped.append(copy.deepcopy(node))
            continue

        stack_name = node.get("name", "")
        target_angle = stack_name.split(" - ", 1)[1] if " - " in stack_name else stack_name
        sr = node["source_range"]
        stack_start = float(sr["start_time"]["value"])
        stack_dur = float(sr["duration"]["value"])

        chosen = None
        for sub_tr in node.get("children", []):
            if sub_tr.get("kind") != "Video":
                continue
            cur_tl = 0.0
            for item in sub_tr.get("children", []):
                isr = item["source_range"]
                irate = float(isr["duration"]["rate"])
                idur_tl = float(isr["duration"]["value"]) * (timeline_fps / irate)
                item_start = cur_tl
                item_end = cur_tl + idur_tl

                if item.get("OTIO_SCHEMA") == "Clip.2":
                    iname = item.get("name", "")
                    if iname.startswith(target_angle) or target_angle in iname:
                        if item_start <= stack_start + 0.5 and item_end >= stack_start + stack_dur - 0.5:
                            offset_tl = stack_start - item_start
                            clip_copy = copy.deepcopy(item)
                            clip_copy["source_range"]["start_time"]["value"] = (
                                float(isr["start_time"]["value"]) + offset_tl * (irate / timeline_fps)
                            )
                            clip_copy["source_range"]["duration"]["value"] = stack_dur * (irate / timeline_fps)
                            chosen = clip_copy
                            break
                cur_tl += idur_tl
            if chosen is not None:
                break

        if chosen is None:
            raise RuntimeError(f"Failed to resolve Multicam item #{idx}: {stack_name!r}")
        unwrapped.append(chosen)

    return unwrapped
