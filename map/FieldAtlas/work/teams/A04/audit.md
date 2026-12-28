# A04 · Tavda Field Atlas Q01.18

**Keep the dated models. Correct the comparison labels and mark the miniature as illustrative wherever dates appear.** The miniature gives both Kirova houses complete gable roofs. The detailed studies show a hipped roof at 57 and an exposed frame at 59.

Paths below use `outputs/Tavda-Atlas/`. Matching UI sources are in `work/atlas/`. S = `D:/Unity/Projects/Tavda-Stitch` (modified checkout at `169e020`). M = `D:/Unity/Projects/Tavda-Map/Model16`.

## Owner-facing corrections

- **57 Kirova** · `atlas.js:187–189`, `chapters.js:16–21`. Replace “Earlier yard” and “2024 inspection” with “Previous model · June 2024” and “Detailed model · June 2024”. Both use the same date and camera. The 2019 plaque identifies eastern log house 274846201. The western brick house 274846200 likely reads 55. Keep the alias unresolved. Closed garage doors and rear boundaries are estimates. See `S/tools/District16/Street18.cs.txt:50–56` and `S/docs/District18/evidence.md`.
- **59 Kirova** · `chapters.js:10–15` and roof quiz. Use “Much of the upper roof covering is missing.” Outer slopes survive. The owner identified fire damage. Cause, timing and scorch pattern remain unverified. Keep June 2019 versus June 2024 at the same camera. Label the later view “Low masonry and metal sheets”. Keep 59A separate. See `S/docs/District18/K59/evidence.md:15–18` and `S/docs/District15/Kirova/GROUND59.md`.
- **T57** · `district.js`, `terrain.js:227–241`, Q02 card. Add “The tree beside 57 is illustrative.” The miniature includes N2 at X −1142.276, Z −155.052 m. T57-N2-74 is on hold with zero placements or replacements. The mask is diagnostic only. Keep the provisional June 2024 H24 hedge separate. See `M/T57/placement.json`, `M/T57/handoff.md`, `M/Q02/handoff.md`.
- **School and vegetation** · `cards.js` Q01, `chapters.js:27–31,58` and tree quiz. Keep School No. 1, 29 Pushkina, September 2024 reference and illustrative interior. Label the viewer “T001 · July 2020” and the capture “T001 and T002 · estimated bases and crown split”. “Hide leaves” is a preview. E03 demonstrates painted twig loss at 77 Lenina. Leave that effect unconfirmed for T001. See `S/docs/Q01/INTERIOR.md`, `S/docs/District15/Sources/T01/placement.json`, `reports/E03.md`.
- **Vehicles** · `chapters.js:22–26,45–49`. Identify the June 2019 right-sidecar motorcycle at 57 and the separate 8 July 2026 truck at 59A. Makes unknown. Keep six estimated school positions for 20 September 2024. V01-07 appears only in the shoulder comparison. “CarsOld” is previous geometry. See `S/docs/District15/Sources/V02/placement.json`, `S/docs/District15/Sources/V01/evidence.md`, `S/Assets/Scripts/Tavda/TavdaStudies.cs:298–304`.
- **Terrain and weather** · `atlas.js:101`, `chapters.js:40–44,68,75–78` and rain quiz. Use “2026 light over a mixed-date miniature” and “59 Kirova stays in June 2019” for its Unity light captures. The 28.82 m range is relative model relief. Q04 flatness applies to the tested shoulder at Z −496 m. A pool can sit **below** its lowest spill edge. The proposed 20 mm pool behind a 30 mm rim is synthetic. See `district.js`, `reports/E05.md`, `reports/E10.md`.
- **Research links** · `atlas.js:246–251`. E03/E09/E10 contain 27 unresolved relative references. E05 has 11 machine-specific file links. Only HTTPS links become clickable. Show readable source names and flag local-only references.

## Python validation

Seven UI files matched source. All 71 district source hashes and 48 image filename hashes matched. Both comparison pairs matched the archived PNGs and camera records. The 24 cells share 38 borders with no open interior terrain edges. Static checks only. No traversal, rendering or owner acceptance tested.
