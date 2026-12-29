# Парк и улица Ленина · опора, стволы и выемки

[Ракурсы и источники](Field.md) · [Профили аллеи](index.html) · [Посадки у входа](Trees.md)

## Что попало в игру

У 18 деревьев сохранили основания и размеры. На стволах западного и восточного рядов выровняли растяжение коры у земли. Укоротили резкий изгиб на концах 70 корневых наплывов. Пучки листвы на 177 крупных ветвях поворачиваются относительно просвета каждой кроны. Ещё различимы плоские грани у корней и повторения текстуры коры.

У E2, B2 и B3 четыре ветви пересекали соседние стволы того же дерева. Внутренние части ветвей теперь огибают их. Концы крупных ветвей остались на прежних местах. Шесть побегов каждого ответвления растут из скорректированной ветви. Перестроены примыкающие листья. Два контакта внутри развилки E2 скрыты под древесиной.

Это правка формы по доступным силуэтам. Точные направления отдельных веток неизвестны. Деревья пока декоративные. Место скамьи и урны по-прежнему требует подтверждения. В [карточке учреждения](https://xn--80aaagk1bh4blgjc9i.xn--p1ai/item/2341136) парк указан по адресу «г. Тавда, ул. Ленина, д. 69». [Архив мероприятий](https://xn--80aaagk1bh4blgjc9i.xn--p1ai/item/2587876) повторяет этот адрес. Оба материала принадлежат одному источнику. Положение аллеи со стойками из них не следует.

## Где искать недостающий рельеф

Повторная проверка участка Q16 охватывает 313,53 м оси улицы Ленина с запада на восток. Из 735 точек на 105 сечениях шесть краевых точек попали в соседние кварталы. Перепад между концами оси составляет 1,94 м. В модели 38,18 % площади полотна горизонтальны. Имеет смысл проверить два отрезка оси от 172,63 до 236,18 м и от 257,37 до 313,53 м. На перегибах у 22,18 и 168,40 м нужны дополнительные поперечники. Шаг исходной сетки высот около 20 м.

На переходе перед ГПКиО расстояние между точками на асфальте 7,40 м, превышение южной точки над северной примерно 349 мм. Борт у ограды выступает над основанием максимум на 146,91 мм. Все эти числа описывают геометрию игры. Для ям, кюветов и размывов нужны современные виды и измерения на месте. Изломы игровой сетки сами по себе не подтверждают дефект дороги.

## Что проверено отдельно

- У двух грунтовых полос в Q17 проверили опору в сечении на 60 м. При условной выемке 40 мм ось жёсткого цилиндра радиусом 300 мм и шириной 200 мм опускается на 38,77 и 37,93 мм. На полосе травы положение оси сохраняется. Значения немного отличаются от оценки по гладкому поперечнику, поскольку учитывают уклон каждой грани и весь след колеса.
- При свободном оттоке по всему краю расчётной полосы на исходной сетке замкнутых впадин нет. При той же пробной глубине возле отметки 47 м появляются два углубления. От низшей точки до уровня перелива около 5,8 и 6,6 мм. Результат зависит от условий на границах. По нему нельзя судить о наличии луж в парке.
- Выбоину 1,20 × 0,80 м глубиной 50 мм и канаву шириной 2 м глубиной 250 мм собрали как два отдельных примера. У поверхности и опоры совпадают вершины и треугольники. В интерактивном разрезе можно перемещать тонкий диск, менять радиус и смотреть на опору и зазор. У примеров нет координат в Тавде. В основной игре рельеф сохранён.

## Reproduction

Use the map Python environment in the repository root. Use fresh output paths outside the checkout. The examples are offline, without engine input or edits to shared terrain. The wheel in the cross-section viewer is a static disk. The Q17 finite-width check uses the original trial triangles. Neither calculation includes suspension, tire deformation, grip or momentum.

```powershell
python -B tools/Park/trees.py
python -B tools/Park/test_growth.py
python -B tools/Park/test_root_uv.py
python -B tools/Park/test_pollards.py
python -B tools/Park/test_clearance.py
python -B tools/Park/fringe.py
python -B tools/Park/Tracks/test_trial.py
python -B tools/Park/Tracks/test_trial_validation.py
python -B tools/Park/Tracks/test_finite_wheel.py
python -B tools/Park/Tracks/test_drainage.py
python -B tools/Park/Tracks/finite_wheel.py ../support.csv
python -B tools/Park/Tracks/drainage.py ../drainage.csv
python -B tools/Park/Profiles/test_pothole.py
python -B tools/Park/Profiles/test_swale.py
python -B tools/Park/Profiles/pothole.py tools/Park/Profiles/example.json --depth-m 0.05 --out ../pit.json
python -B tools/Park/Profiles/swale.py --channel-width-m 2 --floor-width-m 0.5 --depth-m 0.25 --length-m 12 --runout-m 3 --station-m 6 --out ../swale
python -B tools/Park/Profiles/viewer.py ../profiles.html
```

Geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Keep the [park observations](README.md), [Q16 terrain notices](../District15/Sources/Q16/TERRAIN_ATTRIBUTION.md) and [Q17 terrain notices](../District15/Sources/Q17/TERRAIN_ATTRIBUTION.md) with derivative data.
