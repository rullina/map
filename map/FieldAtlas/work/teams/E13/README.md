# E13 · Wet yard at 57 Kirova

**Synthetic moisture preview.** The June 2024 study does not establish soil moisture. Retention varies procedurally in the model's local XZ plane. Darkening starts with damp soil. At higher settings, irregular patches take on a warmer tint and tighter highlights while retaining the original grain and normals. No puddles, inferred drainage, wheel tracks, displacement or collision changes.

## Integrate

Load `mud.js` as a classic script. Create one controller after the studio accepts the loaded `house57` group. Pass the group returned by `loadTavdaModel`, without the studio plinth. Mark the scene dirty on each change. Dispose **before** the studio traverses and frees the model.

```js
const mud = window.TavdaMud(THREE, activeModel);
mud.set(0.35); // Damp. Use 1 for the strongest mud.
dirty = true;
mud.set(0);    // Restore the original material references. Can be reactivated.
dirty = true;
mud.dispose(); // Restore and release preview materials. Later calls do nothing.
```

Finite numbers clamp to [0, 1]. Other inputs restore dry. The two clones share original textures. Only the clones are released. The studio wireframe toggle survives a reset. External replacement materials stay in place.

## Receiver audit

Atlas `models.js` and `models/house57.js` identify Q02-274846201, June 2024, 115,395 triangles. Catalog SHA-256 `aea5a80b7b1ad17f4ad86b536d4392fcf03f14d444e26de48377e42ce8106065`. The loader creates one direct mesh per material. Require the exact model and source IDs, matching part and material names, opaque front-facing nonmetallic standard materials and no leaf flag or alpha test.

| Material | Triangles | Dry roughness | Decision |
|---|---:|---:|---|
| K57 Earth | 1,315 | 0.94 | Soil |
| K57 Loam | 587 | 0.94 | Soil |
| K57 Lawn | 26 | 0.91 | Preserve turf |
| K57 Apron | 43 | 0.88 | Preserve estimated hardstand and approach |
| K57 Leaf, Sedge, Dry, ShadowGrass | 55,860 | 0.76–0.84 | Protect all four. Only Leaf carries the leaf flag. |
| Remaining 23 materials | 57,564 | Various | Exclude all building, timber, fence, roof and fixture surfaces |

Mesh area by upward component of the unit face normal, in m². These figures include overlapping surfaces. The shader derives slope from position derivatives before normal mapping. Mud roughness stays at or above 0.53 on these materials.

| Soil | Full ≥ 0.99 | Fade 0.92–0.99 | Excluded 0–0.92 | Downward |
|---|---:|---:|---:|---:|
| Earth | 104.783 | 3.531 | 6.478 | 9.011 |
| Loam | 117.198 | 1.506 | 2.786 | 3.862 |

Local references include Tavda-Stitch `docs/District18/materials.md`, `finishes.json`, `evidence.md` and Atlas reports E05 and E10. Stitch HEAD was `169e02075bb565d114f188b59d79eef49b82f7f9` with local edits. Counts use the packed Atlas model.

## Restore check

Run `node check.cjs` here or pass the directory containing `models.js` as the first argument. Node 24.24.0 and bundled Three.js r160 passed. The test decodes real geometry, checks the shader edits and amount uniform, verifies all 31 material references on reset, exercises a second activation, double disposal, wireframe, external replacement and a different model ID. It fails on disposal of source geometry, materials or textures.

Image decoding is stubbed. GPU compilation, appearance and host integration remain unverified. Suggested desktop check for the integrator (Sol Medium) — lock the light and camera above the garden, compare 0 → 0.35 → 1 → 0, then repeat facing the wicket. Check the soil pattern stays fixed while orbiting, the apron and plants remain dry and both dry views match. Switch models while wet and reopen dry.
