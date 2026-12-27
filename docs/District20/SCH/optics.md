# School No. 1 · Glazing and reveals

Glazing study for 29 Pushkina, Q01, OSM 291268462. Base `f4212c499e89a8910641f2b9195b744829d25f4a`. The earlier [finish report](README.md) describes the comparison baseline.

The desktop comparison showed the same flat blue lower sheet and pale transom repeated along the rear. The existing [porch record](../../Q01/SOURCES.md) supports pale entrance frames. Neither the [District 19 review](../../District19/visual-review.csv) nor the comparison establishes a rear finish, interior, or new opening. All profile depths, tints and occlusion are rendering estimates for dry autumn daylight. Original procedural geometry and color only. Inherited plan © OpenStreetMap contributors, ODbL 1.0. See [source terms](../../Q01/SOURCES.md).

## Geometry and light

All 131 existing projected openings remain, including 66 lower windows (1.52 × 2.06 m), 49 upper windows (1.52 × 2.04 m) and 16 hall windows (1.93 × 2.46 m). The two upper closures remain blank. The glazed sheet sits 33 mm outside the unchanged solid wall, at least 12 mm clear of the plaster. The existing stiles and rails stand 52 and 61 mm ahead of it. A sloped dark bead meets the glass. The projected jambs and head extend 130 mm ahead of the pane, within the original 250 mm sill projection. This creates a recess relative to the surround. The continuous structural wall remains behind the glazing.

The lower and upper color boundaries vary gradually with world position across each frontage. Each sheet spans all three columns without separate random pane colors. Five contiguous regions approximate cooler sky, occlusion under the head and darker ground. The ordinary `glass_s1` material retains 0.77 smoothness on 59.7% of gross sheet area. Other tints use the existing diffuse finish path. These are fixed approximations with no interior, photo, transparent surface, custom shader or live reflection capture.

## Recheck

Run single-threaded on the desktop with the Q01 dependencies. Use q01_g1_school1.bytes from f4212c4 as BASELINE.bytes. Use the reflected OBJ from the same bake.

```sh
python -B tools/District20/SCH/check_finish.py BASELINE.bytes Assets/StreamingAssets/quarters/q01_g1_school1.bytes --obj tools/Q01/models/q01_g1_school1.obj
python -B tools/District20/SCH/test_optics.py BASELINE.bytes Assets/StreamingAssets/quarters/q01_g1_school1.bytes
```

[Offline evidence](optics-checks.txt) covers two identical isolated bakes, the District 19 and 20 comparisons, stored normals, projected apertures, closure coverage, unchanged compacted collision, nine original camera rays plus one lower-glass sample, seven rejection controls and the entrance and sign measurements. For each jamb and head a steep ray from the glass cleared the frame and struck the return. A shallower ray cleared both. These are geometric tests. The three sports surfaces external to addSchool were retained from District 20.

G1 adds 2,620 triangles, 5,008 vertices, three materials and 151,719 bytes. Recheck the rear broadside and close-up, RearSchool, SchoolCars and Gate under ordinary and oblique daylight. Watch for hard color boundaries, subpixel glints and grazing-angle flicker. Runtime performance, current rear evidence and owner approval remain open.
