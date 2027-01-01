# GLIKA: SUMMONERS — соответствие каталога и графики существ

Дата аудита: 2027-01-01  
Ветка: `work/ui-responsive-increment13`  
Базовый каталог: `GLIKA-SUMMONERS-PATCHES/Data/CreatureCatalog.v1.json`

## Правило сопоставления

- Игровой ID и внутреннее имя остаются стабильными; имя файла изображения совпадает с внутренним именем существа.
- Отображаемые названия переводятся в UI через `GlikaRussianLocalization.Translate`; файлы и ключи не переименовываются.
- Авторские изображения не заменять без отдельного согласования.
- Проверка относится к 30 записям draft-каталога, а не утверждает, что все 1000 существ готовы или интегрированы в игру.

## Таблица 30 записей

| Creature ID | Внутреннее имя | Редкость | Стихия | Файл | Найден |
|---|---|---|---|---|---|
| `GLK-CMN-001` | Alden | Common | Fire | `Art/Alden.png` | Да |
| `GLK-CMN-002` | Mira | Common | Earth | `Art/Mira.png` | Да |
| `GLK-CMN-003` | Tarin | Common | Air | `Art/Tarin.png` | Да |
| `GLK-CMN-004` | Brann | Common | Earth | `Art/Brann.png` | Да |
| `GLK-CMN-005` | Elowen | Common | Earth | `Art/Elowen.png` | Да |
| `GLK-CMN-006` | Rusk | Common | Water | `Art/Rusk.png` | Да |
| `GLK-CMN-007` | Ketta | Common | Fire | `Art/Ketta.png` | Да |
| `GLK-CMN-008` | Mosskin | Common | Earth | `Art/Mosskin.png` | Да |
| `GLK-CMN-009` | Dorn | Common | Earth | `Art/Dorn.png` | Да |
| `GLK-CMN-010` | Pella | Common | Air | `Art/Pella.png` | Да |
| `GLK-CMN-011` | Iven | Common | Water | `Art/Iven.png` | Да |
| `GLK-CMN-012` | Seli | Common | Fire | `Art/Seli.png` | Да |
| `GLK-CMN-013` | Nox | Common | Fire | `Art/Nox.png` | Да |
| `GLK-CMN-014` | Vey | Common | Air | `Art/Vey.png` | Да |
| `GLK-CMN-015` | Orrin | Common | Water | `Art/Orrin.png` | Да |
| `GLK-UNC-001` | Serah | Uncommon | Fire | `Art/Serah.png` | Да |
| `GLK-UNC-002` | Fenra | Uncommon | Earth | `Art/Fenra.png` | Да |
| `GLK-UNC-003` | Korr | Uncommon | Earth | `Art/Korr.png` | Да |
| `GLK-UNC-004` | Lysette | Uncommon | Water | `Art/Lysette.png` | Да |
| `GLK-UNC-005` | Varka | Uncommon | Air | `Art/Varka.png` | Да |
| `GLK-UNC-006` | Toma | Uncommon | Earth | `Art/Toma.png` | Да |
| `GLK-UNC-007` | Asha | Uncommon | Fire | `Art/Asha.png` | Да |
| `GLK-UNC-008` | Rell | Uncommon | Air | `Art/Rell.png` | Да |
| `GLK-RAR-001` | Maelis | Rare | Water | `Art/Maelis.png` | Да |
| `GLK-RAR-002` | Thornak | Rare | Earth | `Art/Thornak.png` | Да |
| `GLK-RAR-003` | Zerik | Rare | Fire | `Art/Zerik.png` | Да |
| `GLK-RAR-004` | Oria | Rare | Air | `Art/Oria.png` | Да |
| `GLK-EPC-001` | Vaeloria | Epic | Water | `Art/Vaeloria.png` | Да |
| `GLK-EPC-002` | Draegor | Epic | Earth | `Art/Draegor.png` | Да |
| `GLK-LGD-001` | Aureth | Legendary | Fire | `Art/Aureth.png` | Да |

**Результат:** 30/30 записей имеют одноимённый PNG в `GLIKA-SUMMONERS-PATCHES/Art/`.

## Дополнительные изображения вне 30 записей каталога

- `Art/BASALT.png`
- `Art/BRUM.png`
- `Art/CINDER.png`
- `Art/CINDER_ALPHA.png`
- `Art/FROST.png`
- `Art/GLACIER.png`
- `Art/IGNIS.png`
- `Art/MATRIX_SOVEREIGN.png`
- `Art/MOSS.png`
- `Art/MOSSHEART_COLOSSUS.png`
- `Art/SHIP.png`
- `Art/SPARK.png`
- `Art/VOLT.png`

Эти файлы не привязаны к 30 строкам draft-каталога. Их роли следует сверять с legacy roster, противниками и боссами при аудите визуальной сцены; не удалять и не переименовывать.

## Стихии

Каталог приведён к той же четырёхэлементной схеме, что и runtime-патч:
- Fire → Огонь
- Water → Вода (бывший Ice)
- Earth → Земля (Nature объединена с Earth)
- Air → Воздух (бывший Electric)

Счётчик записей после нормализации: Fire: 8, Earth: 10, Air: 6, Water: 6.

## Визуальный аудит — выборочная проверка

Проверены образцы: `Art/Alden.png`, `Art/Aureth.png`, `MenuArt/backdrop.jpg`, `MenuArt/arena_emerald.jpg`.
- Backdrop уже выдержан в тёмной зелёной цифровой стилистике с неоновыми бабочками.
- Персонажи и арена сохраняют более фэнтезийную живописную подачу; это исходные авторские ассеты.
- На этом этапе не заменять и не перерисовывать изображения. Следующий графический проход — унифицировать рамки, подсветку, текстовые слои, FX и переходы в GLIKA MATRIX, не разрушая исходные иллюстрации.
- Полный визуальный QA всех 43 PNG, всех пяти арен, пяти значков магазина и рендеринга на устройстве ещё не выполнен.


## Дополнительная проверка пайплайна графики

- `ApplyCreatureArt.py` переносит верхнеуровневые `Art/*.png` в `Resources/Creatures`, создаёт Sprite, разворачивает врагов и подключает billboard/idle rig.
- `ApplyMenuArt.py` переносит 11 JPG: общий фон, пять арен и пять значков магазина.
- `ApplyUiRedesign.py` переносит общие UI-компоненты, боевой экран, эффекты и десять текстур `FxArt/*.png`.
- Архив `Art/Bestiary/GLIKA_Bestiary_1024_PNG.zip` присутствует, но текущий `ApplyCreatureArt.py` его не распаковывает: он читает только `Art/*.png`. Содержимое архива ещё не проверено; не считать 1024-версии подключёнными.
- Пайплайн-проверка добавлена в `validate_creature_catalog.py`; визуальная проверка остаётся отдельной от статической.
