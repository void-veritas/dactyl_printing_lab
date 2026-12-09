# Нарезка эталона в OrcaSlicer: ref / K1 / K2 на A1 mini и X2D (2026-12-07)

Нарезано на Маке Егора, **OrcaSlicer 2.5.3** (macOS CLI, `/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer`).
Ничего не печаталось. Настройки GUI и пользовательские профили Orca не трогались: всё шло через копию datadir (`work/dd`, скопирована из `~/claude_projects/dactyl_sim/profiles/dd`) и стабы пресетов в ней.

## Итог

Время = полное время Orca (`--export-statistics`, с подготовкой). Граммы: деталь + поддержки. «1-й слой, мм³» = объём модели (без поддержек, брима и скирта) в первом слое: 0 значит, что деталь целиком стоит на поддержках.

| Вариант | Принтер / филамент | Источник | on_build_plate_only | Время | Всего, г | Деталь, г | Поддержки, г | Слоёв | 1-й слой, мм³ | Предупреждения |
|---|---|---|---|---|---|---|---|---|---|---|
| **a1_ref** | A1 mini / PLA Matte | .3mf, пластина 19, как печаталось | 1 | 10 ч 54 мин | 115.3 | 70.3 | **45.0** | 2351 | 65.5 | нет |
| **a1_k1** | A1 mini / PLA Matte | .3mf, пластина 19 | **0** | 11 ч 21 мин | 118.8 | 70.3 | **48.5** | 2408 | 65.5 | нет |
| **a1_k2** | A1 mini / PLA Matte | `stl/k2_print.stl` | 0 | 8 ч 45 мин | 87.6 | 69.3 | **18.3** | 1705 | 0 | нет |
| a1_k2_paint | A1 mini / PLA Matte | .3mf, пластина 19, деталь повёрнута в K2 (с покраской) | 0 | 9 ч 17 мин | 93.3 | 69.3 | 24.0 | 1727 | 0 | нет |
| a1_ref_stl | A1 mini / PLA Matte | `stl/ref_print.stl` (контроль STL-пути) | 1 | 10 ч 35 мин | 110.5 | 70.3 | 40.3 | 2338 | 65.5 | нет |
| **x2d_ref** | X2D 0.4 / ABS-GF | `stl/ref_print.stl` (сдвиг XY, см. ниже) | 1 | 9 ч 41 мин | 89.7 | 56.0 | **33.7** | 2338 | 61.4 | нет |
| **x2d_k1** | X2D 0.4 / ABS-GF | `stl/ref_print.stl` (сдвиг XY) | 0 | 10 ч 02 мин | 91.9 | 56.0 | **35.9** | 2395 | 61.4 | нет |
| **x2d_k2** | X2D 0.4 / ABS-GF | `stl/k2_print.stl` | 0 | 8 ч 13 мин | 70.1 | 55.6 | **14.6** | 1705 | 0 | нет |

«Предупреждения: нет» значит: все прогоны (кроме самого первого a1_ref, для него отдельный прогон с `--strict` дал то же самое) шли с `--strict` и вышли с кодом 0. В CLI Orca не сообщила ни о плавающих областях, ни о других некритичных предупреждениях. О «потерянных ветках» tree support Orca в CLI не сообщает вообще: это надо смотреть по G-code.

## Кромка

Разбор обведённой кромки по G-code: [`edge/EDGE.md`](edge/EDGE.md). Коротко: наклон кромки 31–59°, в среднем 45°, а порог поддержек 31°. Поэтому Orca не ставит под неё авто-поддержки вообще (покрытие 8 % в ref, 12 % в K1, только там, где нарисованы усилители). При пороге 50° покрытие 62–71 %.

## Что важно знать

