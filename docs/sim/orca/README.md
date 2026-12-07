# Симуляция в OrcaSlicer 2.5.3: Cygnus 3x5 top, Bambu Lab X2D + Bambu ABS-GF (2026-12-07)

Та же задача, что в `../README.md` (PrusaSlicer), но нарезано настоящим OrcaSlicer 2.5.3 (macOS CLI) с системными профилями Orca:

- принтер: **Bambu Lab X2D 0.4 nozzle**
- процесс: **0.16mm Standard @BBL X2D** (и **0.20mm Standard @BBL X2D** для ZAA 0.20)
- филамент: **Bambu ABS-GF @BBL X2D**
- поверх профиля во всех прогонах: `enable_support=1`, `support_threshold_angle=45` (тип поддержек по профилю: `tree(auto)`), `brim_type=outer_only`, `brim_width=5`, `enable_arc_fitting=0` (чтобы парсер видел прямые сегменты), `curr_bed_type="Textured PEI Plate"`.
- Профиль X2D по умолчанию: **2 периметра**, 6 top-слоёв, monotonic line, шов `aligned`, 270 °C, камера 60 °C.

## Результаты

«Skin, м» и «стенки, м» = длина траекторий, лежащих на видимой верхней (лицевой) поверхности всей детали (≤ 0.45 мм от поверхности, нормаль вверх), как в Prusa-прогоне. «Откл. стенок» = среднее/p95 расстояние от оси видимой внешней стенки до поверхности модели (прокси ступенчатости; в нём сидит и половина ширины валика, поэтому важна разница, а не абсолют). «Z-ход» = доля сегментов, у которых Z меняется внутри слоя (работа ZAA). Время и граммы из `--export-statistics` Orca (полное время с подготовкой).

| Прогон | Слой | Skin на лице, м | Стенки на лице, м | Откл. стенок mean / p95, мм | Z-ход ZAA | Время | Филамент, г (деталь + поддержки) | Слоёв |
|---|---|---|---|---|---|---|---|---|
| upright | 0.16 | **16.7** | 80.4 | 0.159 / 0.227 | 0 % | 8 ч 24 мин | 88.8 (51.2 + 37.6) | 318 |
| diag45 | 0.16 | **0.9** | 94.8 | 0.173 / 0.266 | 0 % | 8 ч 37 мин | 101.4 (53.9 + 47.5) | 732 |
| diag55 | 0.16 | **1.0** | 93.0 | 0.196 / 0.294 | 0 % | 8 ч 20 мин | 97.5 (55.0 + 42.5) | 681 |
| upright, 4 периметра | 0.16 | **3.5** | 80.4 | 0.159 / 0.226 | 0 % | 8 ч 51 мин | 96.8 (59.1 + 37.6) | 318 |
| upright + ZAA | 0.16 | 20.4 | 80.7 | 0.153 / 0.226 | 8.6 % стенок, 4.3 % skin | 8 ч 28 мин | 88.6 (50.9 + 37.6) | 318 |
| upright | 0.20 | 18.9 | 64.4 | 0.154 / 0.225 | 0 % | 6 ч 40 мин | 83.3 (48.2 + 35.1) | 255 |
| upright + ZAA | 0.20 | 22.9 | 64.9 | 0.143 / 0.209 | 10.9 % стенок, 6.8 % skin | 6 ч 44 мин | 83.0 (47.8 + 35.1) | 255 |

## Что видно

1. **Вывод Prusa-прогона подтверждается в Orca.** Диагональные ориентации почти полностью убирают top-skin с лицевой поверхности (16.7 м → ~1 м), то есть «кольца + штриховку» на thumb cluster. Цена: в 2.3 раза больше слоёв, поддержек на 5–10 г больше, время почти то же (8.3–8.6 ч).
2. **Новое: дефолтные 2 периметра X2D сами по себе выводят skin на лицо.** В upright 0.16 у Orca skin 16.7 м против 4.3 м у Prusa (там было 4 периметра). Прогон `upright, 4 периметра` даёт 3.5 м, то есть разницу объясняют периметры, а не слайсер. Для upright-печати `wall_loops ≥ 4` обязательно: +27 мин и +8 г.
3. **ZAA в Orca 2.5.3 работает, но эффект на этой геометрии скромный.** Z меняется внутри слоя у 8–11 % сегментов стенок, у 4–7 % сегментов skin. Отклонение стенок от поверхности падает на 4–7 % (0.159 → 0.153 мм на 0.16, 0.154 → 0.143 мм на 0.20, p95 на 0.20: 0.225 → 0.209). Время +4 мин. Рост «skin на лице» с ZAA артефакт метрики: изогнутые по Z дорожки skin подходят ближе к поверхности и попадают в допуск 0.45 мм. Это не значит, что skin стало больше. ZAA сглаживает ступеньки, но не убирает границы top-skin. Против дефекта с фото главные рычаги: ориентация и/или ≥ 4 периметра.
4. ZAA 0.20 по отклонению стенок (0.143) лучше, чем 0.16 без ZAA (0.159), и на 1 ч 40 мин быстрее. Это кандидат для физического купона: 0.20 + ZAA против 0.16 без ZAA.

