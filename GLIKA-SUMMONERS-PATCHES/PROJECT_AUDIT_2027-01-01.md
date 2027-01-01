# GLIKA: SUMMONERS — технический аудит и стартовый план

Дата проверки: 2027-01-01  
Проверенная ветка: `work/ui-responsive-increment13`  
Проверенный HEAD: `d14c40761524f90ae2a631ac63d33a456392110c`  
Движок: Unity 6.3.0f1

## 1. Защита проекта

- Все дальнейшие изменения выполняются только в `work/ui-responsive-increment13`.
- `main` не изменять.
- `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY` считать эталонным read-only источником.
- Unity runtime-изменения вносить только через Python-патчи в одноразовую CI-копию.
- Не запускать APK-сборку без отдельной необходимости: текущая задача — продолжать разработку и проверять код, а не выпускать APK.
- Не менять утверждённую владельцем компоновку интерфейса без запроса.

## 2. Подтверждённое состояние CI

GitHub Actions run #1274, commit `d14c4076`:
- Static project validation — success.
- Unity C# compile — success (Unity Editor импортировал проект и скомпилировал скрипты).
- PlayMode — skipped: для headless Unity требуется переменная `UNITY_HEADLESS_CI=true` и соответствующее право Unity.
- Android APK — skipped: commit не содержал маркер `[build-apk]`.
- Windows build — intentionally disabled.

Итого: статическая проверка и компиляция Unity подтверждены. PlayMode, Android build и поведение на устройстве этим запуском не подтверждены. APK не создан.

## 3. Уже реализованные системы

По текущему patch pipeline и проверкам:
- Пошаговая боевая система с ATB и учётом скорости.
- Три боевых действия, включая сильную атаку с перезарядкой.
- Автобой и скорость боя ×1/×2 с сохранением настроек.
- Пауза боя и остановка автобоя при паузе/ходе противника/завершении боя.
- Шесть слотов рун, бонусы комплектов и улучшение рун до +15.
- Призыв BASIC / RARE / LEGENDARY с весами вероятностей и транзакцией выдачи награды.
- Коллекция, состав отряда, экземпляры существ и звёздный множитель характеристик.
- Русская локализация интерфейсных названий.
- Процедурные низкополигональные модели/анимации и изображения существ в бою/бестиарии.
- Пять арен/визуальных наборов и три существующие сюжетные главы по 5 этапов (15 этапов).

## 4. Важные ограничения и незакрытые задачи

1. **Матрица как сюжет пока не реализована.** Текущая кампания — фэнтезийная структура из 15 этапов и трёх глав. Нет завершённой сюжетной линии цифровой симуляции, ключевых персонажей, диалоговой системы и сюжетных развилок.
2. **Способности существ пока ограничены совместимостью со старым каталогом.** 30 записей каталога имеют по одной legacy signatureSkill, мигрируемой в одну активную AbilityDefinition. Это ещё не полноценный выбор нескольких активных умений.
3. **Пассивные способности подключены на уровне runtime-патча, но не подтверждены в реальном бою.** ApplyPassiveBattleIntegration.py загружает schema-v2 каталог, регистрирует пассивы по владельцам и публикует десять lifecycle-триггеров. Реализация ограничена явными single-target effect/target pairs; неподдерживаемые комбинации fail closed. В каталоге 30 существ массивы passives[] пока пусты. Unity compile подтверждён, PlayMode/device поведение ещё не проверено.
4. **Каталог 30 существ имеет статус draft.** Целевой план на 1000 записей — долгосрочная конфигурация, не готовый контент. Нельзя считать 1000 существ реализованными.
5. **Арт и игровые ID требуют сверки.** В репозитории есть отдельные наборы иллюстраций и 30 записей каталога. До следующего этапа нужно составить точную таблицу соответствия ID, русского имени, изображения, элемента, класса и навыка. Не заменять авторские изображения без разрешения.
6. **Визуальная модель не равна production 3D-ригам.** Часть бойцов отображается как иллюстрации/standee; процедурные модели и transform-анимации не являются полноценными импортированными skinned meshes.
7. **PlayMode и физическое тестирование не подтверждены.** Не выдавать compile success за доказательство корректного поведения всех боевых сценариев.

## 5. Продуктовое направление GLIKA: SUMMONERS

- Игровая основа: коллекционная пошаговая RPG — отряд, ATB, призыв, развитие, руны, боссы и PvE/PvP в перспективе.
- Сюжетная основа: оригинальная научно-фантастическая вселенная о цифровой симуляции, контролирующем её интеллекте, пробуждении и сопротивлении.
- Визуальная основа: фирменный GLIKA MATRIX — тёмная графитовая среда, цифровой дождь, неоново-зелёные акценты, голографические интерфейсы и узнаваемая бабочка GLIKA.
- Не копировать персонажей, названия, диалоги, музыку, сцены и защищённые визуальные элементы Summoners War или The Matrix. Использовать жанровые механики и общую тематическую атмосферу, создавая оригинальный мир.

## 6. Очерёдность разработки

### Шаг A — аудит и стабилизация (текущий)
- Сверить ID/изображения/характеристики существ.
- Сверить фактическую последовательность patch scripts во всех CI jobs.
- Зафиксировать проверяемые контракты боя, сохранений, призыва и коллекции.
- Добавить недостающие автоматические проверки на миграцию сохранений и передачу InstanceId в отряд/бой.

### Шаг B — боевой вертикальный срез
- Завершить эффекты усиления/ослабления и правила длительности/снятия эффектов.
- Подключить PassiveEventBus к конкретным событиям боя.
- Добавить тестируемую обработку смерти, очищения, щитов, периодического урона и контроля.
- Сохранить обратную совместимость старых сохранений и signatureSkill.