1. **В .3mf на этой детали нарисованы усилители поддержек.** У объекта пластины 19 (`3D/Objects/object_20.model`) 253 треугольника с `paint_supports` (код `4` = enforcer, блокировщиков нет). В STL этой покраски нет. Поэтому `a1_ref_stl` даёт на 4.7 г меньше поддержек, чем `a1_ref` (40.3 против 45.0), при идентичной детали (70.3 г, совпадение настроек проверено диффом конфигов). **Все STL-варианты (a1_k2, все x2d_*) нарезаны без этих усилителей.** Чтобы K2 можно было честно сравнить с ref, сделан `a1_k2_paint`: копия .3mf, в которой у пластины 19 изменена только матрица размещения детали (поворот ref → K2, найден по совпадению вершин, ошибка < 1e-4 мм). Покраска сохраняется. Экспорт этой копии в STL совпадает с `k2_print.stl` с точностью до сдвига (3e-5 мм). Сама копия .3mf в репо не кладётся (это весь проект пользователя, 10 МБ); её собирает `tools/mk_k2_3mf.py`.
2. **K1** (разрешить поддержки не только от стола) добавляет всего +3.5 г (A1) и +2.2 г (X2D) поддержек и около 20–30 мин. То есть Orca находит лишь немного новых опор от самой детали. Достают ли они до внутреннего бортика верхнего ряда, надо смотреть по G-code этих двух прогонов.
3. **K2** снижает поддержки в 2–2.4 раза (45 → 19–24 г на A1) и экономит около 1.5–2 ч. Деталь в K2 не касается стола ни одним слоем модели (1-й слой модели = 0 мм³), она целиком стоит на tree-поддержках. Orca не потребовала рафт и не выдала предупреждений, поэтому **рафт не добавлялся** (`raft_layers=0`). Для реальной печати это риск по устойчивости: стоит подумать о рафте 2 слоя или о brim на поддержках.
4. Ориентация всех вариантов сохранена. Авто-ориентация выключена (`--orient 0`). Для .3mf авто-раскладка выключена (`--arrange 0`). Для STL раскладка была включена (`--arrange 1`, вращения выключены по умолчанию; для A1 mini ещё `--align-to-y-axis=0`, иначе Orca у i3-принтера поворачивает деталь вокруг Z: так было в первом прогоне a1_k2, он перенарезан), только чтобы деталь легла внутрь стола. Это сдвиг по XY, без поворота: размеры внешней стенки совпадают с .3mf-прогоном. Где лежала деталь, записано в `<variant>/gcode_summary.txt` (min/max X, Y внешней стенки и всех экструзий).

## Отклонения и сбои

- **.3mf сохранён в Bambu Studio 2.7.1**, CLI Orca 2.5.3 его без флага не берёт (`File Version 2.7.1.62 not supported`). Нужен `--allow-newer-file`. Одно предупреждение при загрузке: `ensure_vertical_shell_thickness = enabled` → Orca заменила на `ensure_all`.
- **Orca 2.5.3 падает (SIGBUS) в `TreeSupport::drop_nodes()`** (memmove за границу, crash-report `OrcaSlicer-2026-12-07-2058*.ips`) на `ref_print.stl` с `on_build_plate_only=1`. Падение воспроизводимо и зависит от положения детали на столе. На A1 оно было при `--arrange 0` (деталь в углу, 0,0), с `--arrange 1` прошло. На X2D падало и с `--arrange 1`, и в точках (100,60), (110,70); `ulimit -s` не помогает. Обход: `tools/shift_stl.py` сдвигает STL на (+90, +65) мм по XY без поворота, нарезка с `--arrange 0`. Так нарезаны **x2d_ref и x2d_k1** (одно и то же положение, чтобы их можно было сравнить). Попытка `--rotate 180` отброшена: в ней от детали оставалось 25 г из 56 (обрезка), результат неверный.
- **Ускорения A1 mini.** В .3mf у машины `machine_max_acceleration_x/y = 20000`, `travel = 9000`, в системном профиле Orca 6000. Из стаба машины они не применились, поэтому переданы через CLI (`--machine-max-acceleration-x=20000,20000` и т. д.). Остаток различия в конфиге между .3mf и STL-путём A1: цвет филамента, filament_ids, flush-параметры, положение wipe tower (prime tower выключен). На нарезку это не влияет.
- **X2D-процесс.** Это `0.16mm Standard @BBL X2D` с теми же переопределениями процесса, что в .3mf: все 23 ключа из `different_settings_to_system` (слой 0.12, первый слой 0.15, 3 стенки, скорости стенок и нависаний, top 4, zig-zag, tree slim, порог 31°, top_z 0.15, 4 интерфейсных слоя, skirt 1 и т. д.). Плюс явно `wall_generator=classic`, `detect_thin_wall=0`, `support_type=tree(auto)`, `ensure_vertical_shell_thickness=ensure_all`, `brim_type=auto_brim`, `sparse_infill_density=15%`, `seam_position=aligned`. Машина и филамент: стабы `X2D sim` / `fil sim` (Bambu ABS-GF @BBL X2D). Брим 5 мм из прошлых X2D-прогонов не включался: здесь auto_brim, как в .3mf.
- Во всех прогонах `--enable-arc-fitting=0` (в .3mf было 1), `--curr-bed-type="Textured PEI Plate"`.

