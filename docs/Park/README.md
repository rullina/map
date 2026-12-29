# ГПКиО со стороны улицы Ленина

[Схема парка и профиль пути](index.html) · [Деревья и улица Ленина](Trees.md) · [Q16](../Q16/park.md) · [Q17](../Q17/park.md) · [Переходы между кварталами](../District20/Walkthrough.html)

В модели уточнены 3 737 м² покрытия. На границе кварталов появилась единая зелёная спортплощадка. Севернее видны две узкие параллельные колеи с полосой травы между ними, короткое ответвление, диагональная полоса и три светлых участка открытого грунта. Оттенок передаёт различия на снимке. Состав грунта на месте не проверен.

| От тротуара улицы Ленина | По восточной ветви | По западной ветви |
| --- | ---: | ---: |
| До места слияния | 56,55 м | 56,65 м |
| До стыка кварталов | 61,72 м | 61,83 м |
| До северного конца аллеи | 151,33 м | 151,43 м |
| Снижение по модели | 3,06 м | 3,00 м |

После слияния обе ветви идут по одной аллее длиной 94,78 м. У северного конца аллеи до оси улицы Максима Горького остаётся около 32 м. На схеме маршрут здесь заканчивается. Положение ворот и возможность пройти через них сегодня требуют проверки на месте. Контуры зелени доступны отдельным слоем. По ним нельзя определить число стволов и породы.

## Какие данные использованы

- © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Выгрузки [Q16](https://api.openstreetmap.org/api/0.6/map?bbox=65.26055,58.04760,65.26700,58.05105) и [Q17](https://api.openstreetmap.org/api/0.6/map.json?bbox=65.26021278,58.05012143,65.26734124,58.05389436) от 26.12.2026. Граница [ГПКиО](https://www.openstreetmap.org/way/129389421) версии 17 охватывает около 3,07 га. [Площадка](https://www.openstreetmap.org/way/932746873) версии 2 имеет теги `leisure=fitness_station` и `sport=fitness`. Входы отмечены узлами 1583891180 и 1585601520. Конец аллеи — 1563699870.
- [Снимок 20.09.2024](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/18/78884/178595) из архива Q17, Esri World Imagery / Vantor WV03, номинально 0,31 м. [Снимок 15.04.2021](https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/41468/18/78884/178595) из Esri Wayback 41468, WV02, 0,50 м. В архиве указана точность 5 м. Снимки в проект не включены.
- Размер площадки по плану составляет 41,16 × 23,12 м. На снимке 2024 года центр зелёного пятна смещён от плана на 3,62 м к западу и 0,28 м к северу. Отрезанный юго-восточный угол восстановлен по продолжению сторон. Независимых опорных точек нет, поэтому сохранён контур из плана. Чёткие линии 2021 года на позднем снимке едва различимы. Разметку, ограждение и оборудование не добавляли.
- [Документы Q16](../District15/Sources/Q16/evidence.md) · [Документы Q17](../District15/Sources/Q17/evidence.md) · Условия использования модели высот для [Q16](../District15/Sources/Q16/TERRAIN_ATTRIBUTION.md) и [Q17](../District15/Sources/Q17/TERRAIN_ATTRIBUTION.md).

## Rebuild and validation

Use the Q01 Python environment and the repository root. The frozen [plan](../../tools/Park/plan.json) stores projected OSM geometry and the original model widths. The [survey](../../tools/Park/survey.json) contains ordered route indices and separate vegetation hypotheses. The [observations](../../tools/Park/observations.json) contain approximate surface polygons and the park boundary. Preserve the different observation dates.

```text
python -B tools/Park/ground.py --write
python -B tools/Park/trees.py --write
python -B tools/District16/verges.py
python -B tools/District20/coverage.py --write
python -B tools/District20/WALKDOC/build_walkthrough.py
python -B tools/Park/review.py
python -B map/build.py
python -B tools/verify.py --final
```

The generator must reconstruct both preceding Q01M buffers byte for byte before partitioning generic grass. Material boundaries follow the original DEM triangles. Only the two pitch endpoints split the Q16/Q17 edge. The shared district collider and the other 23 cells stay fixed. `check_routes.py` intersects the two actual ground buffers and the walk mesh with both route axes. It checks both endpoints of every linear interval, including the shared edge, at a 1 mm tolerance. A model fit does not measure survey accuracy or public access.
