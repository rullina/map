# Q20 | Northern slope | Evidence, 26 December 2026

This study uses September 2024 as its overhead reference. Street observations are dated separately. [Links](links.json), [street views](street.json) and [attempts and failures](access.json) identify the exact requests. Restricted photographs and raw API records are excluded from the handoff.

## Relief and drainage

The [Mapzen Terrarium tile](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png) reproduces all 361 Q01 height codes. The grid extends to Q20 with 20.26775 × 20.27458 m spacing. Northern rows first, floor to unsigned 16-bit steps over 70 m above 44 m. Triangles share u + v = 1. H = 44 + Y. Source epoch and vertical datum uncertain. The entire Q20 mesh covers 90,000 m² with Y from 14.000 to 24.431 m.

[Copernicus DSM](https://registry.opendata.aws/copernicus-dem/) uses the pinned N58 E065 raster, point grid from 65° E, 59° N. Bilinear interpolation, 1.5 × 1 arcsecond or about 24.55 × 30.92 m. EGM2008, WorldDEM acquisition campaign approximately 2011–15. Roofs and trees can affect the surface. The comparison tests broad relief. Neither grid measures a roadside channel.

| Route and direction | Distance m | Start H | End H | Change m | DSM change m |
|---|---:|---:|---:|---:|---:|
| Bazhova north | 312.688 | 68.431 | 60.997 | −7.434 | −6.823 |
| Lenina east | 312.525 | 59.000 | 63.000 | +4.000 | +4.481 |
| Sovetskaya west | 125.988 | 65.101 | 62.063 | −3.038 | −3.125 |

On Bazhova, from X −1543.176540, Z −806 to X −1455.091410, Z −1106, the steepest 10 and 25 m model losses start 42.544 m north of Q07. They are 0.475 and 1.188 m. DSM changes are +0.119 and −0.330 m. Over 50 m from station 22.686 the modeled change is −2.365 m versus −0.414 m. Reverse signs when heading south over the same spans. [Extrema](grades.csv) use native triangle breaks and shifted breakpoints. [One-metre stations](profiles.csv) add no resolution. Review the level 1.72 m views and equal-scale section in [Preview](Preview.html).

[Drainage](drainage.csv) samples 12 sections on both sides of Bazhova at four offsets, 96 controls. No mapped waterway in the reduced way inventory. The 2024 view shows green bands along Lenina and narrow interrupted verges on Bazhova. Shadows and approaches interrupt both. No reliable bank pair, invert, inlet, culvert, outfall or channel depth established. No ditch excavated. Survey first between stations 22.69 and 72.69 m at each break in grade, both sides, including driveway crossings. Keep terrain, walk mesh and borders synchronized when measurements justify a change.

## Image registration and access

- [WV03](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9) via scell.jpg and roof310.jpg in links.json. Esri / Vantor Vivid object 3892354 at the cell center and target, 2024-09-20, native 0.31 m, stated accuracy 5 m. North-up exports cover about 340 m at 900 px and 104 m at 310 px. [Five road checks](controls.csv) give offsets of 1.01–3.73 m including visual picks, likely several pixels. Do not shift the grid. Ground control remains open.
- [Wayback](https://www.arcgis.com/home/item.html?id=562ebfd108aa47c787a795f2948e760f) previous.jpg covers the house at about (193,87) px. Maxar WV02 object 719867, 2021-04-15, 0.5 m native, 5 m stated accuracy. Zoom 18 display approximately 0.316 m/px. Separate sensor and season. The pale compound roof, red west neighbor, east lane and rear covers support the location. Registration may share control. No change of ownership inferred.
- Google satellite sat at zoom 20, acquisition unknown. Map copyright year excluded. Red west roof and stepped plan between two lanes agree. Google G17 and Yandex Mirrors label 17 between 15 and 19. Pixel scale about 0.078 m/px at this latitude. Visual picks tied to the roof center, col 555 row 397, in the 1100 × 760 desktop view. The house image and maps support identity more strongly than wall positions.
- [Yandex Mirrors](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.248940%2C58.052180&mrc%5Bid%5D=3026253372&mrc%5BsegmentIndex%5D=100&z=18) via North, frame 3026253372, segment 100, 2026-07-22. Minimap at Bazhova × Lenina near 20 and 22, looking roughly south toward the corner. Two-storey pale wall, dark base, pedestrian crossing stripes, sign, signal, sidewalk and grass visible. Blurred, unknown camera height, no metric depth. This is a junction observation only. Direct replay later returned no shot. Bazhova south did not yield a usable view. No frontage frame verified for 17.
- Google Street View at headings 342°, 320° and 350° gave no imagery. G17 identified panorama Y0r-naijL9plco64HEO_mQ at 58.0504765, 65.245882, heading 25.55°, FOV 75°. Frame unavailable and thumbnail denied. Yandex satellite limited, 2GIS forbidden, Mapillary blank, Panoramax query empty and KartaView TLS mismatch. Public address and apartment photo searches for Tavda 17 9 Yanvarya and 17 9 January returned no independently matched eye-level view. Missing views cannot establish absence.

## Property 129703800 | A3

[OSM](https://www.openstreetmap.org/way/129703800) has two levels and a residential use. The footprint reaches Q07, tied at zero distance with garage row 154089273. The numbered residence has the stronger distinctive plan and two-date documentation. Its vertex mean is (−1661.241631, −815.813237). The long front runs 22.994 m at about 16.86° south of east. Its return is about 2 m on each side. Mapped area 412.57 m², including 16.46 in Q07 and 51.71 in Q21. Keep the entire building under Q20. See [border properties](border_properties.csv).

**H · House open.** The south wing and narrower rear volume are visible. The projected roof spans roughly 23–24 by 20–21 m. [Perimeter and ridge vertices](roof.csv) are a provisional hip study based on image breaks. Overhangs of about 0.4 m, 5.9 m wall section, plinth burial, pitch and ridge heights are visualization assumptions. Floor Y 23.0144 sits 0.21 m above the highest sampled perimeter. [Nine dark marks](marks.csv) have no confirmed height or type. All eye-level sides, windows, entrance, finish and repairs remain unknown. No fabricated openings or stacks.

**Y · Yard open.** [Plan picks](lot.csv) are roof-relative to (150,158) in roof310.jpg at 104/310 m per pixel. Several metres of absolute uncertainty plus parallax. Y01 and Y02 mark distinct rear covers, Y03 a darker west patch, Y04 the east through passage, Y05 the rear strip and Y06 a merged canopy envelope. These are individually editable projections with 18 mm visual lift, no separate collision. They claim no legal parcel, access rights or actual shed height. West passage and south frontage continue outside Q20. The undated Google image has a front crown near (469,523) and a smaller green mark near (571,609), both near or beyond the seam. No verified stems, species or shrub count. No reliably parked car, motorcycle, stall, gate, fence posts, pole, attachment, utility span or small fixture assigned. A light vehicle-like mark on the road in WV03 provides no parking evidence.

**G · Garden open.** G01 records a rear tonal patch, about 191 m². Boundaries and association are uncertain. No identifiable crop, countable row, greenhouse or confirmed bed. Tree cover and shadow obscure the back. No planting generated. House, yard and garden review stay independent for all [41 source IDs](properties.csv).

## Rights and materials

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), derivative vector database available here under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). [Mapzen and USGS attribution](TERRAIN_ATTRIBUTION.md). Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA, all rights reserved. Local raster checksums in reduce.py. No provider pixels in the deliverables.

Each of the ten material names maps to the original 256 px sRGB PNG of the same name under swatches. Generated in site_mesh.py with multiscale noise and subtle roof lines. Two metre projected UV repeat, no tint. Roughness 0.57 roof and 0.87 elsewhere, nonmetallic, no baked normal or AO maps. The palette is illustrative. Ground uses district flat RGB. Unity color space, URP response and photographic fidelity unverified.
