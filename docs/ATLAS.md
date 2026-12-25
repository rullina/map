# Tavda Atlas · Q01.8

2026-12-19 · [Map](../index.html) · [Workflow](WORKFLOW.md) · [Data](../map/atlas.json)

Unity **6000.3.30f1** · URP 17.3.0

## Active cells

### Q01 · 5 of 10

- [x] **Bounds and scale**. Verified 300 × 300 m. X runs from −1369 to −1069, Z from −506 to −206. North is −Z. Check absolute alignment separately.
- [x] **Building footprints**. Verified 40 footprints. Two adjacent outlines inform seam checks. Their models are unloaded.
- [x] **Roads and paths**. All 12 centerlines are covered. No plan-view gaps found along 1,841.45 m of source lines. Widths are estimates.
- [x] **Terrain and collider**. 16,758 samples on one surface. At 0c8ed0f a Unity capsule traversed the porch, crossing, road edges, field and open slope. Subsidence and ditches need survey data.
- [x] **Rebuild and files**. Regeneration and offline checks passed. At 0c8ed0f in Unity 6000.3.30f1, Pass 1/2 and Pass 2/2 succeeded. The Win64 Player built with zero errors and warnings.
- [ ] **Georeferencing**. At Pushkina and Narodnaya, separate captures gave offsets of 13.1 m in 2024 and 2.1 m in 2021. Both list 5 m accuracy. Obtain independent ground control or orthophoto alignment.
- [ ] **Facades and rooms**. Official facade photos and area figures are available. Verify window axes, finish color, roof and room layout. Distinguish numbers 27 and 29.
- [ ] **Yards and street details**. Use recent images to check passages, sidewalks, parking, lights, signs, plaques, flower beds and potholes. Cars and flower beds can be hidden. Potholes remain unconfirmed.
- [ ] **Neighbor seams**. 16 exits and 1,324 profile values are available. Detailed models of Q02, Q04, Q06 and Q08 are unavailable for traversal tests.
- [ ] **Unity checks**. At 0c8ed0f the initial frames matched byte for byte at 1344 × 814. A/D worked in Game and Player. The Q01.8 sign passed cache validation. Check the lettering in Game and Player and test the right mouse button separately in Player.

## Plan

### T-01 · P0 · Q01 · In progress

**Verify in Unity**. At 0c8ed0f the Win64 Player built with zero errors and warnings. Both passes succeeded. Check the Q01.8 sign, the right mouse button in Player and the remaining views and layers per protocol. [Source](../docs/Q01/REVIEW.md)

### T-08 · P0 · Q01 · In progress

**Compare the build with published views**. At 0c8ed0f Game and Player matched byte for byte at 1344 × 814. Orientation and A/D were confirmed. The corrected Q01.8 sign cache passed the lettering check. Capture Game and Player frames and test the right mouse button in Player. [Source](../docs/Q01/REVIEW.md)

### T-02 · P0 · Q01 · In progress

**Check intersection alignment**. At Pushkina and Narodnaya, WV02 on 2021-04-15 gave 2.1 m and WV03 on 2024-09-20 gave 13.1 m. Obtain ground control or an independently georeferenced orthophoto. [Source](../docs/Q01/visual_check_wayback.csv)

### T-03 · P1 · Q01 · In progress

**Survey all nine sectors**. Capture and verify shoulders, paths, damage, flower beds, house numbers and poles. Locate each observation. [Source](../docs/Q01/sectors.csv)

### T-04 · P1 · Q01 · Needs review

**Check the school mock-up**. Use available areas and photos. Verify floors and finishes. Compare the facade of number 29 with a recent image. [Source](../docs/Q01/INTERIOR.md)

### T-05 · P0 · Q01 · Done

**Поверхности на уклоне**. На 0c8ed0f временная капсула прошла крыльцо, переход, кромки дороги, поле и открытый склон. [Source](../docs/Q01/REVIEW.md)

### T-06 · P1 · Q01 · Later

**Check boundary seams**. Once a neighbor is selected, check all exits, elevations, building ownership and fences. [Source](../docs/Q01/seams.csv)

### T-07 · P1 · Q01 · Done

**Изолировать первый квадрат**. В проекте остался один квадрат. Картографическая подложка вынесена из Unity. [Source](../docs/Q01/validation.txt)

## Journal

### E-21 · Q01 · 2026-12-25 · English task and verification guidance

Translated agent prompts and checklist guidance. Kept checklist indices and reviewed the Q01 evidence against the recorded revision. No new Unity acceptance. [Materials](../docs/WORKFLOW.md)

### E-20 · Q01 · 2026-12-21 · Ответственность за выданные поручения

Выданное поручение можно забрать, выполнить целиком или частично либо дублировать только с прямого разрешения владельца, в том числе до ВЗЯЛ. При блокировке ведущий ждёт решения владельца и продолжает независимую работу. [Materials](../AGENTS.md)

### E-19 · Q01 · 2026-12-21 · Единый запрос имени исполнителя

