# DaVinci Resolve Scripting, OTIO & Fusion Notes

Measured behaviors and mandatory workarounds when automating DaVinci Resolve via `DaVinciResolveScript` + OpenTimelineIO (`EXPORT_OTIO` / `ImportTimelineFromFile`).

## 1. Preserving Media Pool Cleanliness on OTIO Import

Calling `ImportTimelineFromFile(path, {"timelineName": name})` with default options sets `importSourceClips=True`, importing duplicate copies of source media into the root folder even when those clips already exist in subfolders.

Always pass:

```python
folders = collect_all_folders(media_pool.GetRootFolder())
mp.ImportTimelineFromFile(
    otio_path,
    {
        "timelineName": target_name,
        "importSourceClips": False,
        "sourceClipsFolders": folders,
    },
)
```

## 2. Multicam (`Stack.1`) Unwrapping

DaVinci Resolve exports Multicam timeline items inside `.otio` as `Stack.1` containers holding one subtrack per camera angle, while `ImportTimelineFromFile` often rejects `Stack.1` Multicam re-import directly (`None`).

Solution (`otio_builder.unwrap_multicam_track`):
- Keep source timelines untouched (`never mutate originals`).
- Match each `Stack.1` item's active angle suffix (e.g., `ClipName` after ` - `) against its `Video` subtracks, convert `start_time` / `duration` between timeline fps and subtrack clip rate, and emit direct `Clip.2` references.
- Re-apply any pre-existing multi-node Color grades from the original timeline (`src_item.CopyGrades([dst_item])`) without introducing unintended LUTs or color adjustments.

## 3. Adjustment Clip Fusion Cache Invalidation (CRITICAL)

Inside an Edit-page `Adjustment Clip` Fusion composition (`adj_item.AddFusionComp()`):

1. Keyframe coordinates always start at local render range `[COMPN_RenderStart .. COMPN_RenderEnd]` (`0 .. dur-1`), **not** timeline record frames (`86400+`).
2. **Cache bug**: Setting `MediaOut1.Input = last_out` solely inside `comp.Lock() ... comp.Unlock()` can fail to invalidate the Resolve Edit-page thumbnail/playback cache, causing the timeline to render as a raw passthrough.
3. **Required sequence**:
   - Add tools and connect the full graph (`MediaIn1 -> ... -> MediaOut1`) **before** `comp.Lock()`.
   - Create and populate `comp.BezierSpline()` keyframes inside `comp.Lock() ... comp.Unlock()`.
   - Re-assign `mout1.Input = last_out` **immediately after** `comp.Unlock()`.

## 4. Non-Destructive Track Separation

Keep source edits on `V1`, raw audio on `A1`, and organize Adjustment Clips strictly by function:
- `V2`: Kinetic transforms & motion (`BASS_SLAM`, `WHIP_CUT`, `DUTCH_SNAP`, `CRASH_BUILD`)
- `V3`: Optical light, strobe & prism overlays (`VSTREAK_90`, `NEG_STROBE`, `PRISM_RGB`, `FLASH_HIT`, `BLACKOUT`)
- `V4`: Isolated tonal conversions (e.g., `BW_SCENE` monochrome sequences only—never global color grading)
