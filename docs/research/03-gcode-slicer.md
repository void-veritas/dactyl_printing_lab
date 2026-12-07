# 03 — G-code и слайсер: «кольца» на пологих склонах dactyl-корпуса (Bambu Lab X2D, Bambu ABS-GF)

Роль: оператор ЧПУ / аналитик G-code. Дата исследования: 2026-12-07.
Названия настроек даны на английском, как в интерфейсе (UI) и в ключах конфигурации (`key`).
Ключи, значения по умолчанию и CLI-флаги проверены по исходникам `PrintConfig.cpp`, `BambuStudio.cpp` и `bbs_3mf.cpp`
(ветки `master`/`main` от 2026-12-07; у OrcaSlicer дополнительно тег `v2.4.2`), а также по системным профилям X2D из
`resources/profiles/BBL/`. Что взято с форумов и из обзоров, а не из кода, отмечено отдельно.

---

## 1. Резюме

1. **Что на фото.** Вокруг thumb cluster на пологих поверхностях видны концентрические «горизонтали» — это
   ступеньки слоёв (stair-stepping). На каждой ступеньке открыта полоска верхней обшивки (top surface), и эти полоски
   залиты диагональной штриховкой (`monotonic`/`monotonicline` под 45°). Ширина полоски равна `w = h / tan(θ)`,
   где `h` — высота слоя, `θ` — наклон поверхности к горизонтали. При `h = 0.2 мм` и `θ = 10°` получается
   `w ≈ 1.1 мм`, то есть 2–3 линии top-skin на каждую ступеньку. Отсюда одновременно и кольца, и диагонали.
2. **Только настройками планарной печати проблема не убирается.** Variable layer height уменьшает высоту ступеньки
   (у сопла 0.4 нижняя граница на Bambu — 0.08 мм), но на углах ниже ~10° кольца остаются: при 0.08 мм они идут
   через ~0.45 мм. Остальные настройки меняют только то, как выглядит каждая полоска: глянец, направление линий,
   швы.
3. **Самые сильные рычаги по убыванию:** (а) ориентация детали или дизайн (в лицевой зоне поверхности должны быть либо
   горизонтальными, либо круче ~25–30°, без промежуточных пологих склонов); (б) **Z contouring / ZAA** — он уже в основной ветке OrcaSlicer (≥ 2.4.0, Expert mode)
   и в Bambu Studio отсутствует; (в) variable layer height 0.08–0.12 мм только в высотном диапазоне thumb cluster;
   (г) единообразная обшивка на склонах: паттерн, скорость, ускорение, поток.
4. **ZAA на X2D пока экспериментален.** Фича молодая. У X2D ограничения по оси Z (`machine_max_speed_z = 20 мм/с`,
   `machine_max_acceleration_z = 500 мм/с²`, `machine_max_jerk_z = 3 мм/с`). Печатать из Orca можно только через
   LAN-only + Developer Mode, Bambu Connect или USB. Сначала нужны купоны, потом корпус.
5. **Сопло 0.2 с ABS-GF не годится.** У X2D нет системного профиля ABS-GF для 0.2: `compatible_printers` включает
   только 0.4, 0.6 и 0.8. TDS Bambu рекомендует 0.4/0.6/0.8. Рабочий вариант — 0.4 с переменной высотой слоя.
   Сопло 0.6 даёт более гладкие стенки, но на пологих склонах хуже.
6. **Ironing на склонах не помогает.** Об этом прямо пишет Bambu wiki. Ironing имеет смысл только вместе с ZAA (в Orca
   `ironing_expansion` становится доступным лишь при включённом ZAA), и пока это сырое сочетание.
7. **Параметрический перебор в Linux-контейнере возможен.** Оба слайсера умеют `--slice`, `--export-3mf`,
   `--load-settings`, `--load-filaments` и переопределение `--key=value`. Для рендера миниатюр нужен дисплей:
   `xvfb-run` (Xvfb в контейнере уже есть) или `--sw_renderer`. G-code лежит в `Metadata/plate_N.gcode` внутри
   `.gcode.3mf`, роли экструзий размечены комментариями `; FEATURE: Top surface`, `; LINE_WIDTH:`,
   `; LAYER_HEIGHT:`, поэтому анализировать G-code скриптом на Python несложно.

---

## 2. Диагноз по фото (assets/problem-thumb-cluster.png)

На фото видно:
- на левой половине, на пологой «седловине» между основным полем и thumb cluster, тонкая диагональная штриховка
  (линии top-skin) и плавные дуги-горизонтали (границы слоёв);
- на правой половине тот же эффект на скате к thumb-клавишам, плюс полосы на вертикальных стенках
  (это z-banding/текстура стенок, отдельная тема);
- материал матовый чёрный: стекловолокно частично «размывает» линии, но на склонах контраст глянца между полосками
  остаётся.

### 2.1 Геометрия ступеньки

Ширина открытой полоски на ступеньку `w = h / tan θ` (мм):

| h \ θ | 5° | 10° | 15° | 20° | 30° | 45° |
|---|---|---|---|---|---|---|
| 0.28 | 3.20 | 1.59 | 1.04 | 0.77 | 0.48 | 0.28 |
| 0.20 | 2.29 | 1.13 | 0.75 | 0.55 | 0.35 | 0.20 |
| 0.16 | 1.83 | 0.91 | 0.60 | 0.44 | 0.28 | 0.16 |
| 0.12 | 1.37 | 0.68 | 0.45 | 0.33 | 0.21 | 0.12 |
| 0.08 | 0.91 | 0.45 | 0.30 | 0.22 | 0.14 | 0.08 |
| 0.04 (только сопло 0.2) | 0.46 | 0.23 | 0.15 | 0.11 | 0.07 | 0.04 |

Практические выводы:
- Если `w` меньше примерно 2× ширины линии стенки (≈ 0.85 мм у сопла 0.4), ступенька фактически заполняется только
  внешней стенкой и, может быть, одной линией обшивки. Диагональной штриховки там нет, остаются ровные
  «горизонтали». Если `w` больше ~1 мм, на ступеньке появляется полоска top-skin со своим направлением линий,
  своим швом и своим глянцем. **Это и есть «диагональный узор» на фото.**
- Пиковая высота ступеньки (cusp) примерно равна `h` для любых пологих углов. Чтобы её реально уменьшить, нужно либо
  уменьшать `h`, либо выйти из плоскости (ZAA).
- Самая проблемная зона — `θ ≈ 3–20°`. Ниже ~2–3° поверхность почти плоская и печатается как обычный top. Выше ~30°
  ступенька уже уже линии, и поверхность выглядит как стенка.

---

## 3. Bambu Lab X2D: характеристики, важные для слайсинга

