# District 20 · School approach and Q32

**[District 20 merged](https://github.com/rullina/map/pull/48).** [Walkthrough](Walkthrough.html) · [39 borders](borders.csv) · [Ground sources and measurements](../Q32/README.md) · [Previous Windows evidence](../District19/Desktop.md)

## What changed

- **107 Kirova.** The ground extends 300 m south of Q33 to Z 394. The 25 cells share one 2.25 km² floor with 6,134 vertices and 11,608 upward triangles. The original 164 exits remain in order. Seven new crossings join Q32 to Q33. The measured peak mismatch on the new border is 0.0003 mm across 52 knots, with matching surface intervals. This measures mesh continuity only. It says nothing about survey accuracy.
- **Outer rim.** The boundary is 6,600 m long. West Q13, south Q31 and east Q59 remain outside Q32. The 31 additional map outlines do not represent loaded houses. At 107 Kirova, 159.835 m of the former southern cut was in the reference frustum. The Q13 cut is still visible in the ground projection. Check the Srednyaya shoulder and the [corner walk](RIM/README.md) in both directions.
- **29 Pushkina.** Compare [the school](SCH/README.md), [sign](SIGN/review.md) and [entrance](SQA/README.md) at the Gate and RearSchool poses. All 131 modeled windows received [recessed glazing and trim](SCH/optics.md). Both blank closures remain intact. Door clearance and 12,375 original school collision triangles are unchanged offline. No dated rear photo establishes the wall finish or window count.
- **Trees.** [32 school previews](TREE/README.md) use 32 flared stems and 32,256 two-sided leaf sprays in September frames 0 and 5. Individual stems and species remain estimates. The two July 2020 gate trees and the other dated strips keep their own geometry. The five Pushkina inspections still substitute their historical remainders. Check clearance, lighting and restoration after each switch.
- **Parking.** The [placement record](CARREF/provenance.md) supports position and tone. Six [closed bodies](CAR/README.md) and [24 wheels](WHEEL/README.md) add 137,136 render triangles. Original colliders stay separate. Frame 5 alone shows the disputed seventh car. Make, orientation, glazing and paint are illustrative.

## Rebuild and inspect

Use the documented Q01 environment, one numerical thread and a disposable checkout with the tracked District 19 inputs or their current derivatives. No network or external capture packs are needed for this sequence. The historical District 15 team compiler verifies its own source snapshot. Preserve those pins.

```text
python -B tools/District20/Q32/ground.py
python -B tools/District20/Q32/check.py
python -B tools/district.py
python -B tools/District20/coverage.py --write
python -B tools/District16/grade.py
python -B tools/District16/verges.py
python -B tools/Q01/generate.py
python -B tools/District20/SIGN/check_sign.py --sync-parking
python -B tools/District20/CAR/parking.py
python -B tools/District20/TREE/school.py
python -B tools/District20/TREE/canopy.py --root . --out Assets/StreamingAssets/Details
python -B tools/District20/WALKDOC/build_walkthrough.py
python -B map/build.py
python -B tools/verify.py --final
```

Review [the planning Atlas](../../index.html), then rebuild [the separate Field Atlas](../../map/FieldAtlas/README.md) with the original handoffs. Prior property and walking sessions belong to their original releases.

## Offline results

The desktop browser opened all 25 cells, selected the seven crossings, restored a District 20 walkthrough and rejected a mismatched route fingerprint. The historical sheet retained its 328 directions. The planning Atlas exported Q32 with an empty checklist. The separate Field Atlas passed its 29-model desktop replay and five-beacon flight. Its 41 ledger records include 26 inspections, one Unity source and 14 holds.

The school entrance retained 4.300 m gate clearance and passed 1,374 sampled approaches per floor. The 24 tire contacts matched rendered gravel and the joined ground within 1 mm. The canopy geometry passed twice with identical vertices and indices. All 116 TVD1 shapes passed the material audit. The walking fixture passed 1,803 assertions on the projected district, including both directions of the ground camera and grade segments at Q13. The Editor and Windows C# sources compiled using Unity 6000.3.30f1 references.

## Automated desktop results · 29 December 2026

At `f902f12` Unity 6000.3.30f1 Play Mode checked 208 cameras, 342 directions and 82,080 ground steps. No traversal failed. Both exterior school probes passed. The Windows x64 build and visible Player passed. Each runtime tested the four rim approaches, Q13 rejection, district framing, 26 parcel switches, 105 interior visits and 6 solar samples. Each restored the opening image byte for byte. Among 35 paired 1600 × 900 renders, 25 matched across runtimes. Maximum channel mean absolute difference was 0.000222 on a 0–255 scale. The Player also saved its HUD.

A separate 32-view run on an RTX 3060, D3D11 and vSync 1 recorded 9,600 steady intervals. Overall rate 74.70 FPS, slowest view 69.19 FPS, worst p95 22.12 ms. The first Q22 switch took 480.17 ms. Per-frame CPU/GPU counters were unavailable. This run does not measure uncapped throughput. [Physical input](https://github.com/rullina/map/issues/46), focus recovery and owner acceptance remain separate.

These counts describe the merged revision. For the later Q16/Q17 surface revision, [rebuild the park](../Park/README.md) before checking borders. The later replay adds three named park views.

Source credits include © OpenStreetMap contributors, ODbL 1.0, [terrain notices](../Q32/TERRAIN_ATTRIBUTION.md) and [Q01 sources](../Q01/SOURCES.md). Preserve the original terms and access to the derived source cache.
