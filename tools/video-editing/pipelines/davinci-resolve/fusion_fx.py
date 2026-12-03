#!/usr/bin/env python3
"""Modular GPU Fusion Adjustment Clip VFX builders for DaVinci Resolve."""

from __future__ import annotations

from typing import Any

FX_PRESETS = (
    "BW_SCENE",
    "VSTREAK_90",
    "NEG_STROBE",
    "PRISM_RGB",
    "FLASH_HIT",
    "BLACKOUT",
    "BASS_SLAM",
    "WHIP_CUT",
    "DUTCH_SNAP",
    "CRASH_BUILD",
)


def _find_media_nodes(comp: Any) -> tuple[Any, Any]:
    min1 = comp.FindTool("MediaIn1") or comp.FindToolByID("MediaIn")
    mout1 = comp.FindTool("MediaOut1") or comp.FindToolByID("MediaOut")
    if not min1 or not mout1:
        raise RuntimeError("Adjustment Clip comp missing MediaIn1 or MediaOut1")
    return min1, mout1


def wire_fusion_fx(adj_item: Any, fx_type: str, params: dict[str, Any] | None = None) -> None:
    """Create and wire a GPU Fusion composition inside a Resolve Adjustment Clip.

    Connects ``MediaOut1.Input`` BOTH before ``comp.Lock()`` and after ``comp.Unlock()``
    so Edit-page frame caches invalidate reliably on stills and QuickTime renders.
    """
    kw = params or {}
    comp = adj_item.AddFusionComp()
    if not comp:
        raise RuntimeError(f"AddFusionComp failed for item {adj_item.GetName()!r}")

    attrs = comp.GetAttrs() or {}
    t0 = int(attrs.get("COMPN_RenderStart", 0))
    t1 = int(attrs.get("COMPN_RenderEnd", 1))
    dur = max(1, t1 - t0 + 1)
    mid = t0 + dur // 2

    min1, mout1 = _find_media_nodes(comp)
    splines: list[tuple[Any, str, dict[int, dict[int, float]]]] = []

    if fx_type == "BW_SCENE":
        bc = comp.AddTool("BrightnessContrast")
        bc.Saturation = 0.0
        bc.Contrast = kw.get("contrast", 0.26)
        bc.Gamma = kw.get("gamma", 0.90)
        bc.Gain = kw.get("gain", 1.08)
        bc.Input = min1.Output

        sg = comp.AddTool("SoftGlow")
        sg.Threshold = 0.78
        sg.Gain = 0.22
        sg.XGlowSize = 9.0
        sg.Input = bc.Output
        last_out = sg.Output

    elif fx_type == "VSTREAK_90":
        lk = comp.AddTool("LumaKeyer")
        lk.Channel = 0
        lk.Low = kw.get("low", 0.74)
        lk.High = 0.96
        lk.MatteBlur = 1.5
        lk.Input = min1.Output

        db = comp.AddTool("DirectionalBlur")
        db.Type = 0
        db.Angle = 90.0
        db.Glow = 0.18
        db.Input = lk.Output

        bc = comp.AddTool("BrightnessContrast")
        bc.Gain = kw.get("gain", 1.50)
        bc.Input = db.Output

        mg = comp.AddTool("Merge")
        mg.ApplyMode = "Screen"
        mg.Blend = kw.get("blend", 0.85)
        mg.Background = min1.Output
        mg.Foreground = bc.Output
        last_out = mg.Output

        peak_len = kw.get("length", 0.22)
        if dur >= 8:
            splines.append((db, "Length", {t0: {1: 0.04}, t0 + dur // 3: {1: peak_len}, t1: {1: 0.05}}))
        else:
            db.Length = peak_len

    elif fx_type == "NEG_STROBE":
        inv = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.InvertColor")
        inv.isInvertR = 1
        inv.isInvertG = 1
        inv.isInvertB = 1
        inv.isInvertA = 0
        inv.Source = min1.Output

        bc = comp.AddTool("BrightnessContrast")
        bc.Contrast = 0.18
        bc.Input = inv.Output
        last_out = bc.Output

    elif fx_type == "PRISM_RGB":
        pr = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.PrismBlur")
        pr.AberrationStrength = 0.92
        pr.VignetteSize = 0.40
        pr.Source = min1.Output
        last_out = pr.Output

        blur_val = kw.get("blur", 0.22)
        dist_val = kw.get("dist", 0.22)
        if dur >= 6:
            peak = t0 + max(1, dur // 3)
            splines.append((pr, "BlurStrength", {t0: {1: 0.04}, peak: {1: blur_val}, t1: {1: 0.02}}))
            splines.append((pr, "AberrationDistance", {t0: {1: 0.05}, peak: {1: dist_val}, t1: {1: 0.02}}))
        else:
            pr.BlurStrength = blur_val
            pr.AberrationDistance = dist_val

    elif fx_type == "FLASH_HIT":
        sg = comp.AddTool("SoftGlow")
        sg.Threshold = 0.55
        sg.XGlowSize = 14.0
        sg.Input = min1.Output

        bc = comp.AddTool("BrightnessContrast")
        bc.Input = sg.Output
        last_out = bc.Output

        splines.append((bc, "Gain", {t0: {1: kw.get("gain", 1.50)}, t1: {1: 1.0}}))
        splines.append((sg, "Gain", {t0: {1: kw.get("glow", 0.80)}, t1: {1: 0.0}}))

    elif fx_type == "BLACKOUT":
        bc = comp.AddTool("BrightnessContrast")
        bc.Gain = kw.get("gain", 0.02)
        bc.Input = min1.Output
        last_out = bc.Output

    elif fx_type == "BASS_SLAM":
        tr = comp.AddTool("Transform")
        tr.Edges = 3
        tr.Input = min1.Output

        cs = comp.AddTool("CameraShake")
        cs.Edges = 3
        cs.XDeviation = 0.05
        cs.YDeviation = 0.075
        cs.RotationDeviation = 2.6
        cs.Speed = 1.4
        cs.Input = tr.Output

        zb = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.ZoomBlur")
        zb.centerExclusion = 0.35
        zb.Source = cs.Output
        last_out = zb.Output

        z = kw.get("zoom", 1.22)
        sh = kw.get("shake", 1.10)
        zb_amt = kw.get("zoom_blur", 0.24)
        pk = min(t1, t0 + 2)
        splines.append((tr, "Size", {t0: {1: z}, pk: {1: z * 0.98}, t1: {1: 1.0}}))
        splines.append((cs, "OverallStrength", {t0: {1: sh}, pk: {1: sh * 0.8}, t1: {1: 0.0}}))
        splines.append((zb, "zoomAmount", {t0: {1: zb_amt}, pk: {1: zb_amt * 0.6}, t1: {1: 0.0}}))

    elif fx_type == "WHIP_CUT":
        tr = comp.AddTool("Transform")
        tr.Edges = 3
        tr.Input = min1.Output

        db = comp.AddTool("DirectionalBlur")
        db.Type = 0
        db.Angle = kw.get("angle", 52.0)
        db.Input = tr.Output
        last_out = db.Output

        splines.append((tr, "Size", {t0: {1: 1.0}, mid: {1: kw.get("size", 1.15)}, t1: {1: 1.0}}))
        splines.append((tr, "Angle", {t0: {1: 0.0}, mid: {1: kw.get("tilt", 6.0)}, t1: {1: 0.0}}))
        splines.append((db, "Length", {t0: {1: 0.0}, mid: {1: kw.get("blur", 0.14)}, t1: {1: 0.0}}))

    elif fx_type == "DUTCH_SNAP":
        tr = comp.AddTool("Transform")
        tr.Edges = 3
        tr.Input = min1.Output

        cs = comp.AddTool("CameraShake")
        cs.Edges = 3
        cs.XDeviation = 0.03
        cs.YDeviation = 0.045
        cs.RotationDeviation = 1.8
        cs.Speed = 1.3
        cs.Input = tr.Output
        last_out = cs.Output

        tilt_deg = kw.get("tilt", 6.5)
        pk = min(t1, t0 + 2)
        splines.append((tr, "Size", {t0: {1: kw.get("size", 1.12)}, t1: {1: 1.0}}))
        splines.append((tr, "Angle", {t0: {1: tilt_deg}, pk: {1: -tilt_deg * 0.35}, t1: {1: 0.0}}))
        splines.append((cs, "OverallStrength", {t0: {1: kw.get("shake", 0.60)}, t1: {1: 0.0}}))

    elif fx_type == "CRASH_BUILD":
        tr = comp.AddTool("Transform")
        tr.Edges = 3
        tr.Input = min1.Output

        zb = comp.AddTool("ofx.com.blackmagicdesign.resolvefx.ZoomBlur")
        zb.centerExclusion = 0.40
        zb.Source = tr.Output
        last_out = zb.Output

        splines.append((tr, "Size", {t0: {1: 1.0}, t1: {1: kw.get("max_size", 1.16)}}))
        splines.append((zb, "zoomAmount", {t0: {1: 0.0}, t1: {1: kw.get("blur", 0.08)}}))

    else:
        raise ValueError(f"Unknown Fusion FX preset {fx_type!r}; expected one of {FX_PRESETS}")

    # Wire MediaOut before Lock, keyframe inside Lock..Unlock, then re-assign outside Lock.
    mout1.Input = last_out
    if splines:
        comp.Lock()
        try:
            for tool, inp_id, kf_dict in splines:
                sp = comp.BezierSpline()
                setattr(tool, inp_id, sp)
                sp.SetKeyFrames(kf_dict)
        finally:
            comp.Unlock()
        mout1.Input = last_out
