# Q23 · 17 Bazhova · Tree review

26 December 2026 · 274254811 · QC3. Only T01 and T02 in q23_trees are in scope. The owner's rejection of angular canopies behind 57–59 Kirova applies across the project. The local defect at 17 Bazhova is the near-solid occlusion in D:/Unity/Projects/Tavda-District-Checks/District15/Q23.png. The camera almost lines up with the large tree and the house. The old seven opaque crown lobes obscure practically the entire building. A realistic tree here should still obscure part of it.

**Decision.** Submit two individually fitted, leaf-on exterior studies to Astra High for a paired review. The trees have separate guides, silhouettes and textures. No other specimen, hedge or neighbor was substituted. Do not close the house, yard, vegetable garden, vegetation or subjective review.

## Source ledger

|Key|Evidence and limitation|
|---|---|
|[B0 · turn](https://yandex.com/maps/20685/tavda/?l=mrc&ll=65.245723%2C58.045800&mrc%5Bid%5D=3039141179&mrc%5BsegmentIndex%5D=100&z=19)|Yandex Mirrors, 2026-07-27, 1280 × 720, turning southeast into Bazhova. Primary pose. The two west windows, lower bay, lattice turning at the corner and sheet fence before the blue-roofed neighbor identify the frontage. T01 stands at the fence change. Pale trunk forks low to the right. Drooping sprays border a sky gap above the shed. T02 has dark wood with an open top against the northwest hip. Fence hides both bases.|
|[B1 · south](https://yandex.com/maps/20685/tavda/?l=mrc&ll=65.245723%2C58.045800&mrc%5Bid%5D=3039141182&mrc%5BsegmentIndex%5D=101&z=19)|Same day. The pale fork, long hanging tips and sheet fence recede behind the camera as the two wood stacks and blue roof come into view. The crown top and far side remain hidden.|
|[K1 · east](https://yandex.com/maps/20685/tavda/?l=mrc&ll=65.245723%2C58.045800&mrc%5Bid%5D=3039141067&mrc%5BsegmentIndex%5D=101&z=19)|Same day. Confirms T02 against the window return, smaller than T01. Other green groups between the house and the road are separate unresolved observations.|
|[ES · Vantor WV03](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/18/78892/178582)|Reopened. [Identify](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/identify?geometry=65.2457232,58.0456825&geometryType=esriGeometryPoint&sr=4326&layers=all&tolerance=1&mapExtent=65.2451,58.0453,65.2463,58.0461&imageDisplay=900,900,96&returnGeometry=false&f=pjson) in the frozen survey gives 2024-09-20, 3892354, 0.31 m, stated accuracy 5 m. About 0.316 m/px. Green mass on the path side and dark band above the roof blend with shade and nearby foliage.|
|[WB · Maxar WV02](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/18/78892/178582)|Reopened. [Metadata](https://metadata.maptiles.arcgis.com/arcgis/rest/services/World_Imagery_Metadata_2024_r00/MapServer/5/query?geometry=65.2457232,58.0456825&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=false&f=json) in frozen survey gives 2021-04-15, 719867, 0.5 m, stated accuracy 5 m. Same tile coordinates. Leaf-off view separates the roof and shed. Do not use dark shadows as a leaf outline.|
|[G · overhead](https://www.google.com/maps/@58.0456825,65.2457232,114m/data=!3m1!1e3)|Reopened. Undated. North up, ~56 pixels per 10 m. 17 near (637,398). Large branching shadow projects across the west walk. Roof, near shed and open plot agree. No exact heights or species inferred.|

B0, B1 and K1 were visually inspected during the original survey and re-examined in the retained conversation views. New browser attempts on 26 December returned HTTP 429 for B0, no photo for [B1 on the regional map](https://yandex.ru/maps/20685/tavda/?l=mrc&ll=65.245723%2C58.045800&mrc%5Bid%5D=3039141182&mrc%5BsegmentIndex%5D=101&z=19) and no frame when selecting the nearby route. [Google west](https://www.google.com/maps/@?api=1&map_action=pano&pano=uZV_Wn_Qojel8kCm1oJEgg&heading=63&pitch=8&fov=85), [nearby position](https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=58.045626,65.24548&heading=65&pitch=10&fov=96&hl=en) and [north](https://www.google.com/maps/@58.0457974,65.2457925,3a,85y,187h,94t/data=!3m3!1e1!3m1!1szX_jtTzU7KCSfJLM1ov7KA?hl=en) showed blank frames. No fresh dated street capture is claimed.

## Registration

The 7.175 × 9.325 m mapped wall plate of [OSM 274254811](https://www.openstreetmap.org/way/274254811) sets local scale. Center (−1682.708690, −251.854782) in XZ. Local u runs 18.17146° south of east, v runs toward the neighboring blue roof. Height above pivot is positive. The original survey found 3.04–7.07 m image residuals including 5.80 m for the obscured roof. Relative alignment to this house is more informative than an absolute pixel shift. No new district translation.

[Camera fit](camera.json) uses ten manually read fence, roof and window controls from B0. Pinhole least squares on approximate house geometry gives focal length 808.7 px, roughly 48° vertical field, ~2.10 m above local pivot and RMS **18.17 px per axis**. This is a comparison pose, without distortion calibration. Control points include estimates. The seven [wood landmarks](landmarks.csv) were excluded from the camera fit and used to shape the specimens. They are fitting checks, not independent accuracy validation. Residuals range 4.8–21.4 px. Fence-hidden root picks are extrapolated. Do not transfer this camera to other frames.

|Specimen|Evidence and fit|Remaining uncertainty|
|---|---|---|
|Q23-T01|Large tree at the southern end of the white lattice. Approximate stem center at the fence line, low fork near 2.2 m, lower arm rises toward the shed. Shifted the frozen root 0.19 m to clear the thin sheet model while retaining its photographic position. B0 projected base (699,464) versus picked (711,464). About 35 px/m locally. Tall sprays descend unevenly toward the right. The visible silhouette runs outside the upper image.|Model card height 13.10 m. Actual top cropped, no verified total height. Right fringe still shorter than the broadest photo trace. Rear reach, bark and branch thickness provisional.|
|Q23-T02|Small open corner tree, stem in front of the return. Shifted 0.76 m from its old location toward the B0 pick. Model base (251,449) versus (246,449), approximately 54 px/m. Dark fork with long south-reaching low limb, visibly thin upper shoots.|Card height 5.66 m. Top near row 151 versus roughly 160–180. Horizontal reach and density on the roof side remain provisional.|

The two overhead dates cannot isolate the complete crowns. [Plan traces](trace.json) report the projected model outlines in world XZ and half-resolution street scanlines. Each scanline records left and right extents and filled fraction of a five-pixel band. The projected areas with holes are 38.47 m² and 2.47 m². These are model measurements. [Guide data](measurements.json) includes each authored woody path as local offsets u, v, height, radius, and attachment rows as axis, point, u, v, height, drape, spread, tip budget. Outer mesh hulls include transparent margins. Forks and lower outline follow the images. Small twig paths, leaf arrangement and upper closure are illustrative within the fitted outline. No species, surveyed boundary, exact pruning or newly inferred individual is claimed.

## Comparison

District15 checkBase.cs selects Survey · Bazhova 17. Tavda-Stitch/Assets/Scripts/Tavda/TavdaWorldBootstrap.cs gives eye (−1702,52,−241), target (−1681,38,−251), vertical FOV 50°. Blender replays this camera at 1344 × 814 with the frozen Q23 context. Other cells, Unity shaders and Unity lighting are absent. Sky beyond the cell edge is expected. The comparison includes the original tree cache in the baseline only.

[Visibility](occlusion.json) uses per-pixel depth and perspective-correct alpha clipping at 45% resolution. The denominator is the house mesh alone at each pose. A pixel counts as visible if neither tree is closer. Fences, other buildings, light and shadows are excluded from this diagnostic. Uniform orange is visible house and green is foreground foliage or wood. This measures the effect of changing the two trees, not the share visible in the finished street.

|Camera|Frozen|Full detail|Distance mesh|
|---|---:|---:|---:|
|District15|0.17%|31.08%|34.69%|
|B0 turn|83.35%|91.58%|92.34%|
|Bazhova at 1.72 m|83.40%|91.70%|92.43%|
|Plan|90.79%|94.75%|94.85%|
|Kirova at 1.72 m|97.63%|99.42%|99.47%|

The first leaf study left just 0.15% visible at District15. Layered sprays overlapped almost continuously. Smaller sprays, fewer interior layers and separate outer curtains restored gaps. The tree still obscures much of the house at this deliberately aligned camera. No arbitrary visibility target overrides the street views. The owner retains visual acceptance.