Владелец задаёт имя прямо в чате получателя. Если имени нет, агент открывает окно ввода K01_CHAT_NAME_REQUIRED_V1. [Materials](../AGENTS.md)

### E-18 · Q01 · 2026-12-20 · Модель и усилие в хендоффах

В заданиях и передачах указываются рекомендуемая модель и уровень усилий по оставшейся работе. [Materials](../AGENTS.md)

### E-17 · Q01 · 2026-12-19 · Проверка атрибуции источников

В main добавлены проверка CSV, инструкция и синтетический пример. Прошли 12 тестов Python. [Materials](https://github.com/rullina/map/pull/16)

### E-16 · Q01 · 2026-12-19 · Защита локальных копий

Git игнорирует датированные резервные копии в подпапках. Проверка индекса выявляет принудительно добавленную копию. [Materials](https://github.com/rullina/map/pull/17)

### E-15 · Q01 · 2026-12-19 · Импорт недостающих записей

В main добавлен выборочный перенос прогресса без замены существующих записей. На пробном объединении прошёл 21 настольный тест Chromium. [Materials](https://github.com/rullina/map/pull/6)

### E-14 · Q01 · 2026-12-19 · Проверки только на ПК

Владелец закрепил компьютер как единственную целевую платформу. Браузерные тесты импорта и восстановления прогресса выполняются в настольном Chromium. [Materials](../docs/WORKFLOW.md)

### E-13 · Q01 · 2026-12-19 · Связи с Атласом игры и ассетами

Из меню «Источники» доступны Атлас и Замысел игры, подбор ассетов и стенды. [Materials](../README.md)

### E-12 · Q01 · 2026-12-19 · Готовые ассеты для «Квартала 01»

В правилах закрепили работу с приобретёнными пакетами Unity и готовыми материалами по персональным разрешениям владельца. [Materials](../AGENTS.md)

### E-11 · Q01 · 2026-12-18 · Читаемость входной таблички

Исправлены обе строки в генераторе и пересобран кэш. Старый кэш провалил проверку порядка букв, новый её прошёл. Подтверждение в Game и Player открыто. [Materials](../docs/Q01/REVIEW.md)

### E-10 · Q01 · 2026-12-18 · Проверка Game и Win64 Player

На 0c8ed0f проверены сборка, обе пересборки, ориентация кадра и маршруты PhysX. Выявлено отражение входной таблички. ПКМ в Player остаётся проверить. [Materials](../docs/Q01/REVIEW.md)

### E-09 · Q01 · 2026-12-18 · Второй датированный снимок перекрёстков

На WV02 измерены четыре перекрёстка. На Пушкина × Народная оценка отличается от WV03, геометрия открыта для дальнейшей сверки. Источники и отсчёты сохранены. [Materials](../docs/Q01/visual_check_wayback.csv)

### E-08 · Q01 · 2026-12-18 · Начальный обзор Unity

По девяти точкам разметки подогнано поле зрения начального обзора к опубликованному кадру. Окончательная сверка Game и Player открыта. [Materials](../docs/Q01/REVIEW.md)

### E-07 · Q01 · 2026-12-18 · Ориентация игрового кадра

Проверка проекции выявила отражение игрового кадра. Добавлен проход URP и согласовано управление камерой. Кэш воспроизводится без расхождений. Сверка кадра в Unity остаётся открытой. [Materials](../docs/Q01/REVIEW.md)

### E-06 · Q01 · 2026-12-18 · Целевая версия Unity

По требованию владельца закреплены Unity 6000.3.30f1 LTS и URP 17.3.0. Сверены ревизия и GUID URP. Компиляция и запуск в новом редакторе открыты. [Materials](../docs/Q01/SOURCES.md)

### E-05 · Q01 · 2026-12-18 · Атлас и Замысел

Карта, рельеф, чек-листы, журнал, очередь, реестр страниц, экспорт, задания для агентов. Готовность по фактам отделена от решений. [Materials](../map/progress.json)

### E-04 · Q01 · 2026-12-18 · Фасад и два этажа

По фото школы исправлены козырёк и дверь. Добавлены кнопка вызова, защитные экраны и свет у поля. Планировка гипотетическая. [Materials](../docs/Q01/INTERIOR.md)

### E-03 · Q01 · 2026-12-18 · Съёмный декор

Убраны 33 неподтверждённые постройки. У ворот шесть машин и две условные клумбы, зелень вынесена в отдельный слой. [Materials](../tools/Q01/streetscape.py)

### E-02 · Q01 · 2026-12-18 · Убран фон и перепад на краях дорог

71 городской чанк исключён из Unity. Теперь у дорог и грунта один коллайдер. Прежняя ступенька 6,5 см убрана. [Materials](../docs/Q01/terrain_check.txt)

### E-01 · Q01 · 2026-12-18 · Независимое ревью

Исправлены ошибки C#, ориентация севера, 382,90 м осей без покрытия и вход школы. Отклонение от узла OSM сократилось с 17,66 до 0,09 м. [Materials](../docs/Q01/roads.csv)

