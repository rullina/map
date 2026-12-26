# Q01 photo survey

Open **Progress** in the offline Atlas and choose a sector. Each 300 m cell has nine 100 m sectors. Columns A–C run west to east. Rows 1–3 run north to south. B2 covers the school. The [sector register](sectors.csv) records the available observations. No sector has complete street coverage.

## What counts

Track the 10 project checks, 126 local topic checks and individual objects separately. One verified shrub leaves the rest of its sector open. Each topic covers the entire sector. Mark a topic only after checking all relevant objects, sight lines and gaps. A hidden area stays open. Never infer absence from an obstructed view.

1. Start at B2. Compare the entrance and sports area with the [reviewed school photos](SOURCES.md#second-pass--school-and-city-map). The canopy and door have visual support. Dimensions, placement of lights and camera dates are uncertain. Check from public viewpoints and keep numbers 27 and 29 distinct.
2. Select a topic or marker. Blue squares identify buildings, green dots trees and amber dots shrubs. Click free space to add a purple point for an unlisted object. X increases east, Z south. Positions on the plan describe the model in meters.
3. Save the HTTPS photo link, capture date if known and a note with direction, visible features, source accuracy and any required correction. Use a stable public URL without credentials or private data. Keep faces, plates, private addresses of residents and sensitive interiors out of notes. Follow [source rules](../SOURCES.md).
4. **Photo needed** records missing views. **Photo available** requires a link. **Correction needed** records a discrepancy. **Matched to photo** requires a link and observation. Verify scale and compare a matching Unity camera angle before accepting a model change. A photo alone cannot establish ditch depth or a hidden wall.
5. Save the card, then use **File** to download a JSON backup. Local records stay in this browser. Imports preview changes and can add only missing keys. The AI export includes links and observations. Review exports before sharing. Older Atlas versions ignore survey records, so retain a backup before switching.

## Model data

[Buildings](buildings.csv) use the 40 OSM IDs in the Unity manifest. The two neighboring outlines are excluded. [Plant positions](../../tools/Q01/plants.csv) come from accepted calls to `plant` in [generate.py](../../tools/Q01/generate.py), seed 290924. Coordinates and the generator size parameter are in meters. No species, dimension or position is field verified. Counts exclude small decorative elements in the two optional flower beds.

Survey keys combine cell, sector and topic, OSM ID, modeled plant kind and X/Z, or local point offsets in decimeters. Review old keys before changing the inventory. Rebuild it with `python tools/Q01/generate.py`, then run `python map/build.py` and `python tools/verify.py`. Only reviewed project evidence can change [published checks](../../map/progress.json).