### Шаг C — первый сюжетный вертикальный срез
- Переосмыслить первую главу как «Пробуждение в симуляции».
- Сохранить рабочую боевую структуру, но добавить оригинальные названия локаций, сюжетные вводные, противников, босса и диалоги.
- Создать единый формат данных сюжетных сцен и локализацию только на русском в UI.
- Ввести сюжетные события между этапами, не ломая награды и прогресс кампании.

### Шаг D — контент и развитие
- Зафиксировать стартовый ростер и таблицу соответствия арта.
- Довести коллекцию, призыв, эволюцию/звёзды и руны до согласованного цикла.
- Балансировать команды и боссов по этапам.
- После этого расширять главы и контент.

### Шаг E — дополнительные режимы
- Подземелья, испытания, мировые боссы.
- Серверные аккаунты/облачные сохранения.
- PvP, рейтинги и гильдии — после готовности надёжной модели боя и сохранений.

## 7. Правило готовности

Каждая функция считается готовой отдельно по четырём уровням:
1. Patch/static validation — патч применился и проверки прошли.
2. Unity compile — Unity Editor импортировал проект и скомпилировал C#.
3. Automated runtime tests — соответствующие EditMode/PlayMode тесты прошли.
4. Device validation — проверено на целевом устройстве.

В отчётах всегда указывать фактически достигнутый уровень.

## 8. Актуализация passive runtime — 2027-01-01

- GitHub Actions #1326, run ID `53107794580`, attempt 2, HEAD `1d3611d5c2f9ac3ecc404438144e0ef827195867`: static validation SUCCESS; Unity 6.3 C# compile-only SUCCESS на одноразовой копии проекта.
- PlayMode SKIPPED; Android APK SKIPPED; Windows x64 player SKIPPED. Следовательно, NUnit/PlayMode тесты подготовлены и включены в disposable project, но фактически не исполнялись. Device validation отсутствует.
- Сформирован набор из восьми тестов: десять lifecycle policy cases, owner filtering/duplicate registration, cooldown, chance boundaries, activation cap, target selection/fallback, exactly-once death tracker, fail-closed factory. Следующий прирост покрытия: per-owner isolation for same passive ID; failed TryApply must not consume cooldown/activation; explicit passive-caused death and burn event ordering tests.
- GitLab mirror validation: Battle 3270754335 SUCCESS; Progression 3270754410 SUCCESS; UI 3270754469 SUCCESS. Это проверки зеркал, не runtime tests.
- Текущий каталог 30 существ сохраняет пустые passives[]. Не добавлять определения без отдельного design/balance review.
- Результат подтверждает уровни 1 (static/patch validation) и 2 (Unity compile) по правилу готовности. Уровни 3 (automated runtime) и 4 (device) не достигнуты.


## 9. Passive runtime regression coverage increment — 2027-01-01

- Added authored PlayMode tests for two owners sharing one passive ID (independent state) and for failed effect application (no activation/cooldown consumption). These test sources are generated only into the disposable Unity copy.
- GitLab mirror pipelines 3271000946, 3271001024 and 3271001084 passed Python syntax compilation and static validators on the three work branches. They do not execute Unity or C# tests.
- GitHub run #1335 failed at Python syntax validation on the first attempt due to an unescaped C# string literal in the generator. The quoting was corrected in `fa4d3ff441183c0c86c29d284a6d87a61575a0ec`. The previous GitHub Unity compile success (#1333) predates these edits; fresh Unity compile is pending confirmation.
- The two new tests remain authored but unexecuted because PlayMode is skipped. Do not mark runtime behavior verified. No APK/player build; main, baseline and protected Unity source remain untouched.


### Follow-up static mirror validation — 2027-01-01

- GitLab pipelines 3271004172 (Battle), 3271004212 (Progression) and 3271004271 (UI) passed after the final validator/worklog sync. Job traces confirm py_compile and static validators succeeded.
- This confirms generator/validator Python syntax and mirror integrity only. It does not confirm C# compilation of the newly generated PlayMode test source or PlayMode execution. GitHub run #1333 compile success is from before these edits; #1335 failed before the quoting fix. A fresh Unity compile remains outstanding.


### Final worklog mirror pipelines — 2027-01-01

- After worklog synchronization, GitLab pipelines 3271006867 (Battle), 3271006927 (Progression) and 3271006983 (UI) passed. Their traces confirm py_compile, ability/mirror validators and job success.
- These results remain static mirror validation only. A fresh Unity compile for the latest generated PlayMode test source is not confirmed, and PlayMode is not executed.


## 2027-01-01 — art pipeline and ATB localization follow-up
- Branch HEAD before this follow-up: `a47eb7efc0dfaef9e13d18304f7783008a558c69`.
- CI #1352 (`fc6d102c816c560af9a925ed7fe9fef3ee54a248`) completed successfully: static validation and Unity C# compile-only passed; APK and PlayMode were skipped.
- CI #1353 failed in the disposable-copy patch stage, before compilation. Root cause: `ApplyAtbCombatSystem.py` still expected/generated the English `SPD` caption after the UI source had been localized. This is a patch-chain anchor mismatch, not a Unity compile error.
- Fix in progress: align both ATB UI replacement strings with Russian `СКР.`; keep a validator that prevents English `SPD` from returning.
- Added/updated the creature artwork crosswalk and checks for the menu/arena/Fx art pipeline. Visual review of all assets, bestiary archive extraction, and in-device layout are still outstanding.
- APK remains intentionally deferred. No APK job was run; PlayMode was skipped.
