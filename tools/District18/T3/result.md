# Tavda T3 · Street to pedestrian gate at 57 Kirova

**Check the edge directly ahead.** In this [schematic](comparison.svg), moving the same snow patch from the margin to the centre left the average brightness step unchanged at 90 gray levels. The longest gap along the approach grew from 0 to 30 of 40 columns.

## Evidence and limits

E09 (Q02-274846201, 3 February noon proposal) identifies the gate in the June 2024 model and suggests a packed path. It leaves clearing and snow height unknown. E04 covers snow masks and tracks. Neither tests curb contrast. Read-only sources under `D:/Unity/Projects` were `Tavda-Map/Model16/Research18/{Followup/E09,E04}.md` and `Tavda-Stitch/docs/District18/{evidence.md,poses.json}`.

**Hypothesis** — packed snow can hide the curb cue where a pedestrian approaches. The curb itself, its placement, snow, tones and thresholds are synthetic. No winter street observation, player visibility or physical obstruction was established.

## Replay

Run `python -B curb.py` in this folder with Python 3.12. The [script](curb.py) uses only the standard library and regenerates the diagram and [measurements](measurements.csv).

Fixed 120 × 64 grayscale plan. At each column take the absolute difference between mean curb rows 32–39 (80 clear) and approach rows 40–47 (200). Snow replaces curb pixels with 200. Flag at least 20 consecutive steps below 48 within columns 40–79. Indices start at zero.

| Cover | Mean step across 120 columns | Longest gap on route | Flag |
|---|---:|---:|---|
| Clear baseline | 120 | 0 | No |
| Left 25% | 90 | 0 | No |
| Middle 25% | 90 | 30 | Yes |
| Full | 0 | 40 | Yes |

**Tests and failures** — 10 cases and all 91 placements of a 30-column mask passed. Gaps of 19/20/21 flagged no/yes/yes. Steps of 47/48 flagged yes/no. Two separated 15-column gaps escaped the rule despite hiding 30 columns in total. A whole-edge mean also missed the placement difference. The first PNG export crashed in Pillow. The replacement SVG and CSV replayed byte-identically. All three SVG rasters matched the inputs before annotations.

**Next integration step** — first verify a curb on this route and whether the saved `court` pose frames it. If either is missing, keep the test schematic. Otherwise align the same edge in clear and masked captures at 1920 × 1080, 72.3° vertical FOV, fixed lighting and exposure. Resample to the test grid and repeat the two placements. Compare flags with owner judgments before adopting any threshold. Preserve the June reference and collider.
