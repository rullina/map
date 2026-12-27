# Gate plaque · Q01 school 291268462 · 27 December 2026

The [District 19 review](../../District19/visual-review.csv) reports stepped lettering at (675,394) in [Gate](../../District19/captures/Gate.png). Each lit bitmap cell was a separate quad. Neighboring quads sometimes overlapped. The new original outlines join diagonals continuously and use cubic curves for bowls and tails. No font, trace, photograph or third-party asset is shipped.

## Evidence and limits

- [July 2020 panorama record](../../District15/Sources/T01/evidence.md), Nikolay Izotov, P10 and related views. The long school frontage, east gate and offset gym identify 29 Pushkina. The entrance treatment varies across sources. Keep the 2020 view separate from the September 2024 target.
- [Q01 sources](../../Q01/SOURCES.md) date the 0.31 m overhead imagery to 20 September 2024. It cannot resolve lettering. The undated sign image supports address 29 but is associated with a gallery at 27. Neither the sign nor the undated porch image establishes target-period typography, wording, backing or fixings.
- [Q01.8](../../Q01/REVIEW.md) and the existing generator supply the text and layout. Retain both strings verbatim, including the spaces and digits. Treat the type design and mounting as model choices. A dated close view tied to entrance 1754460608 remains open.

## Geometry

[Original mesh](../../../tools/District20/SIGN/letters.obj) and [material](../../../tools/District20/SIGN/letters.mtl) provide an independent local reference. Do not load them over the generated lettering. In metres, local X follows +u from the plaque axis, Y is above entrance ground and Z projects outward along −N from the facade. Convert XZ to entrance + (X − 1.94)u − ZN and add H(entrance) to Y. The OBJ uses this local frame directly. Q01 handles its own export reflection.

| Exact display value | Bottom above ground | Layout width | Cap height |
|---|---:|---:|---:|
| `ШКОЛА 1` | 1.997 m | 0.674 m | 0.147 m |
| `ПУШКИНА 29` | 1.800 m | 0.686 m | 0.105 m |

The unchanged 0.80 × 0.61 × 0.13 m board has a front at 0.195 m. Preserve the original two rules, fastenings as modeled and letter fronts at 0.208 m. Side faces end at 0.1945 m, inside the board by 0.5 mm. Open buried backs avoid duplicate faces. The original stand-off and trim gaps remain unverified. The non-solid `print_gold` material remains in group 9. No building, door, support, parking placement or collision change.

## Isolated replay

[Input hashes and comparison](measurements.json) pin the original source and two isolated exports. The production optional-group writer ran twice on the same inputs. Other materials and both gold rules retained identical expanded vertices and normals. The parking replacement retained every non-car face. In both runs the Q01M byte hashes matched for each variant.

| Measure | District 19 | New |
|---|---:|---:|
| Letter front triangles | 486 | 340 |
| Letter side triangles | 0 | 724 |
| Coplanar double coverage on fronts | 104.00 mm² | 0.00 mm² |
| Optional triangles | 5,534 | 6,112 |
| Parking residual triangles | 2,582 | 3,160 |

[Gate camera](../../../Assets/Scripts/Tavda/TavdaDesktopReview.cs) looks from (−1228.13, 38.49, −329.11) toward (−1227.30, 37.97, −331.01), 36° vertical FOV at 1600 × 900. With [horizontal reflection](../../../Assets/Scripts/Tavda/TavdaMapView.cs), the analytic projection preserves left-to-right order and at least 5.42 px between neighboring fronts. All 15 glyphs, four counters, board corners, front normals and visible edge pairs passed. The tests reject the legacy mesh, missing returns, absent reflection, wrong winding, duplicate faces and collapsed board clearance.

HQ must rebuild both variants and check Gate in Editor and Windows Player at the same pose, then obliquely and while moving. Verify culling, shadows, flicker, readability and frame switches 0 → 1 → 5 → 0. Compare the [school probe](../../District19/S01/review.md) and confirm the original door and sign hits. Lighting, physical fidelity and owner acceptance remain open.
