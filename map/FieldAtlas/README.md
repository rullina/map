# Field Atlas source

Build an offline desktop snapshot from the reviewed district. Use the local Model16 and District16 artist handoffs on the integration PC. The exported HTML needs no Python or server. See [the field guide](../../docs/District18/FieldAtlas.md). This folder holds the scripts and dependency license. Machine-generated payloads and screenshots ship in the separate offline viewer.

From this directory with Python 3.11+, NumPy and Shapely installed, run these steps in order. Adjust local paths for a relocated integration tree. The source records in AtlasCards/cells.json identify local images. The original tree uses D:/Unity/Projects.

```powershell
python AtlasTerrain/generate.py ../..
python AtlasModels/pack.py --details ../../Assets/StreamingAssets/Details
python AtlasModels/pack_kirova.py --project ../..
python work/atlas/pack_atlas.py . ../../../../Tavda-Field-Atlas --project ../..
```

Use a desktop Chrome install and Playwright in Node's module path. Run both tests from this directory after creating an outputs directory for test captures.

```powershell
node work/test-atlas.cjs ../../../../Tavda-Field-Atlas --all
node work/test-flight.cjs ../../../../Tavda-Field-Atlas
node work/test-wave.cjs ../../../../Tavda-Field-Atlas
```

Three.js 0.160.1 comes from the npm registry. The classic bundle has SHA-256 170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa. Keep the MIT license and terrain and map attribution with every local edition. Regenerate after model changes and refresh the report inventory, image captions and approved dates separately.
