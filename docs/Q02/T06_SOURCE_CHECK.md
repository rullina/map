# T‑06 · Пробные профили северной границы Q02

2026‑12‑18 · база `0b488c80` · [порядок приёмки стыка](../Q01/T06_PREFLIGHT.md)

Северная граница Q02 взята из номинальной сетки Атласа. Высоты независимо считаны из двух открытых растров; значения на границе Q01 **не копировались** и не использовались для подгонки. Это диагностические профили поверхностей источников, а не утверждённая модель грунта. Q02 не добавлен в Unity.

| Источник | Нативные столбцы внутри границы | Строки профиля | Узлы обеих сторон | Разность Q02 − Q01 | Макс. модуль |
| --- | ---: | ---: | ---: | ---: | ---: |
| Copernicus GLO‑30 | 12 | 313 | 343 | −1,267…+1,970 м | 1,970 м |
| Mapzen Terrarium z12 | 15 | 316 | 346 | −0,278…+0,008 м | 0,278 м |

У обоих файлов прошли проверки формата, покрытия и направления. Двусторонняя проверка высот вернула `1`: отличие больше технического допуска 1 мм. Допуск проверяет совпадение цифровых поверхностей, а не точность измерения местности. **T‑06 не закрыта.**

Copernicus — модель поверхности (в неё входят кроны и застройка) в EGM2008; вертикальная система исходного PNG Q01 неизвестна. Для сравнения только чисел из каждого источника вычтено 44 м (`Y = H − 44`), преобразование датумов не выполнялось. Разные знаки и размах расхождений Copernicus (3,24 м) не дают основания исправлять модель постоянным сдвигом. Исходная проверка [Q01](../Q01/SOURCES.md) уже указывала на вероятный общий источник PNG и Terrarium; совпадение многих точек Terrarium не является независимым геодезическим контролем.

## Воспроизвести без изменения проекта

1. Скачать исходные файлы отдельно: [Copernicus N58 E065](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N58_00_E065_00_DEM/Copernicus_DSM_COG_10_N58_00_E065_00_DEM.tif) и [Mapzen Terrarium z12](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/2790/1232.png). Скрипт проверяет SHA‑256 обоих входов перед чтением.
2. Из корня репозитория запустить Python 3.11+ с модулями GDAL (`osgeo.gdal`) и NumPy. Скрипт использует центр пикселя, билинейную интерполяцию, целые метры и узлы исходного растра по общей границе. Шаг 1 м не добавляет детализации к исходникам.

```sh
python tools/Q02/diagnostic_sources.py --copernicus cop30.tif --terrarium terrarium-z12.png --output-dir /tmp/q02-diagnostic
python tools/check_border_profile.py --neighbor Q02 --candidate /tmp/q02-diagnostic/Q02-north-copernicus-diagnostic.csv
python tools/check_border_profile.py --neighbor Q02 --candidate /tmp/q02-diagnostic/Q02-north-terrarium-diagnostic.csv
```

Следующий этап: получить высоты грунта в согласованной системе либо явно выбрать общий источник для черновых поверхностей обоих квадратов, затем снять профиль уже с отдельной модели Q02. До этого Q01 не сдвигать, границу не подгонять и результат Unity не заявлять.

Источники и условия использования: [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), [атрибуция Terrain Tiles](../Q01/TERRAIN_ATTRIBUTION.md).

Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA, all rights reserved.
