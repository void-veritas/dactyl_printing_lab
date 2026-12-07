# Симуляция ориентаций Cygnus 3x5 top (2026-12-07)

Без печати: геометрия + реальная нарезка PrusaSlicer 2.7.2 CLI (близкий родственник Bambu Studio/Orca по алгоритмам периметров и top-skin).
Профиль для всех трёх: слой 0.16, сопло 0.4, 4 периметра, 5 top-слоёв, monotonic top, авто-поддержки 45°, brim 5 мм. Это не профиль X2D/ABS-GF: время печати и расход не показательны, показательна только структура поверхности.

| Ориентация | Пологие (1–30°) от всей площади | Top/solid skin на лицевой поверхности (по G-code) | Площадь под поддержки |
|---|---|---|---|
| upright (как у автора) | 13.6 % | 4.3 м траекторий | 102 см² |
| diag45 | 0.0 % | 0.5 м (тонкая полоска на гребне thumb cluster) | 58 см² |
| diag55 | 0.8 % | 0.05 м | 56 см² |

- `maps.png` — карта ширины ступеньки t = h/tan φ для каждой ориентации (вид как на столе).
- `*-surface.png`, `*-thumb.png` — какие траектории образуют видимую верхнюю поверхность, вид сверху; серое — внешние стенки (чередование оттенков = слои), красное — top/solid skin.

Ограничения: отбор «лицевых» траекторий по близости к поверхности (0.45 мм), поэтому на наклонных ориентациях видны пятна из соседних периметров — это артефакт визуализации, не дефект. Шрамы от поддержек и коробление высокой детали здесь не моделируются.

Повторить:
```bash
python3 -I scripts/orient_mesh.py top.stl --up y --build=0.54,0.45,0.71 --out diag45.stl
xvfb-run -a prusa-slicer --export-gcode --layer-height 0.16 --nozzle-diameter 0.4 --perimeters 4 --top-solid-layers 5 \
  --top-fill-pattern monotonic --support-material --support-material-auto --support-material-threshold 45 --brim-width 5 \
  --bed-shape 0x0,256x0,256x256,0x256 --center 128,128 --output diag45.gcode diag45.stl
python3 -I scripts/gcode_surface_view.py --gcode diag45.gcode --mesh diag45.stl --user-mesh top.stl --up y --out diag45-thumb.png --roi 0,60,60,133
python3 -I scripts/render_orientation_maps.py top.stl --up y --out maps.png --orient upright@0,0,1 --orient diag45@0.54,0.45,0.71 --orient diag55@-0.41,-0.71,0.57
```

Повтор в настоящем OrcaSlicer 2.5.3 с профилями X2D + Bambu ABS-GF и тест ZAA: [`orca/README.md`](orca/README.md).
