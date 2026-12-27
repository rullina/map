# Kirova 57 · surface register

All base color, mask and normal maps were authored for this model in the original finishes.py script, seed 57201. No source image inputs, external libraries of assets, baked shadows or photo projection. These original procedural maps are supplied for use with this work. The terrain and map notices remain separate.

[finishes.json](finishes.json) gives tile dimensions in metres, pixels per side, cutout flag, roughness and metallic for each named pair. The GLB material name adds the prefix K57. The packed Blender source and source maps share the same PNGs. The authoring library also generates the unused Bloom pair. Exclude it from integration. The 31 used pairs account for all 62 embedded visual images. Base color is encoded sRGB, with straight alpha on Leaf. Normal data uses a linear tangent frame, +Y green. Use a normal map import with no extra green inversion when using the standard glTF tangent convention. For the existing district reader account for the single UV V conversion. Use white linear tint and convert the scalar roughness to 1 − roughness for URP smoothness. Unity's project colorSpace is 1 (linear). No separate smoothness or occlusion map. Rebuild tangents consistently if the reader discards the supplied frame.

| Surfaces | Construction | Scale control |
|---|---|---|
| Log, LogWarm, Fence, Board, MossPaint, Ivory, Soffit | Bent grain, elongated fibres, local knot deflection, worn paint islands and checks. Sleeve UVs wrap around log courses. | 2.46 × 0.79 m. Wood follows each board's dominant axis. |
| End | Rings, uneven heart and radial checks centred per saw cut. | Nominal 0.302 m, sampled per log diameter. |
| Sheet | Variable fiber cement and staining. Corrugations, ridge, flashing, drips and joints use geometry. | 2.72 m square, projected from plan. About 144 mm flute spacing. |
| Iron, Flashing, Rust, Enamel, Steel, Seam, Lamp, Wire, Brick, Mortar, Stone | Graded wear, darkened joints, paint and masonry. | 0.89 m square. |
| Glaze0–2 | Dark opaque panes, variation in the lighter interior curtain response. One darker sash. | 1 m square. No transmission or emissive glass. |
| Earth, Loam, Lawn, Apron | Multi-scale clumps, aggregate, fine grit, variegated grass cover. Draped on the exact district triangle planes with 16–29 mm visual offset. | 3.72 m square. No terrain or vehicle collider changes. |
| Leaf | A drawn compound twig with veins. Four bent panels per textured spray. An observation of merged foliage, count unknown. | Mask at 0.46, full tile per spray with varying size. Two-sided. |
| Sedge, Dry, ShadowGrass | Individually bent blades over bounded areas. Color and height describe the patch. | 0.41 m square. Two-sided. |

All tints, weathering and normal amplitudes are visual approximations. The sky, three directional light setups, shadow maps and short-range screen-space darkening in review.py serve comparison only. Compare a log end, garage joint, glaze, sign, sheet and hedge in linear URP on the same side of the light before changing tint. The lead owns Unity verification.
