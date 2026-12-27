# Q01 · 33 Pushkina · 274846134

**September 2024 inspection available.** The [Editor checks](../Desktop.md) covered the shared mesh swap, roof and wall hits, release in gate and legacy modes, and reinspection. Reuse Model16/P33 unchanged. Keep the baseline available and the June 2019 Kirova opening independent. The original lot is part of shared Q01 meshes. Neither hiding the entire row nor sending this ID to `street.Lots` can replace it correctly.

## Replacement contract

Use [exclusions.json](../../../tools/District19/P33/exclusions.json) with the pinned original files. Intervals count triangles from zero, inclusive start and exclusive stop. Visual indices are local to one material. Physical indices address the flattened collider stream after `TavdaQuarterMesh.Solid`. Use one method per stream. A filtered Q01M fed to `InstantiatePart` already rebuilds its collider. Applying the physical exclusions again would remove unrelated triangles.

| Original cache | Remove visual | Remove physical | Keep |
| --- | ---: | ---: | --- |
| q01_g3_ne_row.bytes | 244 | 88 | Every other house |
| q01_static_details.bytes | 96 | 96 | Shared posts and remaining way 93323567 |
| One vegetation cache | 242 | 38 | Other vegetation and existing specialist selections |
| **Total per active comparison** | **582** | **222** | Terrain, walk, roads, shoulder and optional objects |

Use `plants-strip.bytes` for enabled frame 0. The frame 2 gate variant and disabled-study original vegetation have their own indices for replay. Never stack the three masks. Keep the vegetation parent active for children when toggling the parent's renderer and collider. Restore the original state on a direct switch, deselection or unload. Merge other authorized selections on the original buffers before reindexing. The P31A and Q01P source selections share no P33 indices.

Retain `metal_fence_dark` [5276,5286) east and [5346,5356) west once. The new F04 and F06 visuals meet them with 9.07 and 6.39 cm² of projected overlap. The solids stop 48.2 and 54.3 mm short, respectively. These are the only residual Q01 projected contacts found outside ground and roads. Preserve the geometry and test narrow hits at both joins. F06 is a provisional closed run. F05 is a thin visual fixture.

Only seeded trees on plants.csv lines 130 and 247 overlap the garden skin in plan. Both centers lie outside it, by 0.619 and 0.114 m respectively. The crown of 130 crosses the edge. Both trunk and crown of 247 cross it. Suppress the complete seeded components in this comparison only, including trunk collision. Keep 190, 281, 337 and the separate 31A selection for 252 intact. V1 is the reconstructed front tree, with a provisional base and canopy. This choice does not establish a surveyed property line or the absence of real trees.

## Offline replay

Use the [checks and pins](../../../tools/District19/P33/findings.json) for world coordinates, rays and hashes. Apply the placement origin once in metres with zero yaw. Use the building bake for the visual GLB and geometry-only collision bake for the solid GLB. The importer produced 80,458 visual and 248 collision triangles, 23 materials and 46 matching maps. Every closed component had positive signed volume. The drape and folded leaves are open surfaces by design. Preserve sRGB albedo, linear normals and two-sided leaves. No re-export is justified.

The visual hull clears the Pushkina road by 1.147 m and the shoulder by 0.497 m. Solids clear them by 3.456 and 2.806 m. The visual plot follows the district walk at +16 mm and adds no floor collider. Plot gaps to the checked Model16 versions of 31A and 52 are 0.059 and 15.377 m. The eastern extent stays 3.151 m inside Q01. The 35 Pushkina mesh bounds clear it by at least 5.94 m along X.

Keep the original eye and target at 46° vertical FOV. Eye height is 1.7200040083732588 m above the district walk. The center ray meets leaves visually and the house physically. Use the separate roof probe for a repeatable solid hit. The east approach intersects the old dark fence before suppression and reaches the two risers after suppression. The tested approach stops 0.632 m short of the first riser. The door stays closed. Its simplified collider is recessed approximately 0.107 m behind the visible panel.

## Visual evidence and limits

Reviewed Model16/P33 `review.jpg` and `previews/{context-west.jpg,context-east-approach.jpg,threshold.jpg,kirova.png}`. The CPU views show the stepped blue and weathered roof, blue pickets, western closure, east approach and transom. The Kirova silhouette comparison omits other foreground and relief. Recheck the distant crown of 247 and the new roof with the actual chosen foreground.

The source pack's `evidence.md` and `registration.json` relate September 2014 street views to the September 2024 overhead study. April 2021 is a separate comparison. Local roof registration remains uncertain by metres. Rear wall openings, west gate function, tree base, seasonal beds and garden cover shapes remain provisional. Keep house, yard and garden reviews open. No imagery redistributed.

Check the visible joins and individual PhysX hits in Editor and Win64 Player, walk the east approach and verify restoration. Owner acceptance remains open.

[Building](https://www.openstreetmap.org/way/274846134) · [Street](https://www.openstreetmap.org/way/46033690) · [Enclosure](https://www.openstreetmap.org/way/93323567) · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) · [Terrain attribution](../../Q01/TERRAIN_ATTRIBUTION.md)
