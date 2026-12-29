# Q01 · School No. 1, 29 Pushkina

SCH changes only the rendered walls and windows of OSM way 291268462. The active input is [Q01 addSchool](../../../tools/Q01/generate.py). It emits the exterior in `q01_g1_school1.bytes`. The existing silhouette, opening layout, door, gate, sign, approach, roof, landing and solid geometry remain in place.

See the [revised glazing and reveals](optics.md) for the current dimensions, generator and tests. The first pass below is retained as a comparison.

## Evidence and limits

- [Q01 sources](../../Q01/SOURCES.md) records an undated official porch view at 29 Pushkina, reviewed on 18 December 2026. It supports pale frames at that entrance. The stadium photo, with an unconfirmed 2022-09-08 camera date, shows only part of the site. No finish or window count was transferred from 27 Pushkina or 17a Sovetskaya.
- [District 19 review](../../District19/visual-review.csv) identifies the unbroken wall above the lower roof in RearSchool at (720,435). SchoolCars records a parking concern. These are previous Windows renders. The two upper connector closures stay uninterrupted. Obtain a dated rear view before changing openings or asserting a particular finish.
- Dry early autumn study. The light plaster, uneven wash at eaves and base, soft runoff at the connector, splayed jambs and cooler transoms are original modeling estimates. The upper tint is fixed diffuse color. The lower pane keeps the existing glossy material. The underlying closed wall remains continuous behind the glazing. No source pixels, interior views or additional openings are included.
- The inherited plan uses © OpenStreetMap contributors, ODbL 1.0. See [sources and terms](../../Q01/SOURCES.md). Base revision `92171e2e7e972a722d7db0bbd7ddc585fe150211`.

## First-pass dimensions

| Part | Metres |
|---|---|
| Lower windows, including link | 66 × 1.52 wide by 2.06 high, +0.79 to +2.85 above base |
| Upper windows | 49 × 1.52 by 2.04, +4.30 to +6.34 |
| Hall windows | 16 × 1.93 by 2.46, +3.27 to +5.73 |
| Upper closures above link | 10.248 and 9.424 wide by 3.430 high |
| Glazing | +0.054 from wall, upper 0.480 split at existing rail |
| Frame | 0.068 uprights, 0.080 rails, returns 0.031 and 0.040 from pane |
| Finish | +0.014 to +0.021, jamb lip +0.102, within original sill projection of +0.250 |

## First-pass offline checks

Save the pinned G1 cache as the first argument before regeneration. From the integrated repository root run with Q01 dependencies and one numerical thread.

```sh
python -B tools/District20/SCH/check_finish.py BASELINE.bytes Assets/StreamingAssets/quarters/q01_g1_school1.bytes --obj tools/Q01/models/q01_g1_school1.obj
```

Two isolated school bakes matched SHA-256 `c0398d3f1a167b585519fbf9aa6d155f748a7013837aedb290356794c18fd6e5`. The test fixture retained the three unchanged sports surfaces generated outside addSchool. G1 rose from 16,787 to 31,215 render triangles, 32,689 to 54,651 vertices and 25 to 31 materials. All 12,375 solid triangles and 23,776 compacted collision vertices matched byte for byte. The test emulates the G1 branches of [TavdaQuarterMesh](../../../Assets/Scripts/Tavda/TavdaQuarterMesh.cs). Recheck the filter if the loader changes.

The [offline log](checks.txt) lists front-face rays in metres for G1 alone. It uses the 1600 × 900 [review poses](../../../Assets/Scripts/Tavda/TavdaDesktopReview.cs) with [horizontal screen reversal](../../../Assets/Scripts/Tavda/TavdaMapView.cs). The reflected OBJ and Q01M agree. Altering a wall, transom or frame by 8 mm in memory caused three expected rejections.

Run the [school probe](../../District19/S01/review.md), paired Windows captures, and owner review. Compare RearSchool, SchoolCars and Gate at study 0. Check grazing-angle flicker, visible seams, frame contrast, roof contact, the sign, shell switching and performance. Dated rear evidence, visual accuracy and runtime acceptance remain open.
