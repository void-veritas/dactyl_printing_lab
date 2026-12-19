# dactyl_printing_lab

Исследование и отладка FDM-печати вогнутых эргономичных клавиатур (dactyl-типа) с профессиональным качеством поверхности «прямо с принтера»: без ацетона и с минимальной постобработкой.

- Принтер: Bambu Lab X2D
- Материал: Bambu ABS-GF, чёрный
- Тестовая модель: [Cygnus v1.0](https://github.com/juhakaup/keyboards/tree/main/Cygnus%20v1.0) (Juha Kauppinen, CERN-OHL-P v2)
- Главная проблема: кольца-горизонтали и диагональная штриховка top skin на пологих поверхностях вокруг thumb cluster (`assets/problem-thumb-cluster.png`, фото автора Cygnus)

## С чего начать

1. [`docs/00-synthesis.md`](docs/00-synthesis.md) — выводы, рычаги по влиянию, пробелы, план первого эксперимента.
2. [`docs/roles/`](docs/roles/README.md) — роли и правила.
3. `docs/research/01..05` — полные отчёты ролей с источниками.
4. Фаза 2 (общий метод для любых dactyl): [`docs/research/12-playbook.md`](docs/research/12-playbook.md) — плейбук; `10-deposition-physics.md` — физика послойной укладки и что делает слайсер; `11-community-practice.md` — как печатают dactyl сообщество и продавцы; ревью и решение завлаба — `docs/reviews/10..13`.

## Структура

```
assets/                     фото и референсы
docs/00-synthesis.md        синтез координатора
docs/roles/                 описание ролей
docs/research/              отчёты ролей (фаза 1)
experiments/                шаблон отчёта и общий журнал log.csv
scripts/orientation_analysis.py   анализ уклонов/видимости меша и поиск ориентации
scripts/coupons/            генератор тестовых купонов (STL)
scripts/qa/                 метрика видимости линий по фото, хэш профиля слайсера
```

## Скрипты

```bash
pip install -r requirements.txt

# тестовые купоны
python scripts/coupons/generate_coupons.py --list
python scripts/coupons/generate_coupons.py --out out/coupons

# анализ ориентации (STL Cygnus экспортирован с осью Y вверх)
python -I scripts/orientation_analysis.py path/to/cygnus_top.stl --up y --search 600 --top 10

# риски печати любого корпуса в заданных ориентациях (сначала валидация!)
python -I scripts/validate_risk_scan.py
python -I scripts/dactyl_risk_scan.py case.stl --up z --orient upright:0,0,0 --orient side@1,0,0 --out out/scan --png

# видимость линий на фото купона
python scripts/qa/line_visibility.py --selftest
```

Скачанные чужие модели держите в отдельной папке вне репозитория и запускайте Python с `-I`.
