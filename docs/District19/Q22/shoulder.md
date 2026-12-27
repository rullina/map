# Q22 · shoulder regression · September 2014 inspection

**The retained contact does not block the opt-in exterior inspection.** Keep the measured pose. The two driveway overlays are visual only. The original 1e-6 m² per-layer diagnostic still fails for layer 23. Nothing has been clipped, moved or reclassified to clear it. This decision applies only to the pinned Q22 candidate. Check grazing-angle flicker in Editor and Win64 before acceptance.

## Replay

From the recovery root, run the read-only check against the verified stage.

```powershell
python -B tools/District19/Q22/shoulder.py $base $scratch
```

[Shoulder measurements](shoulder.json) · [Original findings](findings.json)

| World-coordinate calculation | Area on shoulder, m² | Deepest intersection vertex, µm | Road core gap, m | Solid gap, m |
| --- | ---: | ---: | ---: | ---: |
| Stored local float32 plus origin in double precision | 0.000001483297 | 0.415139 | 0.649997034 | 5.778161698 |
| Both world buffers rounded to float32 | 0.000087617954 | 25.566098 | 0.649968161 | 5.778179198 |
| Negative control, candidate Z −0.001 m, double precision | 0.008952058807 | 961.603210 | 0.649035846 | 5.777851579 |

The sub-micrometre result in the original review describes the first row only. The second is a numerical sensitivity test. Actual rendering and PhysX still require Unity. Depth at intersection vertices is separate from the inward-buffer test across the whole contact.

## Stop conditions

- Reject any unpinned input, non-Ruts visual contact, core clearance below 0.6499 m or solid clearance below 5.778 m.
- At source precision reject an area above 1.484e-6 m² or any intersection with the shoulder eroded by 1 µm. For the separate float32 estimate reject an area above 8.77e-5 m² or any intersection with the shoulder eroded by 100 µm. These bounds detect change against this replay. They grant no general clearance exception.
- The in-memory −1 mm Z perturbation must fail even though the road core remains clear. Reject simulated extra material contact and zero solid or core gap. Never apply the perturbation to a saved placement.
- For the approach use the DistrictCheck radius 0.32 m and skin 0.03 m. Require complete walk coverage, slope below 45° and more than 1.412 m residual lateral clearance to solids. Three walk triangles cover the corridor with zero missing area. Maximum slope is 3.989851° and remaining clearance is 1.412439 m. This is a geometric test. Vehicle dynamics, stepping, controller passage and collider activation remain open.

## Matched camera

Use 1600 × 900 at 80.5045437945552° vertical. The reflected frame retains the 112.8° horizontal source view. Crop 42 px above and below for a 1600 × 816 comparison to the 1000 × 510 preview. Keep the full frame for desktop acceptance. A 4:3 frame at the same vertical FOV clips the right fence. Do not use the roughly 20° heading discrepancy in G14-W to realign the front. Preserve the separate 2018 appearance and later aerial evidence as described in [review.md](review.md).
