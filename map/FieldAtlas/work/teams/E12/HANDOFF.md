# E12 · T01-T001 autumn preview

Load only `autumn.js` as a classic script. Create one controller per loaded `tree` group.

```js
const autumn = window.TavdaAutumn(THREE, activeModel);
autumn.set(amount); // numeric 0..1
renderer.shadowMap.needsUpdate = dirty = true;
// On exit, before dispose(studio)
autumn.dispose();
```

Label as simulated early autumn. The source is the July 2020 school gate study. T01 evidence records yellowing nearby in September 2024 but confirms neither this tree's autumn color nor its leaf loss. No species claim. See Tavda-Stitch `docs/District15/Sources/T01/evidence.md` and Research18 `E03.md`. Reference checkout 169e02075bb565d114f188b59d79eef49b82f7f9 had local edits. No project or export edits.

The preview targets the current T01 hanging leaves layout and Three.js r160 shader chunks. Stable object-space variation favors greener sheltered sprays and more gold in the upper crown. The atlas supplies texture detail and alpha. The side, cutoff, and thinning rule match across color, depth and distance passes. Reset restores the original material and geometry, respecting current wireframe and visibility.

Run `node check.cjs` and `python -B check_mask.py` from E12. Both accept the exported Tavda-Atlas directory as an optional argument. Node 24 uses the real loader with image decoding stubbed. Pillow checks the actual PNG.

- 2,212 sprays. At 25%, 50%, 75%, 100%, respectively 0, 77, 150, 238 sprays shed green texels. These counts do not measure projected canopy area.
- Native PNG has 794,963 green, 80,735 protected brown and 3,318,606 transparent texels. Mixed texels at filtered edges may differ.
- CPU checks passed for deterministic timing, shader insertion, shadow mask agreement, unaffected wood, controls, reset, disposal and unrelated IDs.
- No browser, GPU shader compilation or visual acceptance. For integration, Sol Medium should compare 0 → 0.5 → 1 → 0 at fixed pose, close and distant, checking twig edges, cutout shadows, hidden leaves and wireframe. Refresh cached shadows after each change.