| Параметр | Значение | Источник |
|---|---|---|
| Анонс | 14.04.2026, $649 (Combo $899) | [Bambu blog](https://blog.bambulab.com/xcellence-made-simple-bambu-lab-presents-the-x2d/), [bambureviews](https://bambureviews.com/posts/bambu-lab-x2d-specs/) |
| Кинематика | CoreXY (в спецификации прямо не указано; так пишут обзоры) | [fauxhammer](https://www.fauxhammer.com/reviews/bambu-x2d-review-great-value-smart-features-and-one-big-problem/), [sfmth guide](https://sfmth.github.io/3d_printing_info/printers/bambu-x2d.html) |
| Макс. скорость / ускорение головы | 1000 мм/с / 20 000 мм/с² | [X2D spec PDF](https://store.bblcdn.com/s7/default/9e5a2e55561347cba2838a0c98c15ace/X2D_spec.pdf) |
| Вспомогательная (правая) голова | Bowden, ≤ 200 мм/с, ≤ 1000 мм/с² | [bambureviews](https://bambureviews.com/posts/bambu-lab-x2d-specs/), [TechRadar](https://www.techradar.com/pro/bambu-lab-x2d-3d-printer-review) |
| Лимиты оси Z в профиле слайсера | `machine_max_speed_z = 20`, `machine_max_acceleration_z = 500`, `machine_max_jerk_z = 3`; XY jerk 9 | профиль `machine/Bambu Lab X2D 0.4 nozzle.json` (BambuStudio master) |
| Два сопла | Механическое переключение (шестерни и триггер, без мотора на голове). Левое — direct drive с PMSM-сервоэкструдером (20 кГц), правое — Bowden | [Bambu blog](https://blog.bambulab.com/xcellence-made-simple-bambu-lab-presents-the-x2d/) |
| Сопла | Закалённая сталь, 300 °C; в комплекте 0.4; поддерживаются 0.2/0.4/0.6/0.8. С 2.8.1 в Bambu Studio есть пресет E3D High Flow | [spec PDF](https://store.bblcdn.com/s7/default/9e5a2e55561347cba2838a0c98c15ace/X2D_spec.pdf), [BambuStudio releases](https://github.com/bambulab/BambuStudio/releases) |
| Поток hotend | до 40 мм³/с (тест: ABS, 280 °C) | spec PDF |
| Камера | Активный нагрев до 65 °C; фильтры G3 + H12 HEPA + уголь | spec PDF |
| Стол | до 120 °C; Textured PEI в комплекте | spec PDF |
| Область печати | 256×256×260 (левое сопло); 235.5×256×256 (правое и оба) | spec PDF |
| Зрение / датчики | Live-камера 1920×1080, камера на голове 1600×1200, NPU, AI-детекция мусора и спагетти. **Лидара в материалах нет.** Опционально Vision Encoder (точность «класса 50 мкм») | spec PDF, [TechRadar](https://www.techradar.com/pro/bambu-lab-x2d-3d-printer-review) |
| Калибровка | Dynamic Flow Calibration перед каждой печатью (только direct-drive голова); полный цикл 30–40 мин | [Bambu blog](https://blog.bambulab.com/xcellence-made-simple-bambu-lab-presents-the-x2d/), TechRadar |
| Прошивка | Закрытая, OTA. Сторонние слайсеры поддерживаются через «стандартный G-code» с оговоркой «часть функций может быть недоступна» | spec PDF, [Bambu wiki: third-party integration](https://wiki.bambulab.com/en/software/third-party-integration) |
| Поддержка в Orca | Профили X2D есть в OrcaSlicer 2.4.2 и main. Печать из Orca — через LAN-only + Developer Mode, USB или Bambu Connect. Сообщают о падениях 2.5.0-alpha при подключении | [forum: X2D with Orca](https://forum.bambulab.com/t/x2d-with-orca/257722), `resources/profiles/BBL.json` в Orca |

Системные профили X2D в Bambu Studio (master, BBL.json `02.08.x`), которые относятся к задаче:
- `Bambu ABS-GF @BBL X2D 0.4 nozzle`: `nozzle_temperature 270`, `filament_flow_ratio 0.95`,
  `filament_max_volumetric_speed 12`, `chamber_temperatures 60`; из `@base` — `fan_max_speed 30`,
  `slow_down_layer_time 4`, `overhang_fan_speed 30`. Второй профиль ABS-GF совместим только с **0.6 и 0.8**.
  **Профиля для 0.2 нет.**
- `machine … 0.4 nozzle`: `min_layer_height 0.08`, `max_layer_height 0.28`. Для 0.2: 0.04–0.14. Для 0.6: 0.12–0.42.
- `0.20mm Standard @BBL X2D`: outer wall 200 мм/с при 5000 мм/с², top surface 200 мм/с при 2000 мм/с²,
  `top_shell_layers 5`, `top_shell_thickness 1.0`, `wall_generator classic`, `top_surface_pattern monotonicline`,
  `seam_position aligned`, `enable_arc_fitting 0`, `z_direction_outwall_speed_continuous 1`, `smooth_coefficient 4`.
- `0.08mm High Quality @BBL X2D`: outer wall 60 мм/с при 2000 мм/с², top 120 мм/с, `top_shell_layers 9`,
  `ironing_flow 8%`.
- Для ABS-GF скорость top-обшивки фактически ограничивает объёмный поток 12 мм³/с: при 0.2×0.42 это ≈ 140 мм/с.

---

## 4. Ранжированные рычаги против «колец» на пологих склонах

Оценка эффекта: ●●●● сильно … ● слабо. Стоимость — время печати, трудозатраты и риск.

| # | Рычаг | Что делает | Ожидаемый эффект | Цена / риск | Уверенность |
|---|---|---|---|---|---|
| 1 | **Ориентация и дизайн**: наклонить половину корпуса (tilt) или разрезать корпус так, чтобы лицевые склоны были либо плоскими, либо круче 30° | Убирает зону θ≈3–20° с лицевых поверхностей | ●●●● | Поддержки; другие поверхности могут стать хуже; правка CAD (это задача другой роли). Слайсер не меняется | Высокая (физика, совет на [форуме Bambu](https://forum.bambulab.com/t/why-am-i-getting-all-of-these-annoying-ornate-top-surfaces/179925)) |
| 2 | **Z contouring (ZAA)** в OrcaSlicer ≥ 2.4 | Top-пути на склонах следуют мешу по Z внутри слоя, и ступенька «сглаживается» | ●●●● (по замерам CNC Kitchen и Orca: ZAA при 0.2 ≈ обычные 0.1; ZAA при 0.3 ≈ обычные 0.2) | Новая фича, нет защиты от коллизий, лимиты Z у X2D, печать только вне Bambu Studio. См. §6 | Средняя |
| 3 | **Variable layer height** 0.08–0.12 мм только на высотах thumb cluster и склонов | Уменьшает cusp в 1.7–2.5 раза, а полоски уже ~2 линий исчезают (остаются ровные «горизонтали») | ●●● на углах 10–25°; ● на углах < 8° | Время печати растёт локально, в 1.5–2.5 раза на этих высотах. При 0.08 и ABS-GF на 270 °C выше риск heat creep и пережога | Высокая |
| 4 | **Однородная обшивка на склонах**: `top_surface_pattern`, сниженные `top_surface_speed`/`acceleration`/`jerk`, калибровка `top_solid_infill_flow_ratio` | Убирает контраст глянца между полосками и «ёлочку» направлений | ●●(●) — визуально кольца становятся заметно мягче | Небольшая потеря скорости; нужна серия купонов | Средняя (зависит от материала) |
| 5 | **Стенки на ступеньках**: варьировать `wall_loops` (3–4) и `top_one_wall_type`/`only_one_wall_top`. Цель — чтобы узкие ступеньки заполнялись стенками, а не skin | Диагонали превращаются в концентрические линии, параллельные горизонталям | ●● | Может появиться gap fill; гипотеза, проверить на купоне | Низкая–средняя (гипотеза) |
| 6 | **Arachne vs Classic**, `precise_outer_wall`, порядок стенок | Стабильность ширины внешней линии на узких полосках | ● | Почти бесплатно | Средняя |
| 7 | **Швы**: `seam_position` (back/painted), scarf seam на внешнем контуре | Убирает «столб» шва, который пересекает кольца | ● (в зоне склонов) | Scarf может давать пятна на ABS-GF; нужен тест | Средняя |
| 8 | **Ironing** (`topmost`/`top`) | На склонах почти бесполезен. Вместе с ZAA теоретически полезен | ● без ZAA; ? с ZAA | +время, heat creep, тред про плохой ironing на X2D | Высокая (что без ZAA не работает) |
| 9 | **Смена сопла** 0.6 → 0.4 → 0.2 | Меньше `min_layer_height`, значит меньше cusp | 0.2: ●●● по геометрии, но **не для ABS-GF** | 0.2 + GF: засоры, нет профиля. 0.6 хуже на склонах | Высокая |
| 10 | **Fuzzy skin / текстура** | Маскирует, но работает только на стенках, не на top | ● (на склонах почти 0) | — | Высокая |
| 11 | Non-planar ironing «шариком» (TengerTechnologies), полный non-planar (ArcLayer, Unlayered) | Настоящая гладкость | ? | Нужна модификация головы или экспериментальный софт, коллизии, X2D не тестирован | Низкая |

**Рекомендуемая последовательность:** 4+6+7 (бесплатно, Bambu Studio) → 3 (variable layer height) → 2 (ZAA в Orca
на купонах) → 1, если 2 не созреет. Рычаг 1 стоит параллельно обсудить с CAD-ролью: он единственный с гарантированным
результатом.

---

## 5. Таблицы настроек: Bambu Studio vs OrcaSlicer

Обозначения: «X2D деф.» — фактическое значение в системном профиле X2D (0.20 Standard или 0.08 HQ), если оно
отличается от глобального default. «Эксперимент» — что пробовать на купонах. Это стартовые точки, а не проверенные
итоговые значения.

### 5.1 Высота слоя и переменная высота

| Назначение | Bambu Studio (UI / key) | OrcaSlicer (UI / key) | X2D деф. | Эксперимент |
|---|---|---|---|---|
| Базовая высота | Layer height / `layer_height` | то же | 0.20 | 0.16–0.20 для корпуса |
| Пределы для VLH | Printer settings → Extruder → Layer height limits / `min_layer_height`, `max_layer_height` | то же (Printer → Extruder) | 0.4: 0.08–0.28; 0.2: 0.04–0.14; 0.6: 0.12–0.42 | Не опускать ниже 0.08 на 0.4: Bambu пишет, что диапазон проверен в их лаборатории |
| Переменная высота | Объект → Variable layer height: кнопки **Adaptive** (слайдер detail↔speed), **Smooth** (radius, Keep min), ручная правка кривой | Variable layer height: **Adaptive** (quality), **Smooth** (radius, keep min), правка мышью; плюс Height range modifier | выкл. | Задать 0.08–0.12 на высотах склонов, Smooth radius 5–10, с переходами |
| Хранение профиля | `Metadata/layer_heights_profile.txt` в 3MF, формат `object_id=N\|z0;h0;z1;h1;…` | аналогично (общий код) | — | Генерировать скриптом для перебора (см. §7) |
| Ограничения | VLH несовместим с organic tree supports. Prime tower — только если у всех объектов одинаковый профиль ([wiki](https://wiki.bambulab.com/en/software/bambu-studio/adaptive-layer-height)) | Prime tower требует одинаковых профилей | — | ABS-GF печатается одним материалом, prime tower не нужен |
| Точная высота | Precise Z height / `precise_z_height` | то же | — | Не влияет на кольца |

### 5.2 Обшивка (top surface)

| Назначение | Bambu Studio | OrcaSlicer | X2D деф. | Эксперимент |
|---|---|---|---|---|
| Паттерн верха | Top surface pattern / `top_surface_pattern`: Concentric, Rectilinear (`zig-zag`), Monotonic, Monotonic line, **Global monotonic line**, Aligned Rectilinear, Hilbert Curve, Archimedean Chords, Octagram Spiral | `top_surface_pattern`: Monotonic, Monotonic line (деф.), Rectilinear, Aligned Rectilinear, Concentric, **Spiral Inset**, Hilbert Curve, Archimedean Chords, Octagram Spiral | `monotonicline` | Сравнить: `monotonicline` (база), `concentric` (линии параллельны горизонталям, на склонах обычно «топографичнее» и однороднее), `alignedrectilinear` (одно направление во всех слоях), `hilbertcurve` (мелкая текстура маскирует, но матовее и медленнее). Archimedean/Octagram на изогнутом корпусе дают собственные кольца, их не брать |
| Паттерн под верхом | Sub-top surface pattern / `sub_top_surface_pattern` (с 2.8.3, деф. Monotonic) | — | monotonic | Оставить monotonic |
| Направление/центр | — | Fill Order `top_surface_fill_order`; Center Surface Pattern On `center_of_surface_pattern`; фиксированные углы слоёв (2.5.0-alpha) | — | Для concentric/spiral — `each_model` |
| Расширение верха | — | Surface Expansion `top_surface_expansion` (+margin, direction) — **только 2.5.0-alpha/main** | — | Не про склоны; пропустить |
| Число слоёв обшивки | Top shell layers `top_shell_layers` / Top shell thickness `top_shell_thickness` | то же | 5 / 1.0 (0.08 HQ: 9 / 1.0) | ≥ 1.0 мм. Влияет на просвечивание инфилла, а не на кольца |
| Плотность | Top surface density `top_surface_density` | то же | 100 % | 100 % |
| Поток верха | Top surface flow ratio `top_solid_infill_flow_ratio` | то же | 1.0 | 0.95–1.0 после калибровки flow (ABS-GF: `filament_flow_ratio 0.95`) |
| Ширина линии | `top_surface_line_width` | то же | 0.42 | 0.38–0.42 (уже линия — тоньше штриховка) |
| Overlap с периметром | — | Infill/Wall Overlap `top_bottom_infill_wall_overlap` | — | 15–25 % |
| Одна стенка на верхе | Only one wall on top surfaces / `top_one_wall_type`: Not apply / Top surfaces (деф.) / Topmost surface; порог Top area threshold `top_area_threshold` (dev-mode, 200 %) | Only one wall on top surfaces / `only_one_wall_top` (bool); Threshold `min_width_top_surface` | Top surfaces | Попробовать «Not apply» + `wall_loops` 3, тогда узкие ступеньки заполняются стенками (гипотеза рычага 5) |
| Ensure vertical shell thickness | `ensure_vertical_shell_thickness`: Disabled / Partial / Enabled (деф.) | None / Critical Only / Moderate / All (деф.) | Enabled | Влияет на внутреннюю обшивку под склонами. На кольца почти не влияет, на время — заметно. Для экономии: Partial / Moderate |

### 5.3 Стенки, швы, точность

| Назначение | Bambu Studio | OrcaSlicer | X2D деф. | Эксперимент |
|---|---|---|---|---|
| Генератор стенок | Wall generator `wall_generator`: Classic / Arachne (глобальный деф. Arachne, но системный профиль ставит **classic**) | то же (деф. Arachne) | classic | Arachne vs Classic на купоне. Arachne лучше на узких ребрах, Classic даёт стабильнее ширину внешней линии |
| Порядок стенок | Order of walls `wall_sequence`: inner/outer (деф.), outer/inner, inner-outer-inner | Walls printing order: Inner/Outer, Outer/Inner, Inner/Outer/Inner | inner/outer | inner/outer для качества склонов. С ZAA автор fork'а советует outer/inner (меньше «соплей») |
| Precise wall | `precise_outer_wall` — в Bambu скрыт (`comDevelop`, деф. false) | Precise wall, деф. **true** (Simple) | — | В Orca оставить включённым. Работает с Inner/Outer |
| Шов | Seam position `seam_position`: Nearest / Aligned (деф.) / Back / Random; рисование шва | то же + `staggered_inner_seams`, `seam_gap`, Precise Seam modifiers (2.5.0-alpha) | aligned | Back или нарисованный шов на задней стенке, подальше от thumb-зоны |
| Scarf seam | Scarf seam type `seam_slope_type` (None / Contour / Contour and hole); Smart scarf `seam_slope_conditional`; `scarf_angle_threshold 155`; `seam_slope_start_height 10 %`; `seam_slope_min_length 10`; `seam_slope_steps 10`; `override_filament_scarf_seam_setting` (scarf есть и в filament) | `seam_slope_type`, `seam_slope_conditional`, `scarf_angle_threshold 155`, `scarf_overhang_threshold`, `scarf_joint_speed`, `seam_slope_min_length 20`, `scarf_joint_flow_ratio`, `role_based_wipe_speed`, `wipe_on_loops` | None | Contour + conditional на купоне со скруглёнными стенками |
| Small perimeters | Small perimeter speed `small_perimeter_speed` / `small_perimeter_threshold` | то же | 50 % / 0 | 50 % и порог 0 оставить. На колодцах под свитчи — отдельный вопрос |
| Сглаживание скорости | Smooth speed discontinuity area `smooth_speed_discontinuity_area` + Smooth coefficient `smooth_coefficient`; Smoothing wall speed along Z (experimental) `z_direction_outwall_speed_continuous` | — | coef 4; Z-smoothing **вкл.** | Оставить. Уменьшает полосы глянца на стенках |
| Arc fitting | Arc fitting `enable_arc_fitting` (bool) | `enable_arc_fitting`: disabled / enabled / sparse_infill | off | **Off.** Bambu держит off в профилях. В Orca на ZAA-путях дуги и так отключаются (`GCode.cpp`: `path.z_contoured`), а GCodeZAA требует off |
| Resolution | `resolution` | то же | 0.012 | Оставить |

### 5.4 Скорость, ускорение, рывок

| Назначение | Bambu Studio | OrcaSlicer | X2D деф. (0.20 Std) | Эксперимент для склонов (ABS-GF) |
|---|---|---|---|---|
| Скорость верха | Top surface `top_surface_speed` | то же | 200 (0.08 HQ: 120) | 60–100 мм/с |
| Ускорение верха | Top surface `top_surface_acceleration` | то же | 2000 | 1000–2000 |
| Рывок верха | Top surface jerk `top_surface_jerk` (деф. 9) | то же | 9 | 5–9. Прошивка Bambu, вероятно, трактует jerk иначе, чем Marlin: проверить по G-code (`M205`?) — открытый вопрос |
| Внешняя стенка | `outer_wall_speed`, `outer_wall_acceleration`, `outer_wall_jerk` | то же | 200 / 5000 | 60–120 / 2000–3000 |
| Overhang | Slow down for overhang `enable_overhang_speed`, `overhang_1_4…4_4_speed`, `overhang_totally_speed` | то же + `slowdown_for_curled_perimeters` | вкл. | Оставить. Корпус dactyl имеет нависания по нижнему краю |
| Объёмный лимит | Max volumetric speed (filament) | то же | 12 мм³/с | Не трогать |

### 5.5 Ironing

| Назначение | Bambu Studio | OrcaSlicer | Деф. | Комментарий |
|---|---|---|---|---|
| Тип | Ironing Type `ironing_type`: No ironing / Top surfaces / Topmost surface / All solid layer | то же (All top surfaces / Topmost surface only / All solid layers) | off | **На склонах не помогает** ([Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/parameter/ironing)) |
| Паттерн | `ironing_pattern`: Concentric / Rectilinear / Archimedean Chords (`ironingarchimedeanspiral`, с 2.8.3) | Rectilinear / Concentric | rectilinear | — |
| Поток | `ironing_flow` | то же | 10 % (X2D 0.08 HQ: 8 %) | ABS-GF: 8–15 % |
| Шаг | `ironing_spacing` | то же | 0.15 (common) | 0.10–0.15 |
| Отступ | `ironing_inset` (dev-mode) | `ironing_inset` | 0.21 | — |
| Угол | — | `ironing_angle`, `ironing_angle_fixed` | 0 | — |
| Расширение | — | `ironing_expansion` (Expert; **активно только при `zaa_enabled`**) | 0 | Для ZAA+ironing |
| Скорость | `ironing_speed` | то же | 30 | 20–40 |

Риски на X2D: тред [«Ironing looks terrible on X2D»](https://forum.bambulab.com/t/ironing-looks-terrible-on-x2d/257482)
(август 2026, PLA). Там описаны неравномерность, недоэкструзия и «тени». Поддержка Bambu ответила, что это вопрос
параметров. Сообщество подозревает управление экструдером на малых расходах. Для ABS-GF данных нет.

### 5.6 Охлаждение, материал, калибровка

| Назначение | Bambu Studio | OrcaSlicer | ABS-GF X2D деф. | Комментарий |
|---|---|---|---|---|
| Вентилятор | `fan_max_speed`, `fan_min_speed`, `fan_cooling_layer_time`, `overhang_fan_speed`, `overhang_fan_threshold` | то же | max 30 %, layer time 12, overhang 30 % при 10 % | Для глянца склонов держать стабильный обдув. Скачки вентилятора дают полосы |
| Минимальное время слоя | `slow_down_layer_time`, `slow_down_min_speed` | то же | 4 с / 20 мм/с | На маленьких верхних слоях thumb cluster скорость будет «прыгать». Проверить в превью (Layer time) |
| Камера | `chamber_temperatures` | то же | 60 °C | — |
| Pressure advance | Filament → Enable pressure advance `enable_pressure_advance` / `pressure_advance`; Flow Dynamics Calibration; на X2D авто-калибровка перед печатью (только левая голова) | то же + **Adaptive PA** `adaptive_pressure_advance` (официально протестирован только с Klipper; на Bambu «может работать, не проверено») | авто | В Orca на Bambu использовать фиксированный K из калибровки |
| Flow | `filament_flow_ratio`, калибровка Flow rate | то же + Orca Calibration → Flow rate (YOLO/классика) | 0.95 | Калибровать на конкретной катушке |

---

## 6. Non-planar / ZAA: варианты, зрелость, риски на X2D

### 6.1 Обзор проектов

| Проект | Что это | Статус на 2026-12 | Bambu / X2D | Зрелость |
|---|---|---|---|---|
| **OrcaSlicer Z contouring (ZAA)** | После слайсинга шаг `posContouring` делает raycast каждой точки top-пути в исходный меш и задаёт Z в точке (Polyline → Polyline3). Слои остаются номинальными | В main с 2.4.0-alpha (25.05.2026), есть в 2.4.2 stable и 2.5.0-alpha. Expert mode. PR [#12736](https://github.com/OrcaSlicer/OrcaSlicer/pull/12736) (adob) заменил #12225 (mnott) | Автор тестировал на X1C. Профили X2D в Orca есть. Печать — только вне облака Bambu | **Бета.** Основной кандидат |
| [adob/BambuStudio-ZAA](https://github.com/adob/BambuStudio-ZAA) | Исходный fork Bambu Studio | Автор сам рекомендует Orca nightly/main | Fork не подписан: «Your software is not signed…», печать блокируется (H2D, A1 mini). P2S не поддерживался ([форум](https://forum.bambulab.com/t/anti-aliasing-for-fdm-3d-printing-is-finally-here/232671)) | Не использовать |
| PR [bambulab/BambuStudio#9727](https://github.com/bambulab/BambuStudio/pull/9727) | Порт ZAA в официальный Bambu Studio | Не влит. По [3DBite](https://3dbite.com/z-anti-aliasing-explained-orcaslicer/), Bambu отклонила идею как «слишком сложную для пользователей». В Bambu Studio master `zaa_*` ключей нет | — | Нет |
| [Theaninova/GCodeZAA](https://github.com/Theaninova/GCodeZAA) | Python-постпроцессор G-code: STL + G-code → контурные top-пути | Proof of concept, 13 коммитов. Только Klipper (Marlin не поддерживается). Arc fitting должен быть off, порядок стенок inner/outer | Bambu Studio: есть инструкция, но «работает только в Orca» | Исследовательский |
| [TengerTechnologies/NonPlanarIroning](https://github.com/TengerTechnologies/NonPlanarIroning) | Постпроцессор: non-planar ironing по height-map с проверкой коллизий; лучше всего с «шаровым» утюгом | WIP, проверен только с PrusaSlicer/Marlin | Не тестирован | Эксперимент, нужна механика |
| [ArcLayer](https://github.com/giwrgosgeo97/arclayer) | Отдельный слайсер: конические слои и режим «follow top surface» | v0.1, 4 коммита, только Windows; на реальном принтере проверен только A1 | Пресеты X1C/H2D есть, X2D нет; нужен LAN + Developer | Игрушка |
| [Unlayered Slicer](https://github.com/Unlayered3D/Unlayered-Slicer) | Fork Orca 2.5-dev, «multiplanar», виртуальный режим для 3 осей | Без публичных бинарников | Только LAN | Не для нас |
| QuickCurve (Lefebvre et al., [arXiv 2406.03966](https://arxiv.org/abs/2406.03966v1)) | Научный «slightly non-planar» с избеганием коллизий (IceSL) | Исследование | — | Справочно |
| «Kirigami», «contour layering» | Проектов с такими названиями для FDM-слайсинга не нашёл | — | — | — |

### 6.2 Настройки ZAA в OrcaSlicer (Print settings → Quality → Z Contouring, Expert)

| UI | key | CLI | Деф. (main и v2.4.2) | Смысл |
|---|---|---|---|---|
| Z contouring enabled | `zaa_enabled` | `--zaa-enabled=1` | false | Главный выключатель |
| Minimum Z height | `zaa_min_z` | `--zaa-min-z=0.05` | **0.05** (в PR указано 0.06, на wiki «не указан») | Минимальная локальная толщина и смещение плоскости слайса. Меньше — сильнее контуринг, тоньше минимум. Стенки никогда не поднимаются |
| Minimize wall height angle | `zaa_minimize_perimeter_height` | `--zaa-minimize-perimeter-height=35` | 35° | Понижает высоту top-периметров на склонах круче угла; 0 — выкл. |
| Don't alternate fill direction | `zaa_dont_alternate_fill_direction` | `--zaa-dont-alternate-fill-direction=1` | false | Одно направление заливки во всех слоях |
| (per-region disable) | `zaa_region_disable` | — | — | Упомянут в release notes 2.4.0-alpha, **в PrintConfig main не найден** |

### 6.3 Риски ZAA именно на X2D

1. **Лимиты Z.** Профиль X2D: Z ≤ 20 мм/с, a_z ≤ 500 мм/с², jerk_z 3 мм/с. При движении по склону θ доля Z равна
   `v·tanθ`. При 120 мм/с и θ = 10° это ≈ 21 мм/с, то есть на границе. Каждый перегиб Z (вершина ступеньки) ограничен
   рывком 3 мм/с, и планировщик прошивки будет замедлять XY. Неравномерная скорость даёт полосы глянца. **Обход:**
   `top_surface_speed` 40–60 мм/с на ZAA-купонах. Проверить фактические F и Z в G-code (§7).
2. **Механика Z.** У X2D движется стол по Z, как в семействе X1 (это предположение: в спецификации конструкция Z
   не описана). Микроперемещения 0.01–0.1 мм тяжёлым столом, люфт винтов и выравнивание Z (TechRadar: «Z-axis
   alignment 2.5/5») могут съесть эффект. Нужно измерение на купоне.
3. **Коллизии.** В реализации их нет. Wiki и 3DBite: изменения малы, «большинство» коллизий избегается, гарантий нет.
   Сопло Bambu короткое, с конусом. На склонах до ~20° при Δz ≤ 1 слоя риск низкий, но не нулевой.
4. **Совместимость с фичами.** Известные проблемы в PR: ironing после ZAA «рвётся» в тонких местах; ошибка
   «Bad min Z value» из-за плавающей точки; возможны проблемы со scarf seam; ZAA «видит» геометрию с другой стороны
   детали. Только top-facing, без нижних поверхностей. Сочетание ZAA с variable layer height — **не исследовано**
   (открытый вопрос).
5. **Путь печати.** Bambu Authorization Control: из Orca на X2D печатать через Developer Mode (LAN-only, без облака
   и Handy), Bambu Connect или USB. В 2.5.0-alpha сообщают о падении при подключении к X2D. Безопаснее: Orca 2.4.2 →
   экспорт `.gcode.3mf` → USB или Bambu Connect.
6. **Прошивка и «нестандартный» G-code.** Bambu заявляет, что сторонний G-code поддерживается, «часть функций может
   быть недоступна». Нужна проверка, что прошивка X2D не отбрасывает G1 с одновременными XYZE на каждом сегменте и не
   ломает Auto Lift (`z_hop_types = Auto Lift`) после ZAA-сегментов. В G-code Orca после контуринга есть явные
   `travel_to_z(…"set Z for contouring")` и `"reset Z after contouring"`, по ним удобно грепать.

**Вывод:** ZAA — главная ставка на «профессиональную» поверхность без постобработки, но сначала нужна серия купонов
(клин 3–25°, купол, срез thumb cluster), и только потом корпус.

---

## 7. Инспекция G-code и CLI-воркфлоу (Linux-контейнер)

### 7.1 Превью в GUI

Режимы цветовой схемы в Bambu Studio Preview ([wiki](https://wiki.bambulab.com/en/software/bambu-studio/view-slicing-information)):
Line Type, Filament, Print Speed, Layer Height, Line Width, Volumetric Flow Rate, Layer Time, Fan Speed, Temperature.
Есть слайдеры слоя и хода, а также режим одного слоя. В Orca то же плюс Acceleration/Jerk/Chronology (по версиям).

Что смотреть на склонах:
- **Line Type:** где Top surface, а где Outer wall на каждой ступеньке. Ширина полоски должна совпадать с §2.1.
- **Print Speed / Layer Time:** нет ли скачков из-за `slow_down_layer_time` на верхних слоях thumb cluster.
- **Layer Height:** как применился профиль VLH.
- С ZAA — режим Height/3D: top-пути должны идти «по склону», а не плоскими террасами.

### 7.2 Структура выхода

- `--export-3mf out.gcode.3mf` — это ZIP. Внутри: `Metadata/plate_N.gcode`, `Metadata/slice_info.config`,
  `Metadata/project_settings.config`, `Metadata/layer_heights_profile.txt`, `Metadata/plate_N.png`.
- Ключевые комментарии в G-code (зарезервированные теги `GCodeProcessor`): `; FEATURE: <роль>`
  (например `Outer wall`, `Inner wall`, `Top surface`, `Internal solid infill`, `Ironing`, `Gap infill`),
  `; LINE_WIDTH: `, `; LAYER_HEIGHT: `, `; CHANGE_LAYER`, `; WIPE_START/END`, `; PA_CHANGE:`. Для ZAA в Orca есть
  комментарии `set Z for contouring` и `reset Z after contouring`.
- Профиль VLH в 3MF: `Metadata/layer_heights_profile.txt` формата `object_id=1|0.000000;0.200000;12.0;0.200000;12.2;0.08;…`
  (пары `z;h`, см. `bbs_3mf.cpp::_add_layer_height_profile_file_to_archive`). Его можно генерировать
  программно и подставлять в 3MF для перебора.

### 7.3 Python-анализ (без тяжёлых зависимостей)

Своего парсера на ~100 строк достаточно: читаем `plate_1.gcode`, отслеживаем G90/G91/M82/M83, X/Y/Z/E/F,
`; FEATURE:`, `; LAYER_HEIGHT:`. Готовые библиотеки: [`gcodeparser`](https://pypi.org/project/gcodeparser/)
(простой токенайзер) и [`gcode-lib`](https://libraries.io/pypi/gcode-lib) (статистика, линеаризация дуг,
ориентирован на Prusa/.bgcode). Bambu 3MF ни одна из них не распаковывает, это делается через `zipfile`.

Метрики для сравнения прогонов:
1. Доля длины `Top surface` в Z-диапазоне thumb cluster и средняя длина непрерывного сегмента.
2. Распределение F (скорость) и фактическая скорость с учётом Z-лимитов (20 мм/с, 500 мм/с²) для top и outer wall.
3. Число слоёв, суммарное время (из `slice_info.config`) и время на Z-диапазоне склона.
4. Для ZAA: число G1 с изменением Z внутри слоя, max/min ΔZ от номинала, минимальная локальная толщина
   (не меньше `zaa_min_z`), крутизна `dz/dxy` и предсказанная скорость Z.
5. Карта «где top-skin, где стенки» — растеризация XY по слоям в PNG (matplotlib) для визуального сравнения с фото.

### 7.4 CLI: проверенные флаги

Списки опций взяты из `CLIActionsConfigDef`/`CLITransformConfigDef`/`CLIMiscConfigDef` в `PrintConfig.cpp`
(master/main, 2026-12-07).

| Действие | Bambu Studio (`bambu-studio`) | OrcaSlicer (`orca-slicer`) |
|---|---|---|
| Слайсинг | `--slice 0` (все пластины) / `--slice N` | то же |
| Экспорт | `--export-3mf f.3mf`, `--export-gcode`, `--export-settings s.json`, `--export-slicedata dir`, `--load-slicedata dir`, `--export-stl(s)`, `--export-png N` | то же, кроме `--export-png`; плюс `--inspect-mesh`, `--inspect-paint`, `--strict` |
| Профили | `--load-settings "machine.json;process.json"`, `--load-filaments "f1.json;f2.json"`, `--load-filament-ids`, `--uptodate[-settings/-filaments]` | то же |
| Переопределение | `--key-name=value` (высший приоритет; затем load-settings; затем 3MF). Ключ получается заменой `_` на `-`: `ConfigOptionDef::cli_args` в `Config.cpp`, парсер `DynamicPrintAndCLIConfig` | `--key-name=value` (тот же механизм; векторы через запятую, повтор флага **добавляет** элементы) |
| Каталоги | `--outputdir`, `--datadir` (с 2.8.2) | то же |
| Трансформации | `--arrange 0/1`, `--orient`, `--rotate`, `--scale`, `--ensure-on-bed`, … | то же + `--ground-largest-face`, `--ground-face-normal` и др. |
| Сервисные | `--debug 0..5`, `--pipe name`, `--mstpp sec` (таймаут на пластину, деф. 300), `--mtcpp`, `--no-check`, `--allow-newer-file`, `--skip-useless-pick`, `--sw_renderer`, `--estimate-mode`, `--check-preset`, `--camera-view` | `--debug`, `--logfile`, `--pipe`, `--mstpp`, `--mtcpp`, `--no-check`, `--allow-newer-file`, `--export-statistics`, `--sw_renderer`; плюс в main **`--mcp`, `--mcp-port`, `--mcp-stdio`, `--run`, `--cad`** (не изучались) |
| Справка | `--help` | `--help`, `--help-fff` |

Подводные камни (по [Bambu CLI wiki](https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage),
[printago](https://printago.io/blog/bambu-studio-cli-reference), [форуму](https://forum.bambulab.com/t/cli-cannot-apply-external-presets/197842),
[bambuddy](https://raw.githubusercontent.com/maziggy/bambuddy/main/slicer-api/README.md)):
- В `--load-settings` нужны **полные** конфиги (экспорт из GUI или `--export-settings`), а не системные фрагменты с
  `inherits`. Bambuddy пишет собственный resolver цепочки `inherits` и переписывает `from: "User"` → `"system"`.
- Флаги с подчёркиванием (`--load_settings`) дают `Invalid option`. Писать через дефис.
- Миниатюры рендерятся через GLFW (`glfwInit` в `BambuStudio.cpp`). Без дисплея нужен `xvfb-run -a …` или `--sw_renderer`
  (встроенный MESA). Xvfb в этом контейнере установлен.
- Профили Orca и Bambu не взаимозаменяемы. Для каждого слайсера экспортировать свои.
- Каждый прогон запускать в отдельном временном каталоге, потому что слайсеры оставляют много временных файлов.

### 7.5 Шаблон перебора (sweep)

```bash
# Один раз: из GUI экспортировать полные machine.json / process.json / filament.json (X2D 0.4, ABS-GF)
# и подготовить coupon.3mf (клин 3–25°, купол, кусок thumb cluster) с нужным профилем VLH.
for pat in monotonicline concentric alignedrectilinear hilbertcurve; do
  for spd in 60 100 200; do
    out=runs/${pat}_${spd}; mkdir -p "$out"
    xvfb-run -a orca-slicer \
      --load-settings "cfg/machine.json;cfg/process.json" --load-filaments cfg/abs_gf.json \
      --top-surface-pattern=$pat --top-surface-speed=$spd \
      --slice 1 --mstpp 600 --outputdir "$out" --export-3mf "$out/out.gcode.3mf" coupon.3mf \
      > "$out/log.txt" 2>&1
    python3 -I tools/gcode_metrics.py "$out/out.gcode.3mf" > "$out/metrics.json"
  done
done
# ZAA: добавить --zaa-enabled=1 --zaa-min-z=0.05 --zaa-minimize-perimeter-height=35
```

(Для Bambu Studio то же, но через `bambu-studio`. Переопределения пишутся так же через дефисы (`--top-surface-pattern=…`):
по исходнику `Config.cpp` используется общий с PrusaSlicer механизм `_`→`-`. Сочетание с `--load-settings` надо
проверить запуском.)

Этот вывод сделан только по исходникам и документации. Бинарники в контейнере не запускались: GitHub releases из
сессии недоступны (403).

---

## 8. Минимальный план купонов (для роли оператора)

1. **Купон A, «клин-лестница»:** 5 клиньев 3/6/10/15/25° шириной 30 мм плюс купол R40, ABS-GF, 0.4.
   Матрица: {0.20 const, VLH 0.08–0.12, ZAA@0.20, ZAA@0.16} × {monotonicline, concentric}. Отсюда 8 печатей.
2. **Купон B:** вырезанный из CAD кусок thumb cluster с реальной кривизной. Печатать 2–3 лучшие конфигурации
   из A.
3. **Оценка:** фото под скользящим светом (один угол и одна экспозиция), при возможности профилометр или щуп, плюс
   метрики из §7.3.
4. **Только после этого** — полный корпус.

---

## 9. Открытые вопросы

1. Как прошивка X2D исполняет плотный поток G1 с XYZ на каждом сегменте при Z-jerk 3 мм/с: будут ли видимые
   замедления или «дробление»? Нужен тест (ZAA-купон плюс замер времени против оценки слайсера).
2. Совместимость ZAA с variable layer height и с `top_surface_pattern = concentric` в Orca 2.4.2 (в исходниках
   явных запретов не видно, но и тестов нет).
3. Нужна ли для ZAA-печати Developer Mode, или достаточно USB/Bambu Connect без изменений G-code? Не будет ли
   прошивка X2D переписывать или отвергать сторонний `.gcode.3mf`?
4. Как Bambu firmware трактует `top_surface_jerk` и `default_jerk`: Marlin-jerk или junction deviation?
   Проверить, какие M-коды слайсер вставляет перед `; FEATURE: Top surface`.
5. Насколько матовость ABS-GF сама гасит диагональные линии. Может оказаться, что после рычагов 3–5 «диагоналей» не
   видно и остаются только кольца.
6. Есть ли у X2D существенный люфт или нелинейность Z при микрошагах 0.01–0.05 мм (Vision Encoder касается XY)?
7. Реальная полезность «Not apply» для Only one wall плюс 3–4 стенки на склонах (гипотеза рычага 5).
8. Реальный запуск CLI обоих слайсеров в контейнере (AppImage/Flatpak + `xvfb-run`). Синтаксис (`--key-name=value`)
   подтверждён по исходникам, а работу на полных экспортированных профилях X2D и ABS-GF пока никто не проверял.
9. Возраст и стабильность X2D-профилей в Orca 2.4.2 по сравнению с Bambu Studio 2.8.x (в 2.8.2.61 Bambu правила
   «аномальные значения» пресетов X2D).

---

## 10. Источники

Принтер и материал
- Bambu Lab blog, X2D launch — https://blog.bambulab.com/xcellence-made-simple-bambu-lab-presents-the-x2d/
- X2D spec PDF — https://store.bblcdn.com/s7/default/9e5a2e55561347cba2838a0c98c15ace/X2D_spec.pdf
- TechRadar review — https://www.techradar.com/pro/bambu-lab-x2d-3d-printer-review
- Fauxhammer review — https://www.fauxhammer.com/reviews/bambu-x2d-review-great-value-smart-features-and-one-big-problem/
- bambureviews specs — https://bambureviews.com/posts/bambu-lab-x2d-specs/
- sfmth printer guide — https://sfmth.github.io/3d_printing_info/printers/bambu-x2d.html
- Bambu ABS-GF TDS — https://www.lesimprimantes3d.fr/dl/Bambu_ABS-GF_Technical_Data_Sheet.pdf
- Forum: ABS-GF smoothing — https://forum.bambulab.com/t/abs-gf-smoothing/83754

Bambu Studio
- Adaptive layer height (wiki) — https://wiki.bambulab.com/en/software/bambu-studio/adaptive-layer-height
- Layer height limits (forum) — https://forum.bambulab.com/t/set-minimum-and-maximums-for-variable-layer-height/67875
- Ironing (wiki) — https://wiki.bambulab.com/en/software/bambu-studio/parameter/ironing
- View slicing information (wiki) — https://wiki.bambulab.com/en/software/bambu-studio/view-slicing-information
- Releases (2.8.x notes) — https://github.com/bambulab/BambuStudio/releases
- CLI wiki — https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage
- Исходники: `src/libslic3r/PrintConfig.cpp`, `src/BambuStudio.cpp`, `src/libslic3r/Format/bbs_3mf.cpp`,
  `src/libslic3r/GCode/GCodeProcessor.cpp`, `src/libslic3r/ExtrusionEntity.cpp`, `resources/profiles/BBL.json` и
  `resources/profiles/BBL/{machine,process,filament}/*X2D*.json` — https://github.com/bambulab/BambuStudio
- Third-party integration / Authorization — https://wiki.bambulab.com/en/software/third-party-integration
- Forum: Ironing on X2D — https://forum.bambulab.com/t/ironing-looks-terrible-on-x2d/257482
- Forum: ornate top surfaces on slopes — https://forum.bambulab.com/t/why-am-i-getting-all-of-these-annoying-ornate-top-surfaces/179925
- Forum: X2D with Orca — https://forum.bambulab.com/t/x2d-with-orca/257722
- Forum: CLI presets — https://forum.bambulab.com/t/cli-cannot-apply-external-presets/197842

OrcaSlicer
- Top/bottom shells — https://www.orcaslicer.com/wiki/print_settings/strength/strength_settings_top_bottom_shells.html
- Walls & surfaces — https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html
- Precision — https://orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html
- Seam — https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_seam
- Ironing — https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_ironing
- Z contouring — https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_z_contouring
- Adaptive PA — https://www.orcaslicer.com/wiki/calibration/adaptive_pressure_advance_calib
- CLI mode / actions / misc — https://www.orcaslicer.com/wiki/cli/cli_mode , https://www.orcaslicer.com/wiki/cli/cli_actions , https://www.orcaslicer.com/wiki/cli/cli_misc
- Release 2.4.0-alpha — https://github.com/OrcaSlicer/OrcaSlicer/wiki/release_2_4_0_alpha
- Release 2.4.0 — https://www.orcaslicer.com/wiki/releases/release_2_4_0
- Release 2.5.0-alpha — https://www.orcaslicer.com/wiki/releases/release_2_5_0_alpha
- Releases — https://github.com/OrcaSlicer/OrcaSlicer/releases
- ZAA PR #12736 — https://github.com/OrcaSlicer/OrcaSlicer/pull/12736
- ZAA feature request #10045 — https://github.com/OrcaSlicer/OrcaSlicer/issues/10045
- Исходники: `src/libslic3r/PrintConfig.cpp` (main и v2.4.2), `src/libslic3r/GCode.cpp`, `src/libslic3r/Print.cpp`,
  `src/slic3r/GUI/ConfigManipulation.cpp` — https://github.com/OrcaSlicer/OrcaSlicer

Non-planar / ZAA
- adob/BambuStudio-ZAA — https://github.com/adob/BambuStudio-ZAA
- BambuStudio PR #9727 — https://github.com/bambulab/BambuStudio/pull/9727
- Theaninova/GCodeZAA — https://github.com/Theaninova/GCodeZAA
- Forum: Anti-aliasing for FDM — https://forum.bambulab.com/t/anti-aliasing-for-fdm-3d-printing-is-finally-here/232671
- All3DP: OrcaSlicer 2.4 alpha (ZAA) — https://all3dp.com/4/massive-orcaslicer-update-lands-with-z-anti-aliasing-stronger-gyroid-infill-and-a-cloud-of-its-own/
- 3DBite: ZAA explained — https://3dbite.com/z-anti-aliasing-explained-orcaslicer/
- Song et al., arXiv 1609.03032 (основа ZAA) — https://arxiv.org/abs/1609.03032v2
- QuickCurve, arXiv 2406.03966 — https://arxiv.org/abs/2406.03966v1
- TengerTechnologies/NonPlanarIroning — https://github.com/TengerTechnologies/NonPlanarIroning
- Hackaday: non-planar ironing — https://hackaday.com/2025/09/17/smooth-non-planar-3d-ironing/
- Fabbaloo: non-planar ironing — https://www.fabbaloo.com/news/non-planar-3d-print-ironing-may-soon-be-available-in-all-slicers
- ArcLayer — https://github.com/giwrgosgeo97/arclayer
- Unlayered Slicer — https://github.com/Unlayered3D/Unlayered-Slicer
- positron48/OrcaSlicer-nonplanar — https://github.com/positron48/OrcaSlicer-nonplanar

Инструменты G-code и CLI
- printago Bambu CLI reference — https://printago.io/blog/bambu-studio-cli-reference
- bambuddy slicer-api — https://raw.githubusercontent.com/maziggy/bambuddy/main/slicer-api/README.md
- gcodeparser — https://pypi.org/project/gcodeparser/
- gcode-lib — https://libraries.io/pypi/gcode-lib
