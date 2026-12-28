# A06 · Field Atlas cameras

Use the 36 poses in `poses.json` directly. Each array is ordered `front`, `side`, `upper`, `yard`. Use `upper` to see the entire asset. The other views prioritize detail and may crop ground, wings or canopy. For the two standalone models, `yard` means a rear inspection of the asset alone.

## Camera contract

- Metres, Y up. For raw TVD1 position (X,Y,Z), let [x,z] = meta.front and [cx,cy,cz] = meta.center. The exact `models.js` position is `[z*X - x*Z - cx, Y - cy, x*X + z*Z - cz]`, stored as Float32. Local +Z faces the street. Eye and target already use this basis. Omit district xyz, yaw and any further reflection or centering.
- Set camera position to eye, look at target with up (0,1,0), use vertical fov in degrees and update the projection matrix. Near = 0.001 × distance, far = 1000, matching `work/atlas/scene.js`. For orbit controls use eye minus target, its length, atan2(dx,dz) and asin(dy/length).
- The existing Street action rescales distance for a fixed 34° lens. These poses require the supplied lens and actual eye distance. Applying both adjustments changes perspective. Some inspection angles exceed the manual drag limits.

## Evidence

Read the catalog and loader in `outputs/Tavda-Atlas/models.js`, all nine `models/<id>.js` payloads and the viewing context in `work/atlas/chapters.js`. Checked property context against the local Model16 studies. The snapshot of Tavda-Stitch had local changes at 169e02075bb565d114f188b59d79eef49b82f7f9. Checks apply to the on-disk files.

Under `Tavda-Stitch/Assets/StreamingAssets/Details/`, matched fire59.json, parcels.json and index.json to catalog IDs, origins, epochs, mesh counts and material definitions. Each source ID below names its .bytes file. All nine SHA-256 digests matched the catalog. Node restored the packed TVD1 streams and matched all 1,602,503 vertex records and 832,173 indexed triangles byte for byte. Bounds matched catalog sizes within 0.00001 m. The seven source front camera pairs transformed to their catalog equivalents within 0.000001 m. Proposed poses adjust framing for inspection.

## Coverage

Each view cell gives **vertices in frame % / frame pixels occupied %** at 900 × 600. The first includes hidden vertices. The second counts the nearest mesh hit per pixel after clipping, face culling, depth testing and nearest-sampled alpha masks with leaves on. Last column counts distinct triangle IDs winning at least one pixel across the four views. Small, hidden and back-facing triangles can have no hits. These counts do not measure surface area.

| Model | Source ID | Front | Side | Upper | Yard | Triangles seen / total |
|---|---|---:|---:|---:|---:|---:|
| fire59 | K59-274846205 | 96.23 / 31.72 | 90.45 / 50.46 | 100 / 15.76 | 99.97 / 35.43 | 38,740 / 120,381 |
| house57 | Q02-274846201 | 99.32 / 33.13 | 55.36 / 33.88 | 100 / 17.18 | 90.38 / 46.06 | 31,964 / 115,395 |
| lenina57 | Q18-129302144 | 99.30 / 38.61 | 97.68 / 58.80 | 100 / 27.44 | 99.24 / 45.05 | 24,052 / 63,174 |
| gorkogo92a | Q36-144903977 | 94.81 / 55.91 | 99.84 / 36.48 | 100 / 23.02 | 97.44 / 25.70 | 19,734 / 121,588 |
| lenina48 | Q16-128848227 | 100 / 40.73 | 60.88 / 47.08 | 100 / 17.53 | 28.49 / 52.31 | 19,186 / 134,855 |
| kirova107 | Q33-128818913 | 75.75 / 53.54 | 35.87 / 62.56 | 100 / 24.13 | 55.08 / 59.65 | 18,738 / 104,288 |
| lenina77 | Q35-129401382 | 90.79 / 65.21 | 83.87 / 59.86 | 100 / 31.76 | 98.19 / 50.85 | 33,806 / 88,576 |
| motorcycle | V02-274846201-201906-M01 | 100 / 18.69 | 100 / 22.77 | 100 / 25.80 | 100 / 24.66 | 15,552 / 35,864 |
| tree | T01-T001 | 100 / 8.14 | 90.69 / 29.75 | 100 / 15.50 | 17.06 / 15.06 | 20,181 / 48,052 |

Python independently projected the game vertices at 4:3, 3:2 and 16:9. All 108 checks agreed with Node to rounding. All nine upper views contain every vertex at each ratio. Minimum upper clearance is 4.79% of frame width at 4:3 for kirova107. Across the four views per model, 221,953 distinct triangles contributed at least one pixel.

## What to inspect

- **fire59** · Compare the street fence and broken wall with the exposed frame from the elevated side. K59 Coal rises from 9,270 front pixels to 34,885 side pixels. The yard shows the rear gable.
- **house57** · The raised front retains all three glazing materials above the hedge. The side isolates sash and fence detail. Compare the roof and rear timber extension from above and behind.
- **lenina57** · Compare street windows, lane-side clapboard and rear openings. The upper view gives 54,107 Sheet pixels for inspecting roof patches and stacks.
- **gorkogo92a** · Compare the arched entrance and gold trim with the fenced side, roof and plain rear wall. The shop has no modeled deep back garden.
- **lenina48** · Frame the retail end near Z +62 m. The upper view spans the 136.25 m plot. Look into the L from negative X for the courtyard doors, which contribute 2,129 yard pixels and zero in the other views.
- **kirova107** · The oblique front looks between trees toward the balcony line. The side examines a smaller section of the 128.44 m plot. The opposite +X yard view shows the entrances. Upper exposes 38,009 Tar pixels.
- **lenina77** · Look over the pollarded trees toward the shutters. The side reveals the gas line, upper shows the roof and the rear isolates the green door. Spruce contributes 2,676 pixels only in the yard view.
- **motorcycle** · Check the lens and wheel contact, +X wheel profile, sidecar spacing from above and rear reflectors from the sidecar corner. The rear view has 1,535 reflector pixels versus 21 head-on.
- **tree** · Compare the full silhouette with a close side view of the crown and a high view of branch spread. The low rear crop isolates the trunk base and lower branches, with 12,585 bark pixels versus 2,621 head-on.

These are CPU geometry checks. They exclude the studio plinth, lighting, texture filtering and interface overlays. Final desktop appearance and historical accuracy of provisional rear details remain unverified. No production files changed.
