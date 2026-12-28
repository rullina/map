# Materials and permissions

The tree mesh, crown layout and four maps are original project work. T002 reuses the team's T01 utility code for mesh construction, packing and material setup. It has its own stem profiles, bough coordinates, UV scale, foliage panels and surface artwork. T001 appears only in comparison renders. Do not import another T001 from this package.

| Input | Mapping and use |
|---|---|
| materials/collar.png | 512 × 1024. Original pale bark with dark collar, streaks and horizontal lenticel-like marks. One wrap per section. 5.4 m nominal vertical repeat on the lower trunk. Shorter bands on slender upper sections. Shading estimate. |
| materials/relief.png | Matching tangent-space relief from the authored bark height field. Non-color, normal import. Check handedness in the selected importer. |
| materials/twig.png | 512 × 1024. Original longitudinal grain and irregular dark flecks. One wrap, 1.2 m vertical repeat. |
| materials/shoot.png | 2048 × 2048 RGBA. Four hand-specified procedural terminal spray types with serrated blades and midribs. Folded mesh panels roughly 0.4–1.1 m each. Individual leaf shapes are inferred. Mask 0.46, two-sided. |

Use sRGB for color, linear coverage for alpha, white tint and no metal. Roughness is 0.82 for bark, 0.86 for thin wood and 0.73 for foliage. URP smoothness equivalents are 0.18, 0.14 and 0.27. Project colorSpace 1. Lighting and occlusion in Blender, no photographic projection or baked shade. The Blender GLB exporter warned that a texture used multiple node references and takes the first sampler. One shared sampler with linear filtering and mipmaps was intended. Four embedded PNGs were checked pixel-for-pixel. Verify URP appearance, sorting, shadows and mip coverage in the target build.

Images from the school vicinity, Google contributor panorama, Google satellite, Esri, Maxar and Vantor are for visual comparison only. See evidence.md for credits. No third-party image files or extracted colors are included. This handoff grants no rights to redistribute source imagery. The diagnostic frames show original models and Q01 project proxies.

Derived geography © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. Keep the district's docs/Q01/TERRAIN_ATTRIBUTION.md with integration. The vertical datum and DEM provenance need review before any external release.
