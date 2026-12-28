# Q04 | East of School No. 1

**Independent preview. Hold district integration.** Base d67e0dc6e160cab612f5d33ccba32197382afceb, 2026-12-26. No shared loader or Atlas edits. Q01 remains the sole playable cell. No accepted checklist marks. [Source register and rights](SOURCES.md) · [Equal-scale profiles](equal_scale.svg) · [Checks](QA.md)

## Relief

X [−1069,−769), Z [−506,−206) m. North is −Z, Y up, H = 44 + Y. The 1:1 preview spans **73.228–80.999 m** on the closed surface. Minimum at (−770.561, −506), maximum at (−1069, −206.500). Range 7.771 m. Peak planar terrain gradient 6.98%. These describe the mesh. No surveyed road gradient, curb height, ditch depth or independent local datum was established.

Signed changes along clipped OSM axes in metres. Read eastward or southward as indicated. Preview uses Q01's common source. GEDTM30 estimates ground and shares Copernicus inputs. Skadi and the preview may share SRTM ancestry. No height shifts, blends or artificial depression.

| Route | m | Preview | GEDTM30 | Copernicus surface | Skadi |
|---|---:|---:|---:|---:|---:|
| Kalinina north → E | 312.8 | −1.341 | −2.117 | −1.879 | −1.497 |
| Kalinina south → E | 312.7 | −1.362 | −1.885 | −1.884 | −2.000 |
| Kuybysheva → E | 312.6 | 0.000 | +0.929 | +0.246 | −0.503 |
| Pushkina → E to Q03 | 153.1 | +1.000 | −0.055 | +0.703 | +0.811 |
| Proletarskaya → S | 311.7 | +6.000 | +8.115 | +8.099 | +6.378 |
| Zavodskaya north → S | 160.4 | +2.001 | +2.382 | +2.133 | +2.000 |
| Zavodskaya south → S | 152.9 | +2.935 | +2.710 | +2.670 | +2.649 |

Both Kalinina lines descend overall toward Proletarskaya. Their junctions with Zavodskaya and Proletarskaya sit about 1.0–1.13 m apart vertically in the preview. A uniform eastward fall would misrepresent Pushkina and Kuybysheva. Proletarskaya rises southward. Its **229–279 m** stretch starting at X −854.918, Z −285.219 warrants leveling first. The preview rises 1.070 m there versus GEDTM30 2.340, Copernicus 2.606 and Skadi 1.000 m. The larger pair shares inputs. Local road height and canopy contributions remain unresolved.

| Location and source | Δ10 m | Δ25 m | Δ50 m |
|---|---:|---:|---:|
| Proletarskaya 229 m · preview | +0.193 | +0.610 | +1.070 |
| Same · GEDTM30 | +0.444 | +0.935 | +2.340 |
| Same · Copernicus | +0.233 | +0.910 | +2.606 |
| Same · Skadi | 0.000 | +0.227 | +1.000 |
| Kalinina south 115 m · preview | +0.612 | +0.617 | −0.240 |
| Same · GEDTM30 | +0.241 | +0.235 | −0.161 |
| Kalinina south 146 m · preview | −0.430 | −1.001 | −1.001 |
| Same · GEDTM30 | −0.160 | −0.386 | −0.943 |

Steepest preview 10 m on main roads is +6.125% on Kalinina south at X −958.735, Z −451.904. The source pixels exceed the span. Treat the precise peak as interpolation. The largest preview 25 m and 50 m rises are +1.193 m on Proletarskaya from 177 m and +1.922 m on Zavodskaya south from 102 m. GEDTM30 also suggests a 1.453 m drop over 25 m on Kalinina north from station 178. Check those locations and the grass strip between the branches in the field.

[Profiles](profiles.csv) sample at integer metres and the endpoint. Blank changes exceed the available length. [Slopes](slopes.csv) lists the signed largest absolute change per complete window on integer starts. The t06 variant uses a separate 30 m Copernicus-derived triangular draft. The access lines run from the smaller endpoint X to larger X. [Junction controls](junctions.csv) include seven main crossings. Pushkina meets Proletarskaya beyond Q04 at Z −193.729. The 2024 image does not resolve every parallel track equally well.

## Model and sector review

The ZIP contains Preview.html and 21 desktop Chrome captures, including a plan and an eye view per sector. [Camera and elevation table](sectors.csv) records each sector, building count and 1.72 m eye position. Y is local. Azimuth clockwise from north, eye pitch 0°, vertical FOV 58°, viewport 1440 × 850. Plan looks down at the listed X/Z, north up, 116 m vertical span. Geometry uses true scale. Only the interactive chart enlarges relief. No previous Q04 scene existed. The comparison baseline was the Atlas row with 62 centers.

| Sector | Evidence and treatment | Still open |
|---|---|---|
| A1 | Two parallel Kalinina ways and Zavodskaya junctions, OSM well 14219698892 shown as a removable marker | Median drainage, well form and reference date |
| B1 | Double track, private roofs, partial steps 132400847 and service end | Step count and rise unknown. Continuous sloping strip only |
| C1 | Proletarskaya 6, service loop and five-level footprint 128848219 with three entrance nodes | One door north of clip on the whole owned building. Opening dimensions, surfaces and landings estimated |
| A2 | Kuybysheva × Zavodskaya red-roof pair in 2021 and 2024 | Unknown footprint for node 1823135440. No extra house |
| B2 | Narrow plots between through roads, mapped perimeter fencing | Backyards, outbuildings, gate positions and shortcuts hidden |
| C2 | Kuybysheva × Proletarskaya, both Kalinina crossings near northern edge of area | Open-side disturbed soil visible nearby. No excavation depth or date inferred |
| A3 | Pushkina × Zavodskaya and westward connection | Road profile changes and verge width unmeasured |
| B3 | Pushkina exits south, clipped soft shoulder and whole owned homes | No invented continuation past Q03 edge |
| C3 | Proletarskaya approach, eastbound Kuybysheva and open plots | Unsurveyed high-gradient candidate, gates and drainage |

[Houses](houses.csv) use arithmetic mean of original nonclosing OSM vertices to assign full outlines. Missing levels default to one. Construction tag on 274846163 remains uncertain. Building positions are mapped. Heights, colors, windows, foundations and pitched roof forms are illustrative. Exterior only. Three mapped closed entrances have recessed panels and cut wall spans. Other doors, 174 trees, 2,052.81 m of trimmed fence and one capped well marker are removable estimates. No pedestrian access through closed doors, no private-yard route claims, no sign, pole or pothole inferred from distant photographs.

**Next review · Astra High.** Resolve raw versus centimetre-rounded OSM coordinates across Q01 and its neighbors, update the shared cache validator, then run district traversal with a common approved ground source. Retain both terrain alternatives until local leveling is available.

Owner observation, district scope. Strong local grades look too flat. No fixed pose supplied. Check the approximate Proletarskaya eye preset in both directions at 1.72 m. The shared grid gives 2.115 m less rise than GEDTM30 over this cell. Cause and owner acceptance remain open. Preserve true scale.
