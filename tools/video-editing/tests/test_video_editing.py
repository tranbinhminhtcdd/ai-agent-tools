#!/usr/bin/env python3
"""Unit tests for tools/video-editing modules (headless, CI-safe without Resolve GUI)."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parents[1]
RESOLVE_DIR = TOOL_DIR / "pipelines" / "davinci-resolve"
MOTION_DIR = TOOL_DIR / "pipelines" / "motion-graphics"

for p in (RESOLVE_DIR, MOTION_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import beat_analyzer  # noqa: E402
import frame_renderer  # noqa: E402
import fusion_fx  # noqa: E402
import otio_builder  # noqa: E402


class _MockPort:
    def __init__(self, owner: "_MockTool", name: str) -> None:
        self.owner = owner
        self.name = name

    def __repr__(self) -> str:
        return f"{self.owner.tool_id}.{self.name}"


class _MockTool:
    def __init__(self, tool_id: str) -> None:
        self.tool_id = tool_id
        self.Output = _MockPort(self, "Output")
        self.props: dict[str, object] = {}

    def __setattr__(self, key: str, value: object) -> None:
        if key in ("tool_id", "Output", "props", "input_history"):
            super().__setattr__(key, value)
        else:
            self.props[key] = value


class _MockSpline:
    def __init__(self) -> None:
        self.keyframes: dict[int, dict[int, float]] = {}

    def SetKeyFrames(self, mapping: dict[int, dict[int, float]]) -> None:
        self.keyframes = dict(mapping)


class _MockMediaOut(_MockTool):
    def __init__(self) -> None:
        object.__setattr__(self, "input_history", [])
        super().__init__("MediaOut")

    def __setattr__(self, key: str, value: object) -> None:
        if key == "Input":
            self.input_history.append(value)
        super().__setattr__(key, value)


class _MockComp:
    def __init__(self, render_start: int = 0, render_end: int = 19) -> None:
        self.render_start = render_start
        self.render_end = render_end
        self.min1 = _MockTool("MediaIn1")
        self.mout1 = _MockMediaOut()
        self.tools: list[_MockTool] = [self.min1, self.mout1]
        self.locks = 0
        self.unlocks = 0

    def GetAttrs(self) -> dict[str, int]:
        return {"COMPN_RenderStart": self.render_start, "COMPN_RenderEnd": self.render_end}

    def FindTool(self, name: str) -> object | None:
        if name == "MediaIn1":
            return self.min1
        if name == "MediaOut1":
            return self.mout1
        return None

    def FindToolByID(self, _tid: str) -> object | None:
        return None

    def AddTool(self, tid: str) -> _MockTool:
        t = _MockTool(tid)
        self.tools.append(t)
        return t

    def BezierSpline(self) -> _MockSpline:
        return _MockSpline()

    def Lock(self) -> None:
        self.locks += 1

    def Unlock(self) -> None:
        self.unlocks += 1


class _MockAdjItem:
    def __init__(self, dur: int = 20) -> None:
        self.comp = _MockComp(0, dur - 1)

    def GetName(self) -> str:
        return "MOCK_ADJ"

    def AddFusionComp(self) -> _MockComp:
        return self.comp


class TestOtioBuilder(unittest.TestCase):
    def test_sanitize_track_events_prevents_overlap_and_overrun(self) -> None:
        raw = [
            (20, 40, "WHIP_CUT", "clip_b", {"angle": 50}),
            (10, 25, "BASS_SLAM", "clip_a", {"zoom": 1.2}),
            (30, 35, "DUTCH_SNAP", "clip_dropped", {}),
            (95, 110, "FLASH_HIT", "clip_clamped", {}),
        ]
        clean = otio_builder.sanitize_track_events(raw, max_duration=100)
        self.assertEqual([(c[0], c[1], c[3]) for c in clean], [
            (10, 25, "clip_a"),
            (25, 40, "clip_b"),
            (95, 100, "clip_clamped"),
        ])

    def test_events_to_otio_children_fills_exact_gaps(self) -> None:
        proto = {
            "OTIO_SCHEMA": "Clip.2",
            "name": "Adjustment Clip",
            "source_range": {"duration": {"rate": 24.0, "value": 120.0}, "start_time": {"rate": 24.0, "value": 0.0}},
        }
        events = [(10, 22, "VSTREAK_90", "streak_10", {}), (30, 34, "NEG_STROBE", "inv_30", {})]
        ch = otio_builder.events_to_otio_children(events, proto, fps=24.0)
        self.assertEqual([x["OTIO_SCHEMA"] for x in ch], ["Gap.1", "Clip.2", "Gap.1", "Clip.2"])
        self.assertEqual([x["source_range"]["duration"]["value"] for x in ch], [10.0, 12.0, 8.0, 4.0])

    def test_unwrap_multicam_track_maps_subtrack_rate_cleanly(self) -> None:
        v1 = {
            "children": [
                {
                    "OTIO_SCHEMA": "Stack.1",
                    "name": "Project Multicam - CAM_B",
                    "source_range": {
                        "start_time": {"rate": 24.0, "value": 120.0},
                        "duration": {"rate": 24.0, "value": 24.0},
                    },
                    "children": [
                        {
                            "kind": "Video",
                            "children": [
                                {
                                    "OTIO_SCHEMA": "Gap.1",
                                    "source_range": {
                                        "start_time": {"rate": 25.0, "value": 0.0},
                                        "duration": {"rate": 25.0, "value": 100.0},
                                    },
                                },
                                {
                                    "OTIO_SCHEMA": "Clip.2",
                                    "name": "CAM_B.MP4",
                                    "source_range": {
                                        "start_time": {"rate": 25.0, "value": 1000.0},
                                        "duration": {"rate": 25.0, "value": 500.0},
                                    },
                                },
                            ],
                        }
                    ],
                }
            ]
        }
        out = otio_builder.unwrap_multicam_track(v1, timeline_fps=24.0)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["OTIO_SCHEMA"], "Clip.2")
        self.assertAlmostEqual(out[0]["source_range"]["start_time"]["value"], 1025.0)
        self.assertAlmostEqual(out[0]["source_range"]["duration"]["value"], 25.0)


class TestFusionFx(unittest.TestCase):
    def test_all_presets_wire_media_out_pre_and_post_lock(self) -> None:
        for preset in fusion_fx.FX_PRESETS:
            with self.subTest(preset=preset):
                adj = _MockAdjItem(dur=16)
                fusion_fx.wire_fusion_fx(adj, preset, {})
                comp = adj.comp
                self.assertEqual(comp.locks, comp.unlocks)
                if comp.locks > 0:
                    # Must bind MediaOut.Input both before Lock and after Unlock
                    self.assertGreaterEqual(len(comp.mout1.input_history), 2)
                else:
                    self.assertGreaterEqual(len(comp.mout1.input_history), 1)

    def test_unknown_preset_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            fusion_fx.wire_fusion_fx(_MockAdjItem(), "NONEXISTENT_FX", {})


class TestBeatAnalyzer(unittest.TestCase):
    def test_snap_to_transient_picks_peak_flux(self) -> None:
        times = [0.95, 0.99, 1.01, 1.03, 1.20]
        flux = [0.5, 2.0, 14.5, 3.0, 20.0]
        snapped = beat_analyzer.snap_to_transient(1.00, times, flux, max_shift_s=0.045)
        self.assertAlmostEqual(snapped, 1.01)

    def test_prioritize_markers_keeps_highest_priority(self) -> None:
        res = beat_analyzer.prioritize_markers(
            [
                {"frame": 86704, "priority": 3, "name": "Beat"},
                {"frame": 86704, "priority": 5, "name": "Hook Drop"},
                {"frame": 86399, "priority": 5, "name": "Before Start"},
            ],
            start_frame=86400,
        )
        self.assertEqual(list(res.keys()), [86704])
        self.assertEqual(res[86704]["color"], "Red")
        self.assertEqual(res[86704]["name"], "Hook Drop")


class TestMotionGraphics(unittest.TestCase):
    def test_easing_endpoints_and_even_dim(self) -> None:
        self.assertEqual(frame_renderer.clamp01(-0.5), 0.0)
        self.assertEqual(frame_renderer.clamp01(2.0), 1.0)
        self.assertEqual(frame_renderer.ease_out_cubic(0.0), 0.0)
        self.assertEqual(frame_renderer.ease_out_cubic(1.0), 1.0)
        self.assertEqual(frame_renderer.ease_in_out_cubic(0.5), 0.5)
        self.assertEqual(frame_renderer.even_dimension(1279), 1280)
        self.assertEqual(frame_renderer.even_dimension(1920), 1920)

    def test_vignette_scrim_if_pillow_available(self) -> None:
        if importlib.util.find_spec("PIL") and importlib.util.find_spec("numpy"):
            scrim = frame_renderer.make_vignette_scrim(320, 180)
            self.assertEqual(scrim.size, (320, 180))
            self.assertEqual(scrim.mode, "RGBA")


if __name__ == "__main__":
    unittest.main(verbosity=2)
