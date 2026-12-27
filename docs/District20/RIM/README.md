# Walking at Q32

The previous walk check allowed a 40 mm diagonal to cut through missing Q13. From world XZ (−468.700, 93.672), move equally east and south. The southwest footprint corner starts 20 mm west and 8 mm north of (−469, 94). Both endpoints have full ground support. The midpoint lacks it. The old controller crossed on held input. See [results](results.txt).

The proposal keeps the center, four corners, slope limit, height limits and rollback. It checks the actual displacement after settling and each resolved substep. The floor covers whole 300 m grid cells. A 0.64 m square intersecting a missing cell has a corner inside it. A straight corner path shorter than one cell per axis can enter and leave an unloaded cell only across adjacent sides. Crossing order identifies that cell. A downward ray 1 m inside both sides tests membership on the dedicated floor, independent of slope there. Simultaneous crossings only touch the vertex. The existing ground rays still decide endpoint support. Displacements of one cell or more on either axis fail closed.

Ground following uses the same intervening cell check for each step and the 50 m slope readout. From XZ (−469.1, 93.95), a 0.2 m southeast step has two supported endpoints and an unsupported midpoint. A southeast grade from (−490, 90) crosses the same gap. The same grade from (−440, 90) stays on Q33 and Q32. Test both directions. Direct placement may still jump between loaded areas.

The probe now expects 25 cells, 171 exits, 513 sampled positions and eight retired controllers. It checks the former Q33 edge, unsafe starts, the diagonal cut, two southern approaches and both exposed sides near Q13. The active collider controls coverage. Loading Q13 removes the restriction there.

## Offline replay

Use the proposed walk source, Python 3.12, a .NET SDK with its reference pack and an existing scratch directory. Tested with SDK 10.0.405. From the repository root after HQ stages the proposal, run

```powershell
python -B tools/District20/RIM/check.py --work $scratch
python -B tools/District20/RIM/check.py --work $scratch --district Assets/StreamingAssets/quarters/district.json
```

For a separate overlay, pass `--map PATH` and `--walk PATH` to the same script. Without the patch the diagonal assertion must fail. The first run uses the 24 baseline cells plus Q32. The second uses the staged floor triangles in world XZ with a single origin translation. Both use U01 controller doubles. The additional Q13, District 19 and Q01-only controls use synthetic selections. [Input hashes](inputs.sha256) cover the latest replay with LF-normalized text and the original district bytes. The projected test calls the shared segment predicate. Native review also checks its use by the G camera.

The tests cover a straight chord between controller poses on whole grid cells. They cannot inspect the internal path of a PhysX slide, holes inside a cell, terrain grades, props, native contact or player input. A centerline pass cannot establish full road or shoulder coverage at Q13. HQ should replay all four rim approaches in Editor and Windows. Confirm the chosen road positions remain clear of obstacles, rollback holds without drift and reverse input works. Keep the Srednyaya shoulder open pending Q13.

Approaches use the repository's Q33 and Q32 seam data. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See [Q33](../../Q33/seams.csv) and [Q32](../../Q32/seams.csv).
