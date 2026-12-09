# 11. Как на самом деле печатают корпуса семейства Dactyl: практика сообщества и коммерческих мастерских

**Роли:** инженер по геометрии и ориентации, инженер-механик
**Дата сбора:** 2026-12-07
**Уровни доказательности:**
- **[A]** документация автора или продавца;
- **[M]** много независимых сообщений;
- **[S]** одно сообщение или один билд-лог;
- **[R]** собственный вывод (чтение исходного кода, анализ фото, инженерная логика).

**Ограничения сбора.** Reddit (r/ErgoMechKeyboards, r/olkb) напрямую недоступен из среды: прокси отвечал 403. Часть веток прочитана через зеркала Lemmy и libreddit. Discord (Cosmos, BastardKB) недоступен. Страницы Printables и MakerWorld с профилями печати часто отдавали пустую страницу или ошибку. Поэтому раздел «комментарии и makes» выборочный. YouTube-описания отдельно не просматривались. Всё, что не подтверждено источником, помечено **[R]**.

---

## 1. Сводка по источникам

### 1.1 Bastard Keyboards (Skeletyl, Scylla, Charybdis, TBK Mini): производитель, который печатает и продаёт

**Текущая версия документации** — [docs.bastardkb.com/help/dactyl_print.html](https://docs.bastardkb.com/help/dactyl_print.html) **[A]**.

- **Ориентация.** «Print every case in the orientation it will be used» — каждый корпус печатают так, как он стоит на столе, то есть на нижней кромке.
- **Материал и температура.** Рекомендуют PLA, лучше с узором или блёстками: Prusament Galaxy, Fillamentum Extrafill. Температура 195–210 °C. Обоснование: «ниже температура — более матовая поверхность».
- **Prusa.**
  - Профиль 0.15 mm STRUCTURAL.
  - Поддержки «on build plate only».
  - Тип поддержки **grid** с пометкой «(important!)».
- **Bambu A1 mini.**
  - Слой 0.15 мм, 4 периметра (wall loops), заполнение 30 %, без кайма (brim).
  - Поддержки: grid, threshold 50°, 5 интерфейсных слоёв сверху с шагом 0.2, XY-зазор 1 мм, top/bottom Z 0.17 мм.
  - Скорость внешней стенки 25 мм/с, нависаний 25–30 мм/с, ускорение 2000.
  - Обдув выключен на первом слое.
- **Адгезия и коробление.** Если деталь отрывается: кайма 5–6 мм, клей, выключенный обдув первого слоя. Предупреждение: коробление проявится при сборке и помешает посадке пластины и тентов.
- **Перед печатью** советуют напечатать тесты на отделение поддержек, качество поверхности и адгезию.

**Старая редакция тех же документов** — [коммит-зеркало](https://github.imc.re/Bastardkb/bastardkb.github.io/commit/0678112eca3d9951b3eb7617990fa5539255d6d1), [архивная копия](https://bstiq.github.io/bstiqbstkbd.github.io/help/dactyl_print.html) **[A]**.

- **Слой.** 0.15 мм. Ниже, по словам авторов, видимого выигрыша нет, а время печати растёт.
- **Сопло.** **0.4 мм предпочтительнее 0.6**: крупное сопло оставляет заметные линии «на плоских кривых» корпуса.
- **Общие параметры поддержек.**
  - XY-отступ 75 %, Z-зазор 0.1–0.25 мм.
  - Интерфейс 3–4 слоя с шагом 0.2 мм. При хорошем обдуве интерфейс можно уменьшить до 0–1 слоя.
  - Обдув 100 %.
- **Тип поддержек по моделям** (позже его заменили на единый «grid»):
  - Scylla и Charybdis — **tree/organic**;
  - Skeletyl и Charybdis Nano — **rectilinear с шагом 2–3 мм**.

**Как печатает сам продавец.** Scylla напечатана слоем 0.15 мм соплом 0.4 мм из Prusament Galaxy Black на Prusa MK3S/MK3S+ ([kbd.news, Scylla](https://kbd.news/Scylla-a-modern-Dactyl-Manuform-570.html)) **[A/S]**. Там же автор пишет, что чистую геометрию трудно получить в коде DactyLab/Dacman и гораздо проще в CAD.

**Страница Skeletyl на Printables** ([744408](https://www.printables.com/model/744408-skeletyl-ergonomic-keyboard)) **[A]**:
- PLA (Prusament, Fillamentum), слой 0.15, профиль 0.15 Quality на MK3S;
- «bottom facing the build plate», то есть дном вниз;
- поддержки grid или tree.

**Корпус и комплект.** Корпус монолитный: одна деталь на половину плюс отдельная нижняя пластина и адаптеры ([README Charybdis](https://github.com/Bastardkb/Charybdis), [README Skeletyl](https://github.com/Bastardkb/Skeletyl)) **[A]**. Продаётся также полный комплект с корпусом и комплект без корпуса — «If you want to print the case yourself».

### 1.2 Dactyl (adereth)

- Оригинал печатался на **SLS**. Автор: печать «takes a lot of supports and a lot of time» ([3dprint.com](https://3dprint.com/120299/3d-printed-dactyl-keyboard/)) **[S]**.
- В ветке geekhack спрашивали, почему у adereth нейлон; ответа нет ([geekhack, стр. 50](https://geekhack.org/index.php?topic=88576.50)).
- Корпус оригинала состоит из **4 деталей**: верх и низ на каждую половину ([impaktor](https://impaktor.gitlab.io/dactyl-build.html)) **[S]**.

**Билд Кристины Панос** на TAZ 6, слой 0.25 мм ([Hackaday](https://hackaday.com/2020/06/18/inputs-of-interest-curves-are-the-key-to-my-type)) **[S]**:
- «All four pieces were printed upright» — все четыре детали печатались стоя;
- около 11.5 ч на деталь и около **90 мин на удаление поддержек** с каждой;
- **дефект верхнего угла:** деталь заканчивается вершиной угла 90°, и на последних 15–20 слоях пластик натекал, получалась «каша». Панос снимала нить зубочисткой. Комментаторы советовали печатать рядом «жертвенную» башню или включить Draft Shield в Cura;
- предложение печатать вверх ногами она отклонила: тогда внутренние поверхности нижних деталей пришлось бы часами дорабатывать;
- в логе проекта ([hackaday.io 171793/177938](https://hackaday.io/project/171793/log/177938)) обсуждали переворот ради экономии поддержек. Удаление поддержек так утомило руку, что правую деталь она не дочистила;
- детали не помещались на стол Lulzbot Mini ([проект](https://hackaday.io/project/171793)).

### 1.3 Dactyl-ManuForm (tshort, ibnuda, carbonfet, abstracthat/joshreve)

**README tshort и его форков** ([ibnuda](https://raw.githubusercontent.com/ibnuda/dactyl-keyboard/master/README.md), [FSund](https://github.com/FSund/dactyl-manuform-keyboard)) **[A]**:
- «This model can be tricky to print. It's wide…»;
- **коробление кромок** PLA на Makerbot, вплоть до ложного срабатывания датчика застревания;
- после коробления деформировался держатель RJ-9;
- «at Shapeways or other professional shops I would not expect such problems».

**Ветка tshort на geekhack** ([стр. 0](https://geekhack.org/index.php?topic=88576.0)) **[S]**:
- «A printing guru at the Makerspace suggested trying an upside down print» — совет печатать вверх ногами;
- «Even on my good prints, the warping at corners shows up»;
- jmg123 из-за размера заказывал печать в 3DHubs, затем шлифовал и покрывал грунтом-наполнителем (filler primer). Смола (UV resin) как выравниватель всё равно потребовала шлифовки;
- ak66666 вырезал держатель Teensy и стойки под провода: они «почти удваивают время печати».

**Поддержки** ([стр. 50](https://geekhack.org/index.php?topic=88576.50)) **[S]**:
- kamegami: tree против grid — **109 г против 147 г**, минус около часа печати, «supports separated in one piece»;
- annirak на том же STL получил 210 г: оценки сильно зависят от слайсера.

**Артефакт веб-постов** ([стр. 150](https://geekhack.org/index.php?topic=88576.150)) **[S]**. Loligagger утолщал перемычки (web), чтобы внизу не торчали «квадраты» постов. Ещё одна проблема — колпачки верхнего ряда задевали корпус.

**impaktor**, Manuform из двух деталей, PETG, 3 периметра ([блог](https://impaktor.gitlab.io/dactyl-build.html)) **[S]**:
- первый оттиск стоял на столе так же, как на столе пользователя, и **сломался по слоям** при снятии поддержек — на крепеже кластера большого пальца;
- **повёрнутый на 90°** («thumb cluster's stress point… perpendicular to the print layers») оказался «significantly stronger»;
- шлифовка 120 → 240 → 400 → 1200; слои всё равно остались видны.

**Остальные билд-логи** **[S]**:
- [jfedor](https://blog.jfedor.org/2020/11/dactyl-manuform-build-log.html): Prusa MK3S, tree-поддержки из Cura, потому что поддержки PrusaSlicer было «practically impossible to remove»; около 20 ч на половину.
- [Track Beast](https://medium.com/@kincade/track-beast-build-log-a-trackball-dactyl-manuform-19eaa0880222):
  - PLA, слой 0.2, поддержки только от стола при нависании >65°, около 16 ч на половину;
  - шлифовка 220/320 → filler primer → 320/400/600 мокрая → грунт → 800 → краска → лак;
  - зерно 120 «больше вредит, чем помогает».
- [pzs.me](https://blog.pzs.me/posts/dactyl-manuform-log/): заказ белого PLA через Treatstock, слой 0.1. На плоских участках грубые линии. Тонкая шпаклёвка, мокрая шлифовка 200 → 800, грунт, металлик, лак. Вывод автора: в следующий раз не FDM, а MJF.
- [zhurik.com](https://zhurik.com/posts/dactyl/): модели «already oriented correctly for the slicer», поддержек много, слой 0.12 (можно 0.2–0.3). Шлифовка и покраска — опционально.
- [Nathan Friend](https://nathanfriend.com/2023/06/26/i-built-a-weird-keyboard), генератор ibnuda:
  - сопло 0.8, слой 0.32, Wood PLA, около 24 ч на половину;
  - **посадочные гнёзда клавиш получились тесными**, большинство пришлось шлифовать;
  - отверстия под термовставки по умолчанию малы, подобрано 4.5 мм.
- [klotzandrew](https://klotzandrew.com/blog/building-a-dactyl-keyboard-from-scratch/): Ender 3 Pro, Cura, PLA, около 16 ч на половину, «most of the material went to supports».
- [danialk](https://danialk.github.io/blog/2024/09/29/building-a-dactyl-manuform-mini-keyboard): Ender 3 Pro, OrcaSlicer, белый PLA, обычные поддержки, без покраски.
- [crunchyclouds (libreddit)](https://libreddit.winscloud.net/r/ErgoMechKeyboards/comments/p8bwo5/had_a_blast_building_this_first_dactyl):
  - PLA+ выбран, чтобы корпус не трескался при снятии поддержек и установке свитчей;
  - средняя часть «плавает», пока не дорастёт до поддержек, — её загибало и срывало соплом;
  - помогли добавленные тонкие опорные «коробки» от стола;
  - тяжёлая шлифовка и покраска.
- [MyMiniFactory 266314](https://www.myminifactory.com/object/266314), 7×5: много неудачных печатей, пока модель не **разрезали на 2 части** и не склеили. Отделка: грунт, автошпатлёвка, шлифовка, покраска.
- [kevin-nel/pico-dactyl](https://github.com/kevin-nel/pico-dactyl): прозрачный PLA, около 18 ч на половину. **Стойки винтов прорезали наружную стенку**, сетку чинили в Blender.
- [Thangs, ZackFreedman 5×6](https://thangs.com/prints/designer/ZackFreedman/3d-model/Dactyl-ManuForm%205x6%20Mechanical%20Keyboard-10466): у одного сборщика термовставки M3 не держались в отверстиях. Комментатор спрашивал, не быстрее ли печатать перевёрнутым и шлифовать верх; ответа нет.

**joshreve/abstracthat generator** ([README](https://github.com/joshreve/dactyl-keyboard)) **[A]**. Про печать почти ничего. Крепление OLED «may require some tweaks based on your printer (over vs under sized)». Стиль UNDERCUT может потребовать «little filing».

### 1.4 Tractyl / Trackswitch

**[Tractyl (noahprince22)](https://github.com/noahprince22/tractyl-manuform-keyboard/blob/master/README.md)** **[A]**:
- Ender 3 Pro, PLA;
- корпус — **tree-поддержки** («easier to remove, take up less space»);
- заполнение 100 % «for a better feel», 20 % для тестов;
- принцип: «strongest along x/y» — ножки тента и защёлки печатать боком, чтобы нагрузка шла вдоль слоёв.

**[trackswitch-manuform](https://github.com/rish987/trackswitch-manuform)** **[A]**:
- сопло 0.6, слой 0.28, tree-поддержки Cura;
- при «поддержках в воздухе» — Branch Diameter Angle 1°;
- **отдельный блокер поддержек** для вертикальных клавиш;
- кайма (brim) на пластинах;
- острые углы ориентировать так, чтобы они не печатались точкой, — иначе отрывы;
- корпус разделён на пластины под свитчи и стенки.

### 1.5 Cygnus (juhakaup)

**Официальный README** ([v1.0](https://raw.githubusercontent.com/juhakaup/keyboards/main/Cygnus%20v1.0/README.md)) **[A]**:
- на половину 4 детали: **верх корпуса, низ корпуса** и 2 кронштейна контроллера;
- слой 0.15 мм, 4 периметра; 0.2 тоже годится, «но слои будут заметнее»;
- «matte filament may result in smoother looking prints»;
- перед сборкой — шлифовка по месту.
- Ориентация в тексте не указана.

**Из анонса** ([kbd.news](https://kbd.news/Cygnus-1.0-2307.html)) **[A/S]**: стойки под вставки гнулись, автор собирался их утолщать; внизу были проблемы с зазором под платы.

**Профиль на MakerWorld** ([682096](https://makerworld.com/models/682096)) **[S]**:
- слой 0.2, 2 стенки, 15 %;
- верх корпуса ориентирован «to minimise supports», с оговоркой: «not the preferred method from the creator but it has worked well for me».
- Значит, у автора модели есть предпочтительная ориентация, отличная от «минимум поддержек». В доступных текстах её описания нет — **пробел**.

**Собственное наблюдение по фото** ([casetop.jpg](https://raw.githubusercontent.com/juhakaup/keyboards/main/Cygnus%20v1.0/img/casetop.jpg)) **[R]**: на пологой поверхности кластера большого пальца видна выраженная «топографическая» ступенчатость слоёв.

**Коммерческий продавец Cygnus** ([ada-bdl.pages.dev](https://ada-bdl.pages.dev/)) **[A, продавец]**: печать, затем шлифовка «until the layer lines are gone», filler primer, покраска, финишный слой. 369–399 €.

### 1.6 Cosmos (ryanis.cool)

**Документация** ([Getting Started](https://ryanis.cool/cosmos/docs/)) **[A]**:
- «at least 2 perimeters and 20-50% infill»;
- в PrusaSlicer — сравнить поддержки **snug** и **organic** и выбрать ту, что тратит меньше материала;
- **блокеры поддержек под башнями вставок** («These areas don't need supports & they'll be hard to remove»);
- вкладка Thickness: «Ideally all parts of the model should be at least 2 mm thick».

**Блог** ([Summer Hardware Release](https://ryanis.cool/cosmos/blog/the-summer-hardware-release/)) **[A]**:
- автор печатает одиночное гнездо «at an angle», чтобы проверить, как оно печатается с поддержками;
- в генераторе есть экспорт тестового гнезда;
- нижняя пластина по умолчанию 3 мм, автор предпочитает 2 мм.

**Сервис сборки** ([Assembly Service](https://cosmos-keyboards-piybfoyxx-ryans-projects-743832a1.vercel.app/docs/assembly-service)) **[A]**: сторонний сборщик предлагает FDM и смолу. Смола «выглядит глаже», FDM — «visibly DIY».

Ориентацию корпуса документация Cosmos **не регламентирует** — пробел.

### 1.7 Другие и смежные

- **Flow-MX36**, трекбол ([Lemmy](https://lemmy.nekusoul.de/post/6916/66642)) **[S]**:
  - tree-поддержки снимаются «in about 30 seconds as one giant blob», обычные — мучительно;
  - шов Z лучше увести назад;
  - 100 % заполнения дают «massive shell», 15 % достаточно.
- **Монолитный корпус Manuform** ([Lemmy](https://old.lemmy.world/comment/4961788), [дубль](https://discuss.tchncs.de/post/5525007/4448073)) **[S]**: автор печатал в **JLCPCB на SLS, затем на MJF**. «MJF… smoother surface finish and it can be dyed black», SLS дешевле. Некоторые части «a little thin for FDM».
- **Charybdis на SLA** (Formlabs Form 3, Clear v4) ([dosssman](https://dosssman.github.io/projects/2022-05-charybdis-build)) **[S]**:
  - ручная расстановка поддержек: автоматические оставляли следы по всей поверхности;
  - точка касания около 0.42;
  - мокрая шлифовка 800 → 2000 и прозрачный УФ-лак;
  - тепловая дозасветка вызвала пожелтение;
  - внутренние следы поддержек отполировать трудно.
- **Wylderbuilds**, продавец ([Lemmy](https://lemmy.nekusoul.de/post/84230)) **[A, продавец]**: «shimmer black PLA that always comes out remarkably well», корпуса доступны также в смоле.
- **Dactyl Lynx** ([hackaday](https://hackaday.io/project/176016-dactyl-lynx/log/236043-laptop-usage-and-hazards-of-cheap-pla)) **[S]**: половина из дешёвого хрупкого PLA треснула и разрушилась при падении, половина из Overture Matte PLA уцелела.
- **dactyl-ez2print** ([ramonimbao](https://github.com/ramonimbao/dactyl-ez2print)) **[A]**: переработка Dactyl «без поддержек» с фаской 0.4 мм против «слоновьей ноги» на нижней грани.
- **Dactyl Flatpacked** ([nickcoutsos](https://nickcoutsos.github.io/projects/dactyl-flatpacked)) **[A]**: отказ от объёмной печати в пользу лазерной резки, потому что принтер «didn't appear up to the task», а сервис дорог.
- **Glove80 для контраста** ([develop3d](https://develop3d.com/product-design/fits-like-a-glove80-designed-for-keyboard-comfort/)) **[A]**: сотни прототипов на Ultimaker 2, модульные колонки и панели кластера, серия — **литьё под давлением** в Шэньчжэне.
- **Dygma Defy:** данных о производстве найти не удалось — пробел.
- **JLC3DP** ([страница «keyboard»](https://jlc3dp.com/features/custom-3d-printed-keyboard)) **[A, сервис]**: нейлон и смолы 9600/8001; пример — SLA-корпус.
- **Замеры JLC3DP** ([green-keys.info](https://green-keys.info/en/types-of-3d-prints-that-can-be-ordered-from-jlc3dp-and-their-expansion-rates/)) **[S]**:
  - квадрат 14.1 мм выходит **13.8–14.1 мм** в зависимости от материала: SLA-смолы −0.2…−0.3, MJF PA12 0…−0.1;
  - у прозрачной 8001 пузыри и шероховатость.

---

## 2. (a) Ориентации, встреченные на практике

| Ориентация | Кто так делает | Плюсы (как сообщают) | Минусы (как сообщают) |
|---|---|---|---|
| **Стоя на нижней кромке** (как на столе) | BastardKB — официально; Skeletyl на Printables; Панос; большинство билд-логов, где ориентация видна или «as oriented» [A, M] | Кромка стенки — плоская опорная база. Лицевые поверхности колодца и кластера смотрят вверх и не касаются поддержек. Верхние гнёзда клавиш открыты | Масса поддержек внутри: 90 мин чистки на деталь, «most of the material went to supports». «Плавающая» середина колодца, пока не дорастёт до поддержек. Коробление широких кромок. Натёки на последних слоях в верхнем углу. Слои параллельны столу и рвутся по крепежу кластера большого пальца |
| **Вверх ногами** (лицом вниз) | Предлагалось tshort («printing guru»), Панос (комментатор), на Thangs. Реальных отчётов с результатом **не найдено** [S] | Меньше поддержек и времени: внутренняя полость открыта вверх | Лицевая вогнутая поверхность ложится на поддержки — следы видны. Внутренние поверхности требуют доработки. Отчётов о «чистом» результате нет |
| **Набок / поворот 90°** | impaktor — нижняя часть Manuform [S]; Tractyl — для мелких деталей (принцип «нагрузка вдоль XY») [A] | Прочность крепления кластера большого пальца — «significantly stronger» | Больше поддержек; высокий узкий отпечаток. Для монолитных корпусов не встречено |
| **Наклон «для минимума поддержек»** | Cygnus на MakerWorld («not the preferred method from the creator») [S]; Cosmos — тестовое гнездо «at an angle» [A] | Меньше поддержек | Расходится с предпочтением автора модели. Качество лицевой поверхности не описано |
| **Разделение на части** | Оригинальный Dactyl (верх и низ); Cygnus (верх и низ); MMF 7×5 (2 куска на клей); trackswitch (пластины и стенки) [A, S] | Каждая часть печатается в выгодной ориентации; меньше брака | Шов, клей или винты, точность сопряжения. У Cygnus стойки вставок гнулись |

---

## 3. (b) Консенсус и спорные практики

**Консенсус [M/A]:**

1. **Монолитный корпус печатают стоя на кромке, с поддержками только от стола.** Так делают BastardKB, большинство билд-логов и предориентированные STL.
2. **Слой 0.15 мм, сопло 0.4** — для «товарного» вида у BKB и Cygnus. При 0.2 мм видны слои. Крупные сопла 0.6–0.8 при слоях 0.28–0.32 используют ради скорости и принимают грубость.
3. **3–4 периметра.** BKB — 4, Cygnus — 4, impaktor — 3. Минимум у Cosmos — 2.
4. **PLA — материал по умолчанию.**
   - Качество филамента важно: дешёвый хрупкий PLA трескается.
   - Используют PLA+, PETG, Overture Matte.
   - Филамент с «блёстками» или матовый маскирует слои: Galaxy, shimmer, matte. Этот приём используют и BKB, и Wylderbuilds.
5. **Поддержки — главная боль.** Тип поддержки — главный рычаг:
   - tree/organic: −26 % материала по оценке kamegami, «снимаются одним куском»;
   - поддержки PrusaSlicer старого типа были «practically impossible to remove».
6. **Блокеры поддержек под башнями вставок** (Cosmos) и под вертикальными клавишами (trackswitch).
7. **Без шлифовки, грунта-наполнителя и покраски «профессионального» вида не получается.**

**Спорное:**

- **Tree против grid.**
  - BKB ушли от tree/rectilinear к **«grid (important!)»** с толстым интерфейсом: 5 слоёв, Z 0.17.
  - Сообщество (Tractyl, jfedor, kamegami, flow-MX36) хвалит tree.
  - Вероятная причина расхождения **[R]**: BKB важна поверхность под интерфейсом и воспроизводимость на ферме. Сообществу важнее лёгкость снятия.
- **Заполнение.**
  - 100 % «for feel» (Tractyl) против 15–30 % (BKB, flow-MX36) и 20–50 % (Cosmos).
  - Мнения полярны; данных о жёсткости нет.
- **Вверх ногами.** Неоднократно предлагается ради экономии, но ни одного документированного успешного FDM-корпуса в такой ориентации не найдено.
- **Разделять ли корпус.** Генераторы tshort, BKB и Cosmos выдают монолит. Cygnus и оригинальный Dactyl — разделённые. Сравнительных данных нет.

---

## 4. (c) Чем на самом деле получены «профессиональные» результаты

Честный итог:

- **Порошковые и смоляные процессы.**
  - Оригинальный adereth — SLS [S].
  - Монолитный Manuform — JLCPCB SLS/MJF, MJF ровнее и красится в чёрный [S].
  - Charybdis — SLA Form 3 с ручными поддержками и полировкой 800–2000 [S].
  - tshort ещё в 2017 г. ожидал, что у профессиональных сервисов проблем с короблением не будет [A].
  - Сборщик Cosmos прямо разделяет «гладкую смолу» и «DIY-вид FDM» [A].
- **FDM плюс полная покраска.**
  - Коммерческий Cygnus: шлифовка до исчезновения слоёв, filler primer, краска, лак [A, продавец].
  - Билды Track Beast, pzs, Tight-finishing ([kbd.news](https://kbd.news/Dactyl-Manuform-Tight-finishing-975.html)) идут по одной схеме:
    1. Шлифовка 80–220.
    2. Контрастный грунт, чтобы найти раковины.
    3. Шпаклёвка.
    4. 2K filler primer.
    5. Мокрая шлифовка 600–800.
    6. Краска и лак.
- **FDM «как есть», но с приёмами** — коммерческий базовый уровень BKB и Wylderbuilds:
  - 0.15 мм на откалиброванном Prusa;
  - низкая температура для матовости;
  - Galaxy или shimmer PLA, маскирующий слои;
  - grid-поддержки с плотным интерфейсом.
  - Слои при этом видны; товарный вид создаётся филаментом, а не геометрией. **[R]** по совокупности [A]-источников.
- **Серийные изделия** (Glove80) — литьё под давлением; печать только для прототипов [A].

---

## 5. (d) Геометрические особенности генераторов, создающие риск печати

### 5.1 Параметры по умолчанию (из исходного кода)

Исходники скачаны напрямую:
- [adereth](https://raw.githubusercontent.com/adereth/dactyl-keyboard/master/src/dactyl_keyboard/dactyl.clj);
- [tshort](https://raw.githubusercontent.com/tshort/dactyl-keyboard/master/src/dactyl_keyboard/dactyl.clj);
- [carbonfet](https://raw.githubusercontent.com/carbonfet/dactyl-manuform/master/src/dactyl_keyboard/dactyl.clj);
- [joshreve generate_configuration.py](https://raw.githubusercontent.com/joshreve/dactyl-keyboard/master/src/generate_configuration.py);
- Cosmos: [config.serialize.ts](https://raw.githubusercontent.com/rianadon/Cosmos-Keyboards/main/src/lib/worker/config.serialize.ts), [config.ts](https://raw.githubusercontent.com/rianadon/Cosmos-Keyboards/main/src/lib/worker/config.ts), [geometry.thickWebs.ts](https://raw.githubusercontent.com/rianadon/Cosmos-Keyboards/main/src/lib/worker/geometry.thickWebs.ts).

Уровень **[A]** (код).

| Параметр | adereth | tshort | carbonfet | joshreve | Cosmos |
|---|---|---|---|---|---|
| Гнездо клавиши, мм | 14.4 | 14.4 (с боковыми «нубами») | 14.15 | 14.0 (hole) / 14.4 (nub) | сокет «mx-better» |
| plate-thickness (толщина пластины гнезда), мм | 4 | 4 | 4 | 5.1 (4 + 1.1 clip) | — (толщина задаётся сокетом) |
| web-thickness (перемычки между гнёздами), мм | 3.5 | 3.5 | 4.5 | 5.1 | 0 (перемычки из сокетов), webMinThicknessFactor 0.8 |
| post-size (сечение веб-поста), мм | 0.1 | 0.1 | 0.1 | 0.1 | — |
| wall-thickness, мм | — (другая конструкция) | **2** («originally 5») | **2** | 4.5 (+ base 4.5) | **4.0** |
| wall-xy-offset / wall-z-offset, мм | — | 5 / −15 | 5 / −8 | x 5, y 6 / 15 | 5 / 15 |
| Вставка M3: отверстие / толщина стенки башни | — | Ø5.31 / +1.6 мм, высота 3.8 | Ø4.0 / +1.65 мм, высота 6 | Ø2.5 (саморез) / R 4.25 | M3 «screw insert», 7 шт., clearScrews |
| Нижняя пластина, мм | — | DXF/SCAD | — | — | 3 (автор предпочитает 2) |
| Минимум толщины по документации | — | — | — | — | ≥2 мм по вкладке Thickness |

У tshort и carbonfet `wall-thickness 2` — это смещение второго ряда постов стены (`wall-locate1`/`wall-locate3`), а не номинальная толщина оболочки. Реальная толщина оболочки получается выпуклой оболочкой (hull) нульмерных постов 0.1×0.1 мм и **меняется вдоль контура**. На изломах она может быть заметно меньше 2 мм **[R, по коду wall-brace]**.

### 5.2 Зоны риска и связь с дефектами из отчётов

1. **Обод: стык колодца с наружной стенкой, верхний ряд.**
   - Геометрия: стенка начинается hull'ом от края пластины гнезда (`wall-locate1`, z −1) и уходит вниз на `wall-z-offset` 8–15 мм с выносом 5 мм наружу. Это свисающий наружу «козырёк» с углом свеса, близким к горизонтали **[R]**.
   - В ориентации «стоя» вершина обода — **последние слои**: малые изолированные островки, перегрев и натёки. Это прямо описано у Панос [S].
   - Сюда же относится коробление тонких широких кромок (tshort, BKB) [M].
   - Колпачки верхнего ряда задевают обод (Loligagger) [S]. Это вопрос геометрии генератора, но он проявляется после печати.
2. **Седло кластера большого пальца.**
   - Пологие наклонные поверхности дают выраженную ступенчатость слоёв: собственное наблюдение по фото Cygnus [R].
   - Крепление кластера к колодцу — узкое сечение, нагруженное поперёк слоёв. Отсюда **слом по слоям** при снятии поддержек (impaktor) [S].
3. **Перемычки и веб-посты.** Hull'ы из постов 0.1 мм дают тонкие клинья и «торчащие квадраты» снизу колодца (Loligagger) [S]. Над ними — нависающие нижние грани гнёзд, которые требуют поддержек внутри колодца [R].
4. **Посадочные гнёзда клавиш.**
   - Тесная посадка на FDM: Nathan Friend шлифовал большинство гнёзд [S].
   - У joshreve подрезы «may need filing» [A].
   - На смоле и MJF размеры уходят на −0.1…−0.3 мм (замеры JLC3DP) [S].
   - Следы поддержек внутри гнёзд в источниках упоминаются слабо. Для SLA внутренние следы трудно полировать (dosssman) [S].
5. **Башни под вставки.**
   - Тонкая стенка башни: +1.6 мм у tshort.
   - Башни прорезают наружную стенку (pico-dactyl) [S].
   - Стойки гнутся (Cygnus) [A].
   - Отверстия под вставки не по размеру (Nathan Friend 4.5 мм, Thangs) [M].
   - Поддержки под башнями трудно снимать — отсюда совет Cosmos ставить блокеры [A].
6. **Держатели USB, TRRS, RJ-9 и контроллера.**
   - Деформируются при короблении: RJ-9 «squished» у tshort [A].
   - Резко увеличивают время печати (ak66666) [S].
   - Cygnus вынес держатель контроллера в отдельные кронштейны, которые печатаются за минуты [A].
7. **Тонкие стенки в целом.**
   - Cosmos требует ≥2 мм и даёт вкладку Thickness [A].
   - Монолит, рассчитанный под MJF, «a little thin for FDM» [S].
   - wall-thickness 2 у tshort и carbonfet — нижняя граница для 4 периметров по 0.45 мм [R].

---

## 6. Пробелы

- Нет документированного FDM-отпечатка монолитного Dactyl **вверх ногами** с фото лицевой поверхности.
- Нет ни одного систематического сравнения ориентаций (стоя / набок / наклон) по качеству обода и кластера большого пальца.
- Неизвестна «предпочтительная» ориентация автора Cygnus и Cosmos; вероятно, она обсуждается в Discord.
- Нет данных Reddit из первых рук (блокировка); Printables-комментарии почти не собраны.
- По Kinesis-like, Sofle-dactyl, Dactyl-CC/XLCC печатных заметок не найдено: в README XLCC — только «Ready to print» в 3MF и STL.
- Dygma Defy — нет данных о производстве.
- ABS/ASA для дактилей почти не встречается: один ABS-пример у vvp (KATY, не Dactyl), остальное — общее предупреждение о короблении PLA.
- Шрамы от поддержек в гнёздах на FDM как отдельная тема почти не описаны.