## Файлы

- `<variant>/<variant>.gcode.gz`: plain G-code (gzip -9).
- `<variant>/<variant>.statistics.json`: статистика Orca (время, граммы, разбивка по фичам и по слоям).
- `<variant>/<variant>.config.txt`: полный блок конфигурации из G-code, по нему можно проверить любой параметр.
- `<variant>/gcode_summary.txt`: время и граммы из шапки, bbox внешней стенки и всех экструзий.
- `<variant>/cli.log`: вывод CLI.
- `summary.json`: сводка всех вариантов (то же, что таблица, плюс ключевые параметры из конфига).
- `profiles/`: стабы пресетов (кладутся в `<datadir>/user/default/{machine,process,filament}/`).
- `tools/`: `s3mf.sh` (нарезка пластины 19 из .3mf), `smesh.sh` / `smesh0.sh` (STL с `--arrange 1` / `0`), `mk_k2_3mf.py` (поворот детали пластины 19 в K2 внутри копии .3mf), `kab.py` (поворот ref → K2 по Кабшу), `R_ref_k2.txt` (матрица 3×4), `shift_stl.py`, `bbox.py`, `summarize.py`.

## Команды

Рабочая папка: `~/Documents/dactyl_lab/work`. `O=/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer`, `U=dd/user/default`, `ST=../repo/experiments/ref-egor/stl`, `3MF="Cygnus+Case+for+weekin+2.4g.3mf"` (файл пользователя, в репо его нет).

```bash
# .3mf (встроенные настройки проекта: Bambu Lab A1 mini 0.4 nozzle / "0.20mm Standard @BBL A1M" с правками / Bambu PLA Matte @BBL A1M)
$O --datadir $PWD/dd --allow-newer-file --arrange 0 --orient 0 --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" [--strict] \
   [--support-on-build-plate-only=0] --debug 3 --logfile out/<n>/orca.log --slice 19 --export-statistics --outputdir $PWD/out/<n> <3MF>
#   a1_ref:      без переопределения
#   a1_k1:       --support-on-build-plate-only=0
#   a1_k2_paint: то же, что a1_k1, но на k2_plate19.3mf (собран mk_k2_3mf.py)

# STL, A1 mini
$O --datadir $PWD/dd --load-settings "$U/machine/A1M sim.json;$U/process/A1M proc ref.json" --load-filaments "$U/filament/A1M PLA Matte sim.json" \
   --arrange 1 --orient 0 --machine-max-acceleration-x=20000,20000 --machine-max-acceleration-y=20000,20000 --machine-max-acceleration-travel=9000,9000 \
   --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" --strict [--support-on-build-plate-only=0] \
   --slice 0 --export-statistics --outputdir $PWD/out/<n> <mesh>
#   a1_ref_stl: $ST/ref_print.stl
#   a1_k2:      $ST/k2_print.stl, --support-on-build-plate-only=0 --align-to-y-axis=0

# STL, X2D
$O --datadir $PWD/dd --load-settings "$U/machine/X2D sim.json;$U/process/X2D proc ref.json" --load-filaments "$U/filament/fil sim.json" \
   --arrange <0|1> --orient 0 --enable-arc-fitting=0 --curr-bed-type="Textured PEI Plate" --strict [--support-on-build-plate-only=0] \
   --slice 0 --export-statistics --outputdir $PWD/out/<n> <mesh>
#   x2d_ref: python3 tools/shift_stl.py $ST/ref_print.stl meshes/ref_shift_90_65.stl 90 65; --arrange 0, mesh = meshes/ref_shift_90_65.stl
#   x2d_k1:  то же, --support-on-build-plate-only=0
#   x2d_k2:  --arrange 1, $ST/k2_print.stl, --support-on-build-plate-only=0
```

Профили (системные, Orca 2.5.3, из `BBL.opc`): `Bambu Lab A1 mini 0.4 nozzle`, `0.20mm Standard @BBL A1M`, `Bambu PLA Matte @BBL A1M`, `Bambu Lab X2D 0.4 nozzle`, `0.16mm Standard @BBL X2D`, `Bambu ABS-GF @BBL X2D`.
