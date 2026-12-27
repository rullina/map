# Q04 · 6 Proletarskaya

One September 2024 inspection covers the five-storey [block at way 128848219](https://www.openstreetmap.org/way/128848219). The [north-up comparison](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=65.2554,58.0448,65.2621,58.0485&bboxSR=4326&format=jpg&imageSR=3857&size=1184,1235&f=image) and three mapped west entrances establish the subject. Hidden surfaces, individual steps and exact alignment need independent evidence. See the [terrain credits](../../Q01/TERRAIN_ATTRIBUTION.md). Geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

## Selection and return

Both existing halves belong to East in Q04. The new building crosses Z = −506 m into Q05. The [filter](../../../tools/District16/proletarskaya.py) removes 69 of 179 home triangles and 960 of 1,206 detail triangles. Keep the remaining 110 and 246 triangles respectively, including their collision. The inspection adds 44,884 visual and 6,708 solid triangles. Leave Q05, both ground meshes and the district walking surface unchanged. Keep the five other unresolved sites on hold. U restores the previous layer.

## Replay

From the repository root run the [seven tests](../../../tools/District19/Q04/test_proletarskaya.py) using a trusted copy of the original Model16 handoff. Supply a clean baseline as MAP_BASE.

```text
python -B tools/District19/Q04/test_proletarskaya.py --root MAP_BASE --source MODEL16/Q04 --baked . -v
```

The offline replay checked the exact complement, collider ownership, input changes, repeated writes, rollback, station clearance, 89 seam samples and 63 tread pairs. The [desktop review](../Desktop.md) uses downward rays from Y = 60 m on each side of the seam. At X = −822 and Z = −506.1 and −505.9, the original roof is 45.792889 m high and the inspection roof is 45.801542 m high. A single hit must identify the expected collider within 1 mm. Check both neighboring roofs before, during and after replacement. These tolerances test the reconstruction, independent of real-world survey accuracy.
