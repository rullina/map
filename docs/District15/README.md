# Tavda · Q01.15 · local integration

26 December 2026 · Unity 6000.3.30f1 · URP 17.3.0 · review only

Open the project root and run **Assets/Scenes/TavdaMain.unity** in Play Mode. The starting view is 57–59 Kirova. All other desktop chats have finished. The owner stopped new assignments and requested a local merge. No new Windows Player, remote publication or owner approval is recorded for this revision.

[District](captures/MergedDistrict.png) · [Before](captures/CloseBefore.png) · [Merged](captures/CloseAfter.png) · [Median](captures/KMedian.png) · [School pair](captures/GateTrees.png) · [Bazhova](captures/BZ17.png)

## Scope

The 24 connected 300 m cells span X −1969 to −169 and Z −1106 to 94. Their 2.16 km² ground uses the same native heights and diagonal on both sides of each border. The source DEM is coarse. The model does not establish the depths of individual ditches, ruts or potholes. Height is 44 m plus Unity Y. Visible relief is at actual model scale.

- 227 site IDs, 66 base modules, 207 views. IDs include held and historical cases. This is not a count of finished houses.
- Q01 retains 40 listed footprints and the school. Q02 has 18 property studies. The 59 Kirova June 2024 edition and the earlier shell are mutually exclusive.
- Q03 has 36 paired studies and 17 retained sites. Q06 has 19 and 6. Q04 contains 56 site studies, including three yard-only cases. Six additional Q04 candidates remain outside the active hierarchy.
- Q05, Q07, Q08, Q14, Q16 and Q23 contain selected properties. G08 replaces its traced garden once. See [asset sources](specialists.json), [seams](borders.csv), [Kirova roads](Q02-roads.json) and [ingress register](handoffs.csv).
- The remaining cells are mainly terrain and road coverage. The perimeter is open for future work. Nothing is scheduled.
- The numbered directories under Sources are incoming reports. Their relative links reference the original work folders. Their earlier seam holds are superseded only where the combined border and Play Mode reports prove a correction.

## Controls and chronology

Tab opens the view list. Right mouse aims. WASD and Q/E move. G follows the ground at 1.72 m. M switches between district and school. I selects a school floor. V and B switch plant and illustrative detail groups. K compares Kirova, U compares Q04, J compares Q03 and Q06. T restores the earlier vegetation and parking. Y cycles observation sets. A date refers only to the identified subjects.

The default shows six estimated vehicle positions for September 2024 and registered ground cover. A seventh shoulder position is isolated in the comparison. The older sidecar and 2026 truck never appear together. Neither a make nor exact body details are established by a roof outline. The school tree pair uses a July 2020 study and an explicit camera visibility mask. The 60 Kirova pair uses the supplied middle detail level. The ten southern median trees are inferred from 2018 stem observations. Q23 is a July 2026 study. Q07 uses four principal envelope interpretations plus a separate provisional fifth.

In the 57–59 Kirova view, 24 exact generated entries were isolated in a 92 × 39 m strip. The [mask](plant-mask.csv) records the original geometry and shows the separate gate inspection exclusions. Each original collider returns with its source geometry. Leaf envelopes with no reliable ground support are available only in the labeled aerial comparison. The June 2024 shoots and June 2019 upper crown are partial dated observations. Some more distant trees and unmeasured plots still use earlier faceted estimates. A planted footprint does not establish stem count.

## Checks and limits

[Unity output](unity-review.txt) · [mode checks](review-modes.txt) · [119 contact probes](Probe119.txt) · [source geometry](../Q01/validation.txt)

All 38 reciprocal borders passed the 1 mm limits. The Q14 corner now includes the Srednyaya shoulder across Q33. Q35 completes way 132401373 at the Q15/Q16 corner. Unity walked 164 crossings in both directions, 78,720 steps, zero failures. The 24-cell overview was refitted inside the 1,500 m camera range. Physical keyboard and mouse behavior, current Player behavior and frame performance remain unverified.

At 1 Kalinina Passage the six low contacts are stair faces with a maximum measured rise of 187 mm. At 35 Kalinina Street, the front approach clears. The side fence still intersects six probes. The photos do not establish a gate. The two legacy contacts P058 and P059 both resolve to the retained Q06 detail mesh. No speculative cut was made.

[Held work](../../Studies/README.md) includes the six unselected Q04 variants, Q20 footing and footpath conflict and T14 date-specific vegetation. Preserve the base and independent measurements. A complete 1:1 reconstruction, rear appearance behind occlusions and exact garden contents remain unverified.

## Reproducibility

Use tools/verify.py for the existing source checks and map/build.py --check to validate the offline Atlas. The Unity menu item **Tavda 3D / District - Check joins and both loading modes** runs inside Play. The diagnostic scripts in this folder are statement-runner inputs with local output paths. See tools/District15 for deterministic assembly from the frozen local handoffs. The shipped caches allow the scene to run without specialist work directories. Do not overwrite the source branch with an early handoff.

Terrain and maps retain their source notices in the individual reports. Data from [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. [Overhead registration](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/18/78892/178589) and [Kirova street reference](https://www.google.com/maps/@58.0446907,65.2549138,3a,43y,353h,92t/data=!3m4!1e1!3m2!1spV7OTKLX2wCQG3aQ0moBWg!2e0?hl=en) were used as references only. No third-party street or aerial pixels are included in the new review captures.

The integration is frozen. Any later reassessment of the held geometry would require an explicit owner request. Recommended effort for cross-cell review is Astra High.
