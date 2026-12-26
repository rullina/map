# Q23 · Integration handoff

Open Preview.html on desktop. The 11 images come from Blender 4.3.2 Cycles, 960 × 600. Corner, Ground only and Low sun share one camera. The plan and district views face north. View coordinates, targets and horizontal fields of view are in views.json. The empty base is the generated floor used as a control. Q23 previously had only assignment.md. No prior building or playable preview was supplied.

## Integrate once after review

1. Read status.md and evidence.md. The read-only base was D:/Unity/Projects/Tavda-District, district/school f6e12cfc248d4eab6c9bad4b9ddb53c1c2b55d77. Key files remained unchanged at 8c99b0e6cc8c983e0667c72e6f687e17587fa1df. Preserve other owners’ edits. Use X = (longitude − 65.274283) × 58918.784086, Z = (58.043420 − latitude) × 111319.490793. H = 44 + Y. Include minima, exclude maxima.
2. Use q23_override.json and the five Q01M v1 caches. The file fields are manifest labels. Read cache. Blender coordinates become Unity (X,Z,−Y) plus (−1682.708689739135,36,−251.854781944614). Binary coordinates are already Unity local. Add origin_world once, ground (−1819,34,−356), other modules at the property origin. No rotation or rescaling. Do not mirror the binary X. A later OBJ export would require mirrored X and reversed winding.
3. Use only ground for the common floor. Keep soil visual at +0.012 m without collision. Do not import the full trace from yard.json as a second mesh. Coordinate its east continuation with Q08. Before enabling house 274254811, disable that ID’s old mesh and colliders together. The temporary yard and tree studies warrant no automatic collision. Exclude duplicated block fence 93257820, preserve unrelated sections and review sign poles near the path. The sheet section and timber are provisional. Confirm clearance and contact before activation.
4. Six unmodeled Q23-owned outlines cross boundaries. See outgoing_buildings.csv. In particular 274846116 belongs to Q23 at X −1669.122, with 44.017 m² across Q08. Keep that building whole under Q23. Coordinate incoming footprints with their owners before filling the other 54 sites.
5. Full ground checks use the binary triangles. All ten axes covered, 18 exits, zero missing and overlapping plan area. The two 7.5 m Kirova widths and 0.65 m shoulders are estimates. Matching 351 profile knots and six Q08 exits also passed the installed preflight. Q08 binary mismatch spans 0.2003 mm of the shared 300 m. Q22 has three provisional reciprocal crossings and matching preview elevations. Its gravel comparison excludes shoulders and lacks an actual neighbor mesh. Q24 and Q46 remain unpaired. Review median continuity, paint, paths, driveways and grade in the joined district. Elevation agreement measures digital continuity only.
6. Checks do not certify visual accuracy, gameplay, doors, wheel clearance, colliders, shader conversion, LODs, streaming or performance. The Blender meshes have 979 closed oriented components. Parts may overlap inside assemblies. The whole building is an opaque exterior study. Integration lead owns Atlas and shared edits. Carry attempts.csv into the blocked and attempts lists under fresh global IDs. Keep unfinished items open. No claim, upload or publication.

## Reproduce offline

Run from a preserved copy in the same sibling layout. The following overwrites generated outputs, including the .blend. Save manual edits first. Python uses the existing GIS environment. No source photos or network required.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$env:PYTHONUTF8='1'
$py='D:/Unity/Projects/Tavda-Kirova-Review/env/Scripts/python.exe'
$b='D:/Unity/Projects/Tavda-Tools/blender-4.3.2-windows-x64/blender.exe'
& $py -B ground.py
& $py -B site_data.py
& $py -B inventory.py
& $b -b --factory-startup -t 2 --python-exit-code 1 -P model.py -- Bazhova Kirova West_wall Lot Plan Rear District Westbound Eastbound Base Oblique
& $py -B review.py
& $py -B tests.py
& $b -b --factory-startup -t 2 Q23-274254811.blend --python-exit-code 1 -P reopen.py
~~~

Omit the trailing double dash and camera names to regenerate without rendering. The generation run matched 19 core data hashes in repeat.sha256. The saved Blender file was reopened and checked separately. The tests read pinned Q08 and provisional Q22 files in adjacent folders, with input hashes recorded in checks.txt. The HTML preview was checked in desktop Chrome with Ground only and All Q23 selected. District verify.py was intentionally excluded because it regenerates shared files.

survey.py documents the original extraction, separate from offline regeneration. It requires the three inputs work/osm.json, work/terrain.png and work/glo.tif at the URLs in evidence.md. Their hashes are in source.json. A live OSM extract can change. Preserve the bundled source subset for repeatability.

## Next check · Astra High

Obtain an unobstructed calibrated look along the Kirova verge at u −4, 0, 4 and 7. Measure shoulder, near bank, channel bottom and far bank, or document a confirmed absence. Resolve the entrance and east wall, fence breaks, green trim, roof span and row layout at the Q08 edge. Repeat the four sections on actual meshes and colliders if terrain is changed. Recheck low sunlight, culling and both approaches at 1.72 m in Unity 6000.3.30f1 and the Player, then seek owner review.
