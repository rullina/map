# Design · Q01.29

2026-12-30 · [Map](../index.html) · [Workflow](WORKFLOW.md) · [Data](../map/atlas.json)

Owner decisions are separate from hypotheses and test results. P0 has the highest priority.

<a id="ограничения"></a>

## Constraints

### D-21 · От школы № 1 до улицы Ленина

P0 · Keep · [Source](../docs/Q01/SCHOOL40.md)

В этом проходе прорабатываем существующие улицы и дворы до улицы Ленина в пределах примерно километра от школы. Для жилых домов разрешены вымышленные комнаты с умеренной детализацией. Приоритет севернее улицы Кирова, грунт Q32 сохраняется.

### C-01 · Consistent terrain

P0 · Keep · Project rule

Preserve grade and a common movement surface. Never infer pothole depth from color.

### C-02 · Imagery age

P1 · Keep · Owner clarification

Prefer recent, informative, located views. Use 30 years as guidance without a strict cutoff.

### C-03 · Build and verification

P0 · Keep · Technical limit

C# compilation leaves import, shaders, performance and PhysX unverified. Require Unity evidence.

### C-04 · Target editor

P0 · Keep · Owner

Open, build and check in Unity 6000.3.30f1 LTS.

### C-05 · Use existing assets

P0 · Keep · Owner

Select suitable material under purchased licenses and the owner’s personal permissions. Retain required attribution.

### C-06 · Desktop only

P0 · Keep · Owner

Develop, build and verify on desktop. Exclude phones, tablets and mobile emulation from requirements and tests.

<a id="идеи"></a>

## Ideas

### D-20 · Перепады под ногами и колёсами

P0 · Keep · [Source](../docs/Q16/park.md)

Бордюры, выбоины и размывы должны влиять на движение там, где подтверждены их расположение и форма. Сверяем высоты, следы грязи, урны, каждое дерево и видимые развилки с местными снимками. Недостающие размеры отмечаем отдельно.

### D-19 · Детали в существующих кварталах

P0 · Keep · [Source](../docs/Q16/park.md)

Сначала доводим до узнаваемости виды с уровня глаз в центре Тавды, на улице Ленина и в парках. Сопоставляем с датированными фотографиями. Границы карты пока сохраняем.

### D-18 · Центр Тавды, улица Ленина и парки

P0 · Keep · [Source](https://github.com/rullina/map/issues/49)

В первую очередь прорабатываем центр и соседние кварталы. Южнее улицы Кирова сохраняем рельеф Q32 и простые контуры. Детализацию этого района откладываем.

### D-17 · Show 59 Kirova after the fire

P0 · Keep · Owner

On 26 December 2026 the owner identified fire damage at 59 Kirova. Use the June 2019 appearance in the historical opening only. Preserve the June 2024 comparison and the separate inspection of 57. The images show the damage. The date of the fire is unknown.

### I-04 · Check seasonal evidence separately

P1 · Consider · Proposal

The sun clock changes lighting only. Autumn foliage, snow and mud remain research topics. Locate dated views before proposing changes to vegetation or ground cover.

### D-16 · Resume individual property work

P0 · Keep · Owner

Coordinate the 24 cells and specialist reviews. Use standard speed for new chats and one Blender process at a time. Verify each exit.

### I-01 · One block at a time

P0 · Keep · Owner

Use only assigned cells in Unity. Keep the rest of Tavda as map background.

### I-02 · Shared Atlas journal

P0 · Keep · Owner

Link site, decision, evidence and code by stable IDs. Update page and data each iteration. “Add missing” imports missing records and keeps current entries and history.

### I-03 · Repeatable comparisons

P1 · Consider · Proposal

Fix viewpoint, azimuth and field of view across versions.

### D-15 · Close the Q01.15 set

P0 · Keep · Owner

Stop new assignments and combine finished work. Keep terrain coverage, individual observations and acceptance distinct.

<a id="хотелки"></a>

## Wishes

### W-05 · Reconstruct public interiors across Tavda

P0 · Keep · Owner

Use building-specific photography and measurements. Track partial evidence separately from verified 1:1 geometry.

### W-01 · Eye-level details

P1 · Keep · Owner

Record signs, steps, yards, damage, flower beds and parked cars. Separate observations from hypotheses.

### W-02 · School interior

P1 · Keep · Owner

Show two floor mock-ups and room views. Replace placeholders with verified details.

### W-04 · Realistic district

P1 · Keep · Owner

Keep the map in Unity. After checking Q01 against real photos, connect several blocks with consistent terrain. Consider licensed landscape assets after verifying the seams.

### W-03 · Select by address

P1 · Keep · Owner

Find a cell in Atlas and give the agent its short ID or a task listing open checks.

<a id="референсы"></a>

## References

### R-01 · Official school material

P0 · Keep · [Source](https://tavda-sosh1.edusite.ru/sveden/objects)

Facilities by address, photos and equipment information.

### R-02 · Plan and elevations

P1 · Keep · [Source](../docs/SOURCES.md)

OSM for geometry, World Imagery for comparison, Copernicus DSM for checks. Yards and roads need more sources.

### R-03 · Working with the offline map

P1 · Keep · [Source](https://github.com/rullina/map/blob/main/docs/WORKFLOW.md#update-atlas)

Separate owner decisions, priorities and work log. Open the interactive map locally.
