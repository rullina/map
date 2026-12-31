# School41 material and data provenance

Scope: `Assets/StreamingAssets/school40`, the fictional `q01_game_homes.json` catalogue, its interior textures, the associated Q01 bake and `Assets/Resources/School*.bytes`. The folder name `school40` is retained for loader compatibility.

## Geography

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This attribution applies to the underlying mapped footprints, roads, parcel identifiers and derived geodata, including the corridor building shells. Keep it with derivative data. See [Q01 sources](SOURCES.md), the [district source catalogue](../SOURCES.md) and [the project workflow](../WORKFLOW.md).

Street photographs and panoramas are visual references. [The review](SCHOOL41.md) identifies the dates and limits of the comparison. The new game payload contains procedural meshes, authored drawings, generated textures and the materials credited below. It does not distribute the reference photographs, scraped pages or map tiles. The game screenshots in the gallery are original Unity captures.

## Materials

The following scan sources are recorded as CC0 1.0. Keep the existing project notices for derived files and materials. CC0 does not describe the entire project.

| Material | Source credits | Project usage |
| --- | --- | --- |
| [asphalt_02](https://polyhaven.com/a/asphalt_02) | Rob Tuytel | Existing asphalt maps |
| [grass_ground](https://polyhaven.com/a/grass_ground) | Charlotte Baglioni | Existing grass maps |
| [rough_concrete](https://polyhaven.com/a/rough_concrete) | Dimitrios Savva | Existing concrete maps |
| [stony_dirt_path](https://polyhaven.com/a/stony_dirt_path) | eye-candy.xyz | Existing ground maps |
| [concrete_wall_004](https://polyhaven.com/a/concrete_wall_004) | Charlotte Baglioni, photography. Dario Barresi, processing | Project wall colour and normal derivatives |
| [weathered_plank_siding](https://polyhaven.com/a/weathered_plank_siding) | Dimitrios Savva | Project siding colour and normal derivatives |
| [white_stucco](https://polyhaven.com/a/white_stucco) | Amal Kumar | Diffuse and OpenGL normal maps |

See [District 16 material records](../District16/materials.json), [Q04 provenance](../Q04/east-licenses.json) and [the Kvartal 01 school credits](https://github.com/rullina/kvartal01/blob/5d2cb239c01fd61aa0a1c753b62ce248bdadeac6/credits/school.md).

## Project assets

- The library packet adapts asset 4, `room203_bookcase_cabinet_wall_v2`, an original rullina/kvartal01 procedural model by Gemini with ChatGPT refinements, from the environment collection for steps 1–13. The project adaptation groups four resized cases with glass doors and an embedded birch texture. Preserve the source credits above.
- The 12 numbered school texture pairs, birch and grove atlases, ground wear, leaf cards, plant batches, verge data, car fittings and entrance details are project-generated material. The interior linen, plaster, veneer and oak maps are procedural project work. Furnishing and colour choices are illustrative.
- The `near.*.bin` files retain the exact vegetation records exported for the desktop scene. The [payload inventory](../../tools/school41/payload.json) pins game binaries and textures. Metadata identifies Unity assets without embedding third-party tools.
- Unity and its packages remain separate dependencies. Install the project version through Unity Hub and resolve [the package manifest](../../Packages/manifest.json). Do not copy a workstation package cache into the repository.
