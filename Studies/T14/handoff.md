# T14 integration handoff

Start with [Review.png](Review.png). Open T14.blend in Blender 4.3.2 with the ten texture PNGs alongside it. The 2014 collection is displayed first. Switch both viewport and render visibility by date. The source contains only specialist geometry. Context appears in the renders only.

## Placement

Parent Q14-274846255. One metre per unit. Place the export root once at world XYZ **(−747.5792081180135, 36.99900816357671, −49.99358331562844)** with identity rotation and scale. Under the existing SW property root use local zero instead. World axes east, up, south. Unity local XYZ = (−Blender X, Blender Z, Blender Y). FBX uses −Z forward, Y up. Inspect the actual importer mapping before enabling. SE control should land at local (+10.463976053712827, 0, +3.194869385918942). W14 base should land at (+2.7264474577688134, 0, −23.27844840423856). Resolve reflection and check winding before use. [Placement](placement.json) gives exact object pivots and bounds. They already include offsets. Do not add a second offset. Geographic and botanical uncertainty remains as recorded in [evidence](evidence.md).

## Selection and duplicates

All variants default off for integration. Use the prefix T14.274846255. for every suffix below. See [replacement.csv](replacement.csv) for exact parent groups and [ground-audit.json](ground-audit.json) for material areas.

| Export | IDs | Selection |
|---|---|---|
| W14.fbx | W14 | September 2014 only. One verge tree, no parent equivalent. Confirm ownership before adding. |
| F19.fbx | F19 | June 2019 only. Partial east crown. Older pickets and garage are absent from the 2026 parent. |
| Plan24.fbx | B24A–D, B24W, P24A–B, E24, N24 | September 2024 only. Nine upward-facing reference surfaces with a 12 mm display offset. Hide from street views and physics. |
| Front26.fbx | F26G, F26P | July 2026 front comparison. Hide Yard.Front_shrub once. Retain the screen, ground bed and blue gate. No exposed bases. |

The parent binary property uses material batches. An object name filter on that cache cannot remove an individual proxy. Use Q14's ground-only manifest plus a single property FBX with selected objects hidden, or have the parent owner filter before rebuilding the property cache. Never overlay two complete properties. No specialist colliders supplied. Suppress any matching generated proxy colliders in the comparison state. Preserve the parent walk mesh. For the plan only, suppress three canopy proxies, four row proxies, both pale covers and their ground colors as specified. No replacement tree count is justified for E24. Keep B24W separate from the stronger four traces.

## Materials and limits

All leaf and bark maps are original 256² procedural work from textures.py. The base texture uses sRGB. Use a linear tangent-space normal map, metallic 0, white tint and smoothness from materials.json. UVs span one leaf, about 0.08–0.17 m in the model. Wood wraps once per circumference and repeats every metre along each segment. Plan colors are display codes. No external texture license, baked shadow, measured reflectance or species claim. Check URP color space, occlusion, grazing highlights and normals at import. Each visible crown is individually shaped. The unobserved lower portions of F19, F26G and F26P are intentionally open space. W14 has estimated twig detail. These are partial studies, without production LODs or gameplay certification.

## Next review

Astra High for the Q14 owner or integration lead. Obtain a current west-fence view looking east from Gagarina and a clear rear oblique tied to the green garage, shed and gate. Resolve stem bases, survival, eastern ownership and the function of the bands before promoting any date. Check matched front, side, overhead and reverse approaches in Unity 6000.3.30f1 URP 17.3.0. Verify scale, clearances, culling, ground contact, collisions, performance, Editor and Player separately. The lead owns Atlas updates and owner review. [Access backlog](access.json) records alternatives and remaining gaps. Local transfer only.
