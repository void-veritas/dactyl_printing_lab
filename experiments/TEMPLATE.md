# RUN-XXX — <короткое название эксперимента>

> Скопируйте этот файл в `experiments/RUN-XXX/README.md`, фото кладите в `experiments/RUN-XXX/photos/`.
> После печати и оценки добавьте одну строку в `experiments/log.csv` (те же поля).
> Протокол и метрики: `docs/research/05-metrology-qa.md`.

## 1. Цель и гипотеза
- **Вопрос:** (например: уменьшает ли `top_surface_pattern = monotonic` → `concentric` диагональные линии на склонах 5–15°?)
- **Гипотеза / ожидаемый эффект:**
- **Что меняем (ОДИН фактор, если это screening):**
- **Контроль (baseline run_id):** RUN-___ (тот же коупон, «золотой» профиль, печатается в каждой партии)

## 2. Объект
| Поле | Значение |
|---|---|
| Object (coupon / part) | slope_ladder / dome / skin_slope6 / mx_plate / … / case_left |
| STL file + sha256 (12) | `sha256sum file.stl \| cut -c1-12` |
| Mesh resolution (coupon `--res`, или настройки экспорта CAD) | |
| Положение на столе (X,Y, мм) и ориентация | |
| Сколько копий / какие per-object overrides | |

## 3. Слайсер и профиль
| Поле | Значение |
|---|---|
| Slicer + version | Bambu Studio __ / OrcaSlicer __ |
| Printer firmware | |
| Profile name (process / filament / printer) | |
| **profile_hash** | `python scripts/qa/profile_hash.py RUN-XXX.3mf` |
| **settings_delta vs baseline** | `python scripts/qa/profile_hash.py RUN-XXX.3mf --baseline BASE.3mf --delta-only` |
| layer height / variable layer height (adaptive? smooth?) | |
| wall loops / top shell layers / top line width | |
| top surface pattern / ironing (type, flow, spacing, speed) | |
| outer wall speed / top surface speed | |
| nozzle Ø / nozzle temp / bed temp / plate / glue | |
| flow ratio / pressure advance (откуда: калибровка какого дня) | |

## 4. Материал и среда
| Поле | Значение |
|---|---|
| Filament product / lot / spool id | Bambu ABS-GF Black, lot ____ |
| Сушка: температура × часы, дата | (TDS: 80 °C × 8 h) |
| RH в хранении / AMS (гигрометр) | (TDS: < 20 % RH) |
| Chamber temp (старт / середина / конец) | |
| Chamber heating / дверь / крышка | |
| Aux / chamber fan, % | |
| Комната: T, RH | |

## 5. Печать
- Время печати, ход, аномалии (стук, клоги, обрывы, «спагетти»):
- Снятие со стола: остывание до __ °C, легко/тяжело, видимый warp сразу:

## 6. Фото (raking-light protocol)
| Поле | Значение |
|---|---|
| Photo session id | PS-YYYYMMDD-NN |
| Камера / объектив (1x / 2x / 3x), RAW/JPEG, HDR выкл? | |
| ISO / выдержка / WB (зафиксированы) | |
| Light modes | R(az 0/90/180/270, el 15°), S (soft specular), D (diffuse) |
| Референс в кадре | linear ruler + golden reference coupon + grey card |
| Файлы | `RUN-XXX_<object>_<mode>_az<deg>_el<deg>_<n>.jpg` |

## 7. Метрики изображения (`scripts/qa/line_visibility.py`)
| ROI / зона | light | band_rms_pct | periodic_rms_pct | periodicity | peak_period_mm | line_angle | score_ratio |
|---|---|---|---|---|---|---|---|
| ladder 5° | R az90 | | | | | | |
| ladder 10° | R az90 | | | | | | |
| dome ring zone | R az90 | | | | | | |

Повторяемость: тот же коупон, 3 переустановки → CV = ___ %.

## 8. Субъективная оценка (blind)
| Наблюдатель | Код образца | Балл 1–5 (рубрика) | Комментарий |
|---|---|---|---|
| | | | |

A/B (2AFC): пары, победы, ничьи:

## 9. Размеры и геометрия
| Проверка | Результат |
|---|---|
| MX fit: min cutout с уверенным «щелчком» / без люфта | 13.9 / 14.0 … |
| Choc fit | |
| Calipers: cutout X/Y (верх / низ пластины) | |
| warp_bar: длина → shrink X %, ширина → shrink Y % | |
| Flatness на стекле: max щуп / число листов бумаги | |
| warp_tray: подъём углов (4 угла) | |

## 10. Вывод и решение
- **Результат:** (лучше / хуже / без разницы vs baseline; превышает ли разница 2×SD повторяемости?)
- **Решение:** adopt / reject / repeat / refine
- **Следующий шаг:**
