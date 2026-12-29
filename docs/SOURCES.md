# Sources for Tavda

[Reviewed for Q01](Q01/SOURCES.md) · [Unverified pages](WEB_BACKLOG.md) · [Local browser](LOCAL_AGENT.md) · [Workflow](WORKFLOW.md)

This catalog includes potential sources. Use only reviewed material with a specific finding as evidence. Check Tavda coverage for each service.

## Choose dates

Reconstruct Q01 in dry early autumn using the 2024-09-20 reference view. Supplement it with newer evidence when date and location are clear. Choose the latest consistent date for each new cell. Record significant differences in roads, buildings, repairs and foliage. Keep phone numbers, contact details and faces out of the shared database.

The owner suggests roughly 30 years as a guide. Prefer recent dated panoramas for potholes, paint and ads. Use informative older images for surviving structures, extensions and change history. Give the year and specific reason. Never infer current colors from black-and-white images. Store publication, object edit and camera capture dates separately.

## Research methods

| Task | Sources | Method and limitations |
|---|---|---|
| Outlines, lines and addresses | [OSM](https://www.openstreetmap.org/#map=18/58.04662/65.25360), [object history](https://www.openstreetmap.org/way/291268462/history), [Overpass Turbo](https://overpass-turbo.eu/), [Geofabrik](https://download.geofabrik.de/russia.html) | Collect geometry through neighboring intersections. Check building:part, relations, yards, steps, fences, surface, lit, lanes, sidewalk, entrance and barrier. Verify version dates. Account for holes in polygons and points without outlines. |
| Address and use | [FIAS](https://fias.nalog.ru/), [NSPD](https://nspd.gov.ru/), [FGIS TP](https://fgistp.economy.gov.ru/), official district records | Verify number, building and renaming history. Distinguish lot boundaries, planning lines and walls. Master plans may show future development. |
| Dated overhead views | [World Imagery](https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9), [Wayback](https://livingatlas.arcgis.com/wayback/), [Yandex](https://yandex.ru/maps/20685/tavda/), [Google Earth](https://earth.google.com/web/) | Check date, provider and accuracy for the specific pixel first. Tiles can update in strips. Compare shadows, parked cars and seams. Count duplicate images once. Use wall bases and ground points because perspective shifts roofs. |
| Repairs, season, vegetation and water | [Copernicus Browser](https://browser.dataspace.copernicus.eu/), [USGS EarthExplorer](https://earthexplorer.usgs.gov/) | Sentinel-2 and Landsat time series show block-scale changes, floods and clearing. Never infer centimeter-scale details from 10–30 m pixels. |
| Roads at eye level | [Yandex Panoramas](https://yandex.ru/maps/20685/tavda/?ll=65.2536%2C58.04662&z=18&l=map%2Cstv%2Csta), [2GIS](https://2gis.ru/tavda), [Street View](https://www.google.com/maps/@58.04662,65.25360,18z), [Mapillary](https://www.mapillary.com/app/?lat=58.04662&lng=65.25360&z=17), [Panoramax](https://panoramax.xyz/), [KartaView](https://kartaview.org/) | Follow both sides in both directions. Check adjacent frames and years. Record URL, ID, azimuth, estimated camera height, season and shoulder visibility. Stitching distorts lines near the vehicle and at seams. |
| Facades and yards | [School](https://tavda-sosh1.edusite.ru/), [Tavda.info](https://tavda.info/), official institution groups, [VK](https://vk.com/), [OK](https://ok.ru/), [Wikimedia Commons](https://commons.wikimedia.org/), [PastVu](https://pastvu.com/) | Search by exact address, former name, repairs, landscaping and stadium. A group may cover several buildings. Require two or more stable clues such as a corner shape and adjacent house. |
| Changes and interiors | [Public procurement](https://zakupki.gov.ru/), organization and facilities pages, repair reports | Compare address, scope, deadline, completion notice and photo. Bills of quantities show intent. Desk counts cannot establish classroom size. Use public, nonsensitive material without personal data. |
| Drives and walks | [Local portal videos](https://tavda.info/youtube), [VK Video](https://vkvideo.ru/), [RUTUBE](https://rutube.ru/), [YouTube](https://www.youtube.com/) | Search examples include a drive along Pushkina Street in Tavda (“Тавда улица Пушкина проезд”), a walk along Rabochaya Street in Tavda (“Рабочая Тавда прогулка”), stadium repairs at Tavda School No. 1 (“Тавда ремонт стадиона школа 1”). Record URL, timecode, direction, recording date and nearby intersection. Never measure from an uncalibrated wide-angle frame. |
| Elevation | [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/), [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), [ALOS AW3D30](https://www.eorc.jaxa.jp/ALOS/en/aw3d30/), [OpenTopography](https://opentopography.org/), independent leveling | Seek local DTM or road elevation surveys. Check latitude coverage, horizontal and vertical datums, survey period, NoData, cell size and corner or center registration. DSM includes trees and roofs. Two SRTM derivatives are not independent. |
| Firsthand materials | Owner photos, GPS track, control lengths, authorized measurements | Record from public places. Report phone location uncertainty. Check wall length with several measures. Prefer a level for elevation differences. Never disclose private photo EXIF, children’s data or vehicle plates. |

## From observation to correction

1. Open a record in the cell register. Save the original URL without access parameters, object and sector IDs, check time, capture date or unknown, author, position, azimuth, scale or timecode. For video, identify the first and last frames showing the feature.
2. Record visible and hidden details, calculations and hypotheses separately. Include accuracy in meters or confidence, rights, conflicting accounts, chosen interpretation and test. A light patch near an entrance alone establishes neither a pothole nor sand.
3. Double-check address and original provider. Compare fence corners, roof geometry, junctions and neighboring walls. Keep both links when sources disagree. Mark unseen facades approximate.
4. Create a WEB entry for each inaccessible page during the same pass, within your [write scope](AGENT_TASKS.md#write-scope). Log search parameters for a confirmed empty result. Queue an unloaded shell for another check.
5. Link the ID to generator code, before and after measurements and a reference frame. Lack of observation cannot establish absence.

## Rights

Provide OSM [attribution](https://www.openstreetmap.org/copyright) and make the derivative database available under [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). API terms differ from data terms. Use authorized regional extracts for bulk work. Never bulk download public map tiles. Check each elevation dataset’s license and retain [attribution](Q01/TERRAIN_ATTRIBUTION.md).

Use public pages, panoramas and institutional photos for visual comparison within service terms. Verify rights before adding pixels, textures or extracted databases to the repository. For Commons verify the file page, creator, license version and modification requirements. Default to links and original observations. Third-party listing photos and school documents remain outside the project. Archive materials retain their original rights. OSM licensing does not automatically cover code, original textures or photos.
