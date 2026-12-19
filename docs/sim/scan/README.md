# Прогон `dactyl_risk_scan.py` на трёх корпусах (2026-12-07)

Модели (STL не в репозитории, держать вне репо, запускать с `-I`):
- `dm45`, `dm56`: Dactyl-ManuForm tshort `things/right-4x5.stl`, `right-5x6.stl` (raw.githubusercontent.com/tshort/dactyl-keyboard/master/things/). Взята самая большая оболочка, меш **не замкнут** (OpenSCAD) — метрики острых кромок и тонких мест завышены складками (`fold_defect_length_mm` в json).
- `cyg`: `experiments/exp001/thumb_piece_upright.stl` (кусок Cygnus v1.0, замкнутый).

Профиль расчёта: h 0.16, 4 стенки, сопло 0.4, w_ext 0.42 / w_in 0.45, поддержка с 64° от вертикали, видимость с рабочего места (лучи с 15–90° над столом).

```bash
python3 -I scripts/validate_risk_scan.py   # ALL PASS обязательно
O="--orient upright:0,0,0 --orient flipped:180,0,0 --orient sideXp:90,0,0 --orient sideXm:-90,0,0 --orient sideYp:0,90,0 --orient sideYm:0,-90,0 --orient tiltX45:45,0,0 --orient tiltXm45:-45,0,0"
python3 -I scripts/dactyl_risk_scan.py right-4x5_body.stl --up z $O --out docs/sim/scan/dm45 --png
python3 -I scripts/dactyl_risk_scan.py right-4x5_body.stl --up z --orient best71@-0.668,-0.672,0.326 --orient best75@-0.517,-0.815,0.262 --out docs/sim/scan/dm45 --png
python3 -I scripts/dactyl_risk_scan.py experiments/exp001/thumb_piece_upright.stl --up z --orient upright:0,0,0 \
  --orient diag45@0.54,0.45,0.71 --orient diag55@-0.41,-0.71,0.57 --orient flipped:180,0,0 --out docs/sim/scan/cyg --png
python3 -I scripts/orientation_analysis.py right-4x5_body.stl --up z --search 400 --top 5 --overhang 64   # search_*.txt
```
`*_body.stl` = самая большая связная оболочка исходного STL после `merge_vertices` + `fix_normals`.
CSV с каждым флагом (`NAME_flags.csv`) не коммитятся (несколько МБ), воспроизводятся командой выше.
Сводная таблица и интерпретация — `docs/research/12-playbook.md` §3.
