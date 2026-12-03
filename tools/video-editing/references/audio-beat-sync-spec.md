# Audio Beat-Sync & Pacing Specification

Reference rules for synchronizing NLE cuts, Fusion VFX transients, and motion-graphics keyframes to music tracks.

## 1. Dual-Band Spectral Decomposition

Rather than relying on generic full-spectrum onset detection (which confuses hi-hats, vocals, and sub-bass), decompose the master mix at `44100 Hz` (`n_fft=2048`, `hop_length=256`):

- **Low band (`30–130 Hz`)**: Captures kick drums and 808 sub drops (`k_flux = max(0, diff(kick))`). Anchor heavy `CameraShake`, `ZoomBlur`, crash zooms, and `2–3f` negative invert flashes to local maxima of `k_flux`.
- **Upper transient band (`1500–6000 Hz`)**: Captures snare snaps, claps, and sharp vocal consonants (`s_flux`). Anchor whip-pan transitions (`DirectionalBlur`), micro `DutchSnap` tilts, and RGB prism splits to combined `k_flux + w * s_flux`.

## 2. Transient Snapping Window

Theoretical BPM grids drift by `10–40 ms` across live mixes or tempo-fluid verses. Snap theoretical grid timestamps within `±45 ms` (`~±1` frame at `24 fps`) to the highest positive spectral flux peak before quantizing to integer timeline frames:

```python
tl_frame = start_frame + int(round(snapped_sec * fps))
```

## 3. Priority Marker Hierarchy

When multiple events land on the same frame, retain only the highest priority marker:

| Priority | Color | Meaning | Usage |
|---|---|---|---|
| `5` | `Red` | Major drop, hook entry, breakdown release | Drives macro transitions & blackout breaths |
| `4` | `Blue` | Bar downbeat (Beat 1) | Section anchor & phrasing reset |
| `3` | `Cyan` | Main beat pulses (Beats 2/3/4) | Rhythmic cut / bounce cadence |
| `2` | `Yellow` | Vocal phrase / SFX / micro snare accent | Target for `2–4f` strobe or prism accents |
| `1` | `Cream` | Tonal block shift (e.g., B&W scene boundary) | Isolates Adjustment Layer scene switches |

## 4. Dynamic Pacing Curve

Avoid uniform effect density across an entire timeline:

- **Contrast pockets**: Strip chaotic camera shake during breakdowns or half-time verses, leaving clean monochrome or slow directional highlight glow so subsequent color drops hit twice as hard.
- **Cut-seam straddling**: Place whip-pan directional smears centered right across fast `3f–9f` cut seams (`[cut - 4 .. cut + 5]`) peaking at the cut frame rather than solely inside clip bodies.
- **Pre-drop breath**: Insert a `2–3 frame` blackout/dip immediately before the first beat of a major hook (`BLACKOUT`) so frame 0 of the drop slams open.