## Файлы

- `png/<run>-surface.png`, `png/<run>-thumb.png`: видимая верхняя поверхность, вид сверху (серое — внешние стенки, полосы = слои; красное — top/solid skin). Thumb = `--roi 0,60,60,133`.
- `png/section-thumb-x30*.png`: боковой срез x = 30 мм (thumb zone), чёрное — поверхность модели, точки — траектории: upright 0.16/0.20 с ZAA и без. `-zoom` — пологий участок y 60–67.
- `png/upright_w4-thumb.png`: upright с 4 периметрами.
- `stats/*.statistics.json`: статистика Orca (`--export-statistics`): время, граммы, разбивка по фичам и слоям.
- `profiles/`: стабы пресетов (`inherits` от системных) и полностью развёрнутые конфиги, экспортированные из Orca (`resolved_*.json`).
- `slice.sh`: обёртка CLI, которой всё нарезано.
- Новые скрипты: `scripts/surface_deviation.py` (метрика отклонения и Z-хода), `scripts/section_view.py` (боковой срез), `scripts/gcode_center.py` (центр детали на столе по bbox внешних стенок, для `--center`).

G-code (56–75 МБ на прогон) в репо не кладу: он воспроизводится через `slice.sh`.

## Как воспроизвести (и проблемы CLI)

Системные профили Orca 2.5.3 упакованы в бинарные `.opc` (в `~/Library/Application Support/OrcaSlicer/system/`), JSON в бандле нет. Что сработало:

1. Скопировать `system/` в отдельный datadir (чтобы не трогать конфиг пользователя).
2. Положить стабы пользовательских пресетов с `"from": "User"` и `"inherits": "<системное имя>"` в `<datadir>/user/default/{machine,process,filament}/` и передать их пути в `--load-settings` / `--load-filaments` вместе с `--datadir <datadir>`. Тогда Orca разворачивает наследование сама.

Подводные камни:
- Стаб с `inherits` **вне** `<datadir>/user/...` даёт `can not resolve preset ...: Preset was not found in the loaded bundle`. Стаб `"from": "system"` с одним именем молча подставляет дефолты (слой 0.2, PLA, стол 200×200). Это опасно: нарезка проходит, но не тем профилем.
- Переопределения передаются через **дефисы**: `--enable-support=1`, а не `--enable_support=1` (с подчёркиванием `setup params error`).
- Нужен `--curr-bed-type="Textured PEI Plate"`. Без него: `Cool Plate does not support filament 1`.
- `--export-3mf` с путём, содержащим каталог, падает (`Unable to open the file out/x//abs/path...`): имя склеивается с `--outputdir`. Нужен абсолютный `--outputdir` и голое имя файла.
- G-code с `--outputdir` пишется и как `plate_1.gcode`, извлекать его из `.gcode.3mf` не нужно.

```bash
O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer
$O --datadir "$PWD/dd" --load-settings "dd/user/default/machine/X2D sim.json;dd/user/default/process/proc sim.json" \
  --load-filaments "dd/user/default/filament/fil sim.json" --enable-support=1 --support-threshold-angle=45 \
  --brim-type=outer_only --brim-width=5 --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" [--zaa-enabled=1] \
  --slice 0 --export-statistics --outputdir "$PWD/out/upright" --export-3mf upright.gcode.3mf upright.stl
python3 -I scripts/gcode_center.py out/upright/plate_1.gcode          # -> --center
python3 -I scripts/gcode_surface_view.py --gcode out/upright/plate_1.gcode --mesh upright.stl --user-mesh top.stl --up y \
  --center 96.67,127.87 --layer-h 0.16 --roi 0,60,60,133 --out upright-thumb.png
python3 -I scripts/surface_deviation.py --gcode out/upright/plate_1.gcode --mesh upright.stl --user-mesh top.stl --up y --center 96.67,127.87
```

Ограничения: те же, что в Prusa-прогоне (отбор лицевых траекторий по расстоянию; шрамы поддержек и коробление не моделируются). Метрика отклонения — прокси по осевой линии траектории, а не профилометрия. `nozzle_type` в профиле `undefine`: под ABS-GF на реальной печати нужно закалённое сопло. На нарезку это не влияет.
