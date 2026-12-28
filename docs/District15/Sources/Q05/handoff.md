# Q05 pass 2 · 26 December 2026

**Astra High · integrate only the ground change.** The exported Q05 and Q16 surfaces now agree along all 300 m. [Before and after](before-after.svg) · [District checks](district-check.txt) · [Measurements](metrics.json) · [Input hashes](inputs.json). No new Unity or owner acceptance.

## Install in an isolated integration copy

1. Use the nine-cell preview with the corrected Q04 ground (SHA-256 992d396886f12619ac464f4effc6ab08822f7c778e847143b71e3185a1640715). District revision 8c99b0e6cc8c983e0667c72e6f687e17587fa1df has a different standalone Q04. See the comparison below. Q16 is the separate local candidate, ground a21ededeed595f9ee43cecde992a74f658b3fb630784f01a1e81878c9326acf6.
2. Verify SHA256SUMS and the old pair. Under the staged quarters directory, replace only **q05_ground.bytes** and **q05_override.json** as a pair. Preserve existing .meta files. Old hashes are 47447a4b4e9464d9b4acddd1fb54b88a5f07d3b1a7ce17ccb2c768f3be3e9010 and 76657592f23d050dbc86e57a04d45f690f533593dc4549637ceaf5035fc56537 respectively. For a changed manifest, merge only the verified ground module counts after checking the ground hash and origin. Keep the original pair for rollback. The preview staging script copies the frozen pair again on every build. Apply this substitution during staging before validating and building.
3. Q05, logical q05_ground.obj, Q01M v1, 2,948 triangles and 8,844 vertices. Add origin_world [−919, 28, −656] m once. X east, Y up, Z south, H = 44 + Y. Identity rotation, unit scale. The binary needs no OBJ reflection. No second pavement, overlay or collider. Keep the native joined walk surface. Update the staged border_heights.csv for one extra E station 156.155198 m. seams.csv remains byte-identical. The full override references five unchanged modules in the previous handoff. For isolated ground-only inspection use terrain.json instead of the full manifest. Never load both.
4. Recheck the paired profiles, all material intervals and both crossing directions in the actual integration build. Inspect service 129881381, the sidewalk end and shoulder from both sides at 1.72 m. Check for a grass wedge, holes, flicker, duplicate colliders and movement discontinuity. Leave Q18 pending a mesh. No shared files, loader, Unity session, Atlas or frozen handoff changed.

## Evidence

Way 129127640 v1, edited 2011-09-06, nodes 1425276512 → 1425276521. The two projected source lines agree exactly. The endpoint (−768.913700, −647.077936) stays 0.086300 m outside Q05. The old generator rejected the way before buffering. The new pass independently checks uncut footway and step strips for positive area, adding only 129127640 to the paint calculation. A flat-ended 1.7 m strip with mitered joins reaches 1.001339 m² into Q05. Existing 3.5 m asphalt service 129881381 wins overlap priority. This leaves a triangular sidewalk patch of 0.088392 m² before float conversion. No new axis exit.

At X −769, Z −649.844802 to −649.015544, terrain_grass #94a365 changes to sidewalk_grey #909087. Exported gain 0.088394 m². Splitting the shared asphalt triangle changes its float32 plan area by 0.000000120 m². No source width or asphalt edge exit changed. All 2,940 unaffected triangles survive. Three faces became eight on the same Y 25.99938965 m plane. All original XYZ vertices remain. Single 90,000 m² surface, zero measured gaps or overlaps, zero internal open edges. Tested 1,567 unique vertices and 2,948 centroids against the native reference, peak 0.000621 mm. Residual uncovered centerline 0.00515 mm across 30 ways. These are numerical checks. Actual sidewalk width, finish and terrain datum remain unverified.

| Counterpart | Paired axes | Max mesh height error, mm | Material and RGB difference, mm before → after |
|---|---:|---:|---:|
| Q16 west | 7 | 0.000239 | 829.257488 → 0 |
| Q04 north, corrected preview | 6 | 0.000184 | 0.013977 → 0.013977 |
| Q04 north, standalone district | same 6 | 0.000184 | 1059.507042 → 1059.507042 |
| Q06 east | 3 | 0.000012 | 0 → 0 |
| Q18 south | 6 plan only | unknown | unpaired |

The nine-cell Q04 already accounts for the buffered reach of footway 132400916. Standalone Q04 still fails there. No new differences. Q05 south, west and north mesh cuts are identical before and after. The north plan matches six crossings and both cuts of Q18-owned building 129127852 within 0.000444 mm. Zavodskaya way 95359267 terminates in Q18. Tested 5.8, 6.0 and 7.5 m widths solely for sensitivity. Any reach falls under existing asphalt. Q18 must supply actual widths, headings, Y and materials before joining. See [north.csv](north.csv), [paired.csv](paired.csv), [boundaries.csv](boundaries.csv) and [comparison.csv](comparison.csv).

## Scope and replay

Owner feedback concerns low-poly vegetation behind 57–59 Kirova. Apply individual dated reconstruction to every plant. This pass supplies no trees, shrubs, filler or proxy approvals. Keep old proxy vegetation out of production. The prior Q05 garden and site layers are unchanged review material. Use the ground-only manifest if other layers cannot be isolated. No image, vegetation, building or lot edits.

Use the existing Python 3.12, NumPy 1.26.4, Shapely 2.1.2 and Pillow on the owner's machine. Run from Q05/pass2 beside the frozen Q05 sources. The scripts limit numerical libraries to one thread. No Blender required. Commands write only here. Rebuilding updates generated outputs.

```powershell
python -B build.py
python -B verify.py
python -B diagram.py
```

build.py reproduces both exports twice. verify.py calls the district's actual profile, exit and triangle-section checks, compares old and new Q05 material coverage, checks frozen ZIP payloads and pins the inputs. The separate Q04_base row documents the existing failing base. diagram.py uses decoded meshes with schematic colors, north up, identical 1.6 m squares. No scene screenshots or photographic claims.
