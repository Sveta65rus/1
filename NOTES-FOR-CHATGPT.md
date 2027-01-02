# Памятка для ChatGPT по игре GLIKA: SUMMONERS

Состояние актуализировано 02.01.2027. Подробная история изменений — в `WORKLOG.md`.

## Правило: только по-русски
- Все имена героев и противников, умения и предметы показываются только по-русски (требование владельца). Так же — редкости, классы, фракции, достижения, этапы.
- Исключения: бренд «GLIKA» и название приложения «GLIKA: SUMMONERS» под иконкой — владелец просил оставить как есть.
- Английские ID в коде (`IGNIS`, `SHIP`, `Alden`, ключи картинок и сохранений) не переименовывать. Переводится только показ: `GlikaRussianLocalization.Translate`.
- Добавляешь новое имя, умение или предмет — сразу добавь перевод и выводи текст через `Translate`.
- 28.12.2026 проверено статически: 152 названия из данных игры переводятся. На телефоне ещё не смотрели.

## Где что лежит
- Основная рабочая ветка GitHub: `work/ui-responsive-increment13`. `main` не трогать.
- Unity 6.3 (6000.3.0f1).
- Текущий репозиторий: `Sveta65rus/1`.
- Исходники `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY` напрямую не редактируются. Все изменения — скрипты в `GLIKA-SUMMONERS-PATCHES/`, они применяются к одноразовой копии проекта в CI.
- `ApplyCreatureArt.py` вызывает `ApplySummonAccess.py`, `ApplyMenuArt.py`, `ApplyAbilitySystem.py`, `ApplyStorySystem.py` и `ApplyMatrixPresentation.py`. После боевых патчей `ApplyMatrixPresentation.py` запускается ещё раз в конце цепочки.
- Патчи ищут точные куски кода. Если менять ранний патч, проверь, что поздние всё ещё находят свои строки.

## Как собрать APK
- Коммит с `[build-apk]` в сообщении. Сборка идёт около 20 минут.
- Новый push отменяет идущую сборку (`cancel-in-progress`).
- APK не зависит от PlayMode: тесты PlayMode отключены, потому что лицензия Unity Personal не даёт headless-режим.
- APK из GitHub подписан временным debug-ключом. Владельцу выкладывается копия, переподписанная постоянным ключом (ключ хранится вне репозитория). APK прямо из GitHub поверх неё не установится.

## Интерфейс
- Меню, бой и магазин: `Redesign/BattlePrototype.Ui.cs`; экран героев: `Redesign/CollectionRosterPanel.cs`; стиль кнопок: `Redesign/GlikaUi.cs`. Ставит их `ApplyUiRedesign.py` в самом конце.
- Старые правки экрана героев и магазина в ранних патчах этим перекрываются: меняй интерфейс в `Redesign/`.
- 02.01.2027 владелец сказал, что значки не похожи на Summoners War, а магазин и призыв старые. Бой: портреты отряда снизу, крупные кнопки умений, отдельные значки цели/авто/скорости/паузы, читаемая очередь хода. Магазин и призыв — отдельные полноэкранные панели. Русские подписи сохранены. Чужие ассеты Summoners War не копировались.
- Карточка миссии: крупный текст главы, названия и награды поверх Matrix-фона. Этап 1 — `backdrop`, 2 — `arena_deepwood`, 3 — `arena_frozen`, 4 — `arena_fire`, 5 — `arena_void`, глава II — `arena_emerald`, глава III — `arena_void`. Новый сюжет не писался.

## Картинки
- `Art/*.png` — существа, враги и боссы (фигуры с прозрачным фоном, смотрят вправо; врагов игра отражает).
- `MenuArt/` — храм для меню, пять арен (`arena_emerald`, `arena_deepwood`, `arena_frozen`, `arena_fire`, `arena_void`) и пять значков магазина с именами по ID предметов.
- Все картинки — от владельца игры. Заменяй их только по просьбе владельца.
- 02.01.2027 владелец попросил стиль GLIKA MATRIX. Старые файлы сохранены в `Art/OriginalFantasy/` и `MenuArt/OriginalFantasy/`.
- Заменены все 5 арен, фон меню, 4 значка магазина (IGNIS_SIGIL, VOLT_TALISMAN, TITAN_PLATE, EMERALD_CLOAK) и все 43 картинки существ/боссов в `Art/*.png` (1024 RGBA, прозрачный фон). MATRIX_CORE уже был в стиле Matrix.
- 02.01.2027 владелец потребовал полностью убрать старую графику. Папки `Art/OriginalFantasy/` и `MenuArt/OriginalFantasy/` удалены. Патчи больше не принимают эти архивы. В игру идут только текущие Matrix-картинки.

## Уже исправлено (не сломай снова)
- Существа были точками 2 %: `AnimateIdle` запоминал масштаб во время анимации призыва и держал его.
- Экран призыва был пуст: `root = panel.transform` брался до `AddComponent<RectTransform>()`, а этот вызов заменяет Transform. Ссылку на transform бери после добавления RectTransform.
- Свитки призыва не выдавались, кнопки были неактивны.
- Журнал боя налезал на кнопки действий.

## Что не проверено и что осталось
- Локальная Unity 6.3 есть. Экран призыва, арены, магазин и новые картинки на телефоне ещё не смотрели.
- Ждём фото от владельца: стоят ли бойцы на нарисованной площадке, не налезают ли элементы на экране призыва.
- Переводы: умения, редкости и классы — `ApplyMenuArt.py`, имена героев и противников — `ApplyUiRedesign.py`.
- Эффекты ударов переделаны (`Redesign/GlikaFx.cs`, `BattlePrototype.Fx.cs`, `FxArt/`), на телефоне ещё не смотрели.
- 02.01.2027 текстуры эффектов увеличены до 512px и ставятся без сжатия.
- Ещё не сделано по плану: эффекты Hack/Rewrite/Glitch/Network/Erase; пустые пассивы каталога не выдумывать; главы сюжета 2–5; пятая стихия Energy не добавлять, пока нет точной схемы; PlayMode/телефон.
- 02.01.2027 локальный APK после полного Matrix-арта пересобран: `Builds/Android/GLIKA-SUMMONERS.apk` (49 457 608 байт), пакет `com.glika.summoners`. На телефоне ещё не ставили.
- 02.01.2027 старый фэнтези-сюжет кампании убран из показа: этапы главы I взяты из сюжетной спецификации Matrix, главы II–III показывают только названия из плана. Диалоги глав 2–5 не выдумывались. После очистки пересобран APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49 458 476 байт). Коммита не было.
- 02.01.2027 продолжена очистка показа: в меню и коллекции «герои/хранители» заменены на «Эхо» из плана. Фэнтези-фракции с карточки призыва убраны. Имена умений без данных плана показываются типом эффекта (урон, лечение, щит). Цифры умений не менялись. APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49 457 672 байт). Коммита не было.
- 02.01.2027 по новым замечаниям владельца переработаны бой, меню, магазин, призыв, текст миссий и удары. Эффекты бело-серые с альфой. APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49 459 540 байт). На телефоне ещё не смотрели. Коммита не было.
- 02.01.2027 сверка с планом: зелёные таблички убраны; карта мира I–V; роли атака/защита/поддержка/контроль; Взлом реально закрывает умение на 1 ход. Перезапись/Глитч/Сеть/Стирание без чисел плана не включались. Уникальные наборы из трёх умений, пассивы, цены развития, диалоги глав 2–5 и этапы 20–30 не выдумывались. APK для обновления без удаления: `Builds/Android/GLIKA-SUMMONERS.apk`, `versionCode` 3, `1.0.3`, тот же debug-ключ. Коммита не было.
- 02.01.2027 продолжение по плану: на карте мира стоит «КОД РЕАЛЬНОСТИ». Этап 15 больше не называется «Владыка Матрицы», а «Хранители Ядра» — своего имени босса в плане нет. Остатки слова «Матрица» в показе заменены словами плана. Запрос про трей/службу/крестик отменён: это был чужой чат, в проект ничего такого не добавлялось. APK: `Builds/Android/GLIKA-SUMMONERS.apk`, `versionCode` 4, `1.0.4`. Коммита не было.
- 02.01.2027 повторная сверка: призыв и коллекция показывают только 18 существ из плана. Лишние записи каталога оставлены для старых сохранений. Эпический и легендарный свиток без существ этих редкостей в плане падают на редких из тех же 18. Уникальные умения, пассивы, цены развития, числа Перезаписи/Сети/Стирания, список Глитча, диалоги глав 2–5 и этапы 20–30 не выдумывались. APK: `Builds/Android/GLIKA-SUMMONERS.apk`, `versionCode` 5, `1.0.5`. Этот проход коммит не делал.

## Пожелания владельца
- Общаться по-русски, коротко и просто.
- Не добавлять то, о чём не просили.


## Эталон проекта и рабочие пространства — 01.01.2027
- GitHub repository: https://github.com/Sveta65rus/1
- Активная рабочая ветка: `work/ui-responsive-increment13`.
- Зафиксированный эталонный снимок: ветка `baseline/glika-summoners-2027-01-01` на commit `33b2ed83da2ec1c0fda288bab0fd7c9d85cc9807`; ветка неизменяемая, разработку вести только в рабочей ветке.
- Рабочие области GitHub:
  1. `Battle/` — боевая архитектура, аудит и контракты.
  2. `GLIKA-SUMMONERS-PATCHES/` — единственное место для runtime-патчей и данных; изменения применяются к одноразовой CI-копии.
  3. `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/` — исходный Unity-проект, только эталонное чтение/сравнение; не редактировать напрямую.
- Локальная папка `tools/` содержит вспомогательный запускатель Unity, не является заменой трём основным областям.
- GitLab workstream project: https://gitlab.com/glika-group/project-1 (private; не полный Unity checkout, а зеркала/рабочие модули).
- Три рабочие ветки GitLab:
  - `feature/summoners-battle` — Battle.
  - `feature/summoners-progression` — Progression.
  - `feature/summoners-ui` — UI.
- GitLab `main` protected; не изменять. GitHub `main` также не изменять.
- GitLab `glika-group/project-2` сейчас пустой; не использовать как источник и не записывать туда без отдельной проверки/назначения.
- GitLab `glika-group/glikavpn1` — проект GLIKAVPN (в корне app/family/kids), не SUMMONERS; не изменять, даже если в нём остались одноимённые экспериментальные ветки.
- GitLab `glika-group/glikavpn` — отдельный GLIKAVPN workspace; не SUMMONERS.
- Сначала проверять соответствие коммитов/файлов; не делать слепой force-sync между workstreams. Синхронизировать только относящиеся к общей системе файлы и сохранять branch-specific модули.
- После каждого этапа обновлять `WORKLOG.md` и эту памятку: дата, файлы, commit SHA, CI run/pipeline, фактический уровень проверки, что осталось.
- Работать по этапам, запускать проверки после каждого этапа. APK не собирать, пока пользователь отдельно не попросит.
- CI run #1276: статическая проверка прошла, но Unity compile и остальные jobs были отменены последующими коммитами. Отдельно подтверждённый compile success есть у run #1274 на кодовом commit `d14c4076`.


## Статус фиксации эталона — 01.01.2027
- Эталонная ветка создана: `baseline/glika-summoners-2027-01-01`.
- Зафиксированный commit: `33b2ed83da2ec1c0fda288bab0fd7c9d85cc9807`.
- Эталон не заменяет рабочую ветку; все следующие изменения делать в `work/ui-responsive-increment13`.
- GitLab worklogs обновлены в трёх ветках проекта `glika-group/project-1`.
- После обновления заметок GitLab запустил pipelines: battle `3270629678`, progression `3270629737`, UI `3270629793`; все были running на момент записи.


## 2027-01-01 — Chapter 1 story runtime validated
- Latest story implementation commit before this journal update: a40e507c365c89a8fe368d7fb8747b8b15748e0a.
- GitHub Actions run #1288: static project validation SUCCESS; Unity C# compile-only SUCCESS. PlayMode was skipped, Android APK was skipped (no build request), Windows player remains disabled.
- Story patch applies to the disposable Unity copy; generated presenter and catalog are not written into the protected Unity source folder.
- GitLab project glika-group/project-1 received the same story patch/data/validator on all three workstream branches:
  - battle commit 486f5f77d92acc0c3fb417940dcdf9d653c6442d; pipeline 3270644660 SUCCESS.
  - progression commit cdfa279745a6a4bedc1bf0d9223f8d90261c596a; pipeline 3270644744 SUCCESS.
  - UI commit b8b44857a4215e5b21484cd4bf452cdbf68879b4; pipeline 3270644815 SUCCESS.
- Next: verify story overlay visually in Unity/device when an interactive test environment is available; then proceed to passive battle event integration. Do not claim PlayMode/device validation until run.


## 2027-01-01 — responsive Chapter 1 story overlay correction
- Static inspection found that the first story presenter used a fixed 1180 × 560 card, fixed text boxes and fixed button widths. Under the responsive 1920 × 886 canvas with CanvasScaler Expand, portrait safe-area width can be far smaller than 1180 UI units.
- Updated GLIKA-SUMMONERS-PATCHES/ApplyStorySystem.py: card width/height now fit the available Safe Area RectTransform (up to 1180 × 560 with margins); text boxes, font sizes and both dialogue buttons are recalculated from the card dimensions; text uses best-fit; layout recalculates after safe-area size/orientation changes.
- Updated validate_story_system.py to require responsive sizing, text fitting, button re-layout and orientation-size tracking.
- Commits: patch 7f736dbba6ace7af8884cd62d552c1fdd8e78993; validator 36233f02023448d58b7321ca9e8470385030d792.
- Static battle-flow trace: before-combat story is shown before combatants/turn queue are built; after-victory story is shown after battle completion, with pause/actions disabled and Continue hidden. The overlay's raycast-blocking dim layer prevents touches passing to underlying controls. This is a source-level trace, not a PlayMode/device test.
- CI for the responsive correction is pending verification. No PlayMode/device rendering has been claimed. No APK requested or built; protected Unity source and baseline branch remain read-only.
- Next: verify current GitHub Actions run, synchronize the same patch/validator and branch notes across all three GitLab workstreams, then continue with passive battle-event integration.


## 2027-01-01 — responsive story overlay CI verified; passive runtime audit
- GitHub working branch head at the audit checkpoint: `work/ui-responsive-increment13`, commit `8064385a26cf8b0d33b66fe7032daebedb865812`.
- GitHub Actions run #1294 (`53104738621`) on that head: Static project validation SUCCESS; Unity C# compile-only SUCCESS; PlayMode SKIPPED; Android APK SKIPPED; Windows player SKIPPED. Runs #1290–#1293 were cancelled by later pushes and are not treated as validation.
- Responsive story overlay patch/validator commits: `7f736dbba6ace7af8884cd62d552c1fdd8e78993` and `36233f02023448d58b7321ca9e8470385030d792`.
- GitLab responsive patch sync: Battle `74d83a064424f2cbe1bd4dd7fdf41ab2af6b747c`, Progression `40dfa37732b982cf89be9b115f23dbf310fb0d99`, UI `f56405fa1095faf3d27831fe50055de1e0b8fce5`; pipelines `3270679930`, `3270680286`, `3270680414` all SUCCESS.
- Responsive layout and battle-flow checks remain source-level only. No PlayMode/device rendering has been performed; no APK built.
- Passive audit: `Battle/PASSIVE_RUNTIME_AUDIT_2027-01-01.md`. The event bus contract exists but has no battle publishers; current catalog has no authored passives; validator explicitly requires empty passive arrays; no runtime passive catalog loader/registration exists. Next code increment must address schema validation, runtime loading, one-time registration, lifecycle publication and a bounded effect adapter without changing active skills or campaign saves.
- Protected Unity source, baseline branch, GitHub/GitLab main remain untouched.


## 2027-01-01 — catalog-backed passive battle lifecycle integration
- Added `PassiveDefinition.TryCreateFromCatalog` to parse named Trigger/Effect/TargetRule values from JSON and fail closed for unsupported combinations.
- Added `GLIKA-SUMMONERS-PATCHES/ApplyPassiveBattleIntegration.py`. It is scheduled after ApplyAutoBattle in all four Unity patch sequences and applies only to the disposable Unity copy.
- Runtime loads `Resources/GLIKA_AbilityCatalog.v2.json`, registers configured passives by creature ID, resets event-bus/runtime state for each new or replayed battle, and publishes BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage, AfterDamage, AfterHeal, AllyDeath, EnemyDeath and TurnEnd.
- Passive cooldowns tick once at the owner's TurnStart. Passive death events are deduplicated. Nested passive-trigger publication is blocked to avoid unbounded recursion; deaths caused by passive effects are drained after the active dispatch. Single-target support/offensive effects are explicitly bounded and unsupported effect/target pairs are rejected.
- Generalized the ability effect adapter's team checks so future passives can affect their owner's side on both player and enemy teams.
- Updated validate_ability_system.py to check catalog structure, passive factory, ten trigger hooks, registration, cooldown, death deduplication and workflow wiring.
- Updated Abilities/README.md and Battle/ABILITY_DEFINITION_HANDOFF.md with exact integration limits.
- Current 30-creature catalog still has empty passives arrays; no creature has been assigned a passive, and no new balance data was invented.
- GitHub implementation commits: AbilityContract factory 1f6f65b7cd5550f54cd0b5ad01f6dc7e46f98c5f; integration patch 87d85cd8dba2054e9d0be846fc8688798a3c7fcc; newline fix 47b9645b22de9859b12ac3985f33b9ae48c78c5a; validator f6412acc219c055ea19f1066918b9f71a413fe35; workflow f51419d988f81d7a767fcd7d9700263a1718d12b; docs 9d2227228f65a49bd03511ae353cd200ac286aef and 5e93bb418b375de884bcc7cb1ce907b67d85fb76.
- CI for this increment pending. Static validator and Unity C# compile have not yet been claimed. No PlayMode/device tests; no APK/player build. Protected Unity source, baseline and main remain untouched.
- Next: verify static validation, generated patch application and Unity C# compile; then mirror validated patch/contract/validator/docs into all three GitLab workstreams.


## 2027-01-01 — passive catalog validator follow-up
- Passive runtime integration is now present in `ApplyPassiveBattleIntegration.py`: it loads `GLIKA_AbilityCatalog.v2`, registers passives per combatant, tracks cooldown/activation state per battle, and publishes ten battle lifecycle triggers. The runtime adapter currently supports only explicit single-target damage/status and ally-support effect combinations; unsupported pairs fail closed.
- The existing 30-creature catalog still has no authored passives. Do not assign abilities/passives or invent balance without a separate design pass.
- Corrected `validate_ability_system.py` so it no longer requires all passive arrays to be empty. It now verifies migration preservation (including a synthetic non-empty passive probe), unique passive IDs, trigger/effect/target combinations and numeric constraints.
- Validator fix commit: `5cc24e269b0e3bce2e6c99ff35b411c9136d884f`. CI status must be checked before treating this increment as validated.
- Keep existing active signature skill migration and `signatureSkill` compatibility unchanged. No PlayMode/device validation and no APK build.


## 2027-01-01 — passive battle runtime verification complete
- GitHub Actions run #1318 (`53106815626`) completed successfully on the passive-integration commit. Static project validation SUCCESS; Unity C# compile in Unity 6.3 Editor on a disposable project copy SUCCESS.
- Windows Player build SKIPPED, Unity PlayMode SKIPPED, Android ARM64 APK SKIPPED. No player or APK artifact was built. Phone/device rendering and runtime battle behaviour remain unverified.
- Passive catalog loading, per-combatant registration, owner-scoped event dispatch and all ten lifecycle hooks are wired into the generated BattlePrototype. Current 30-creature catalog still has empty `passives[]`, so no actual creature passive is active or balanced.
- GitLab mirror validation SUCCESS on all three workstreams: Battle pipeline 3270736277; Progression pipeline 3270736335; UI pipeline 3270736490. Code-bearing mirror commits at those pipeline SHAs: `3d28a0638d912b1b92105090b49ebcbcc2322172`, `189f2b201fc9bd7eb3c819a711518f1a6a56ae79`, `08cdecb94621dbe492fcb2946d82d2e875da2c4a`.
- GitLab `validate_ability_system.py` and legacy `validate_gitlab_mirror.py` both pass. The latter was updated to check current semantic equivalents: per-instance star multiplier, invalid-assignment counter and complete-squad rejection.
- No balance, campaign-save, reward or progression data changed. Protected Unity folder, baseline and `main` untouched.
- Next: add focused PlayMode tests for owner filtering, cooldown/chance/activation caps, attacker/defender target resolution, all ten triggers and death de-duplication. Only after tests should actual passive entries be authored and balanced.


## 2027-01-01 — passive chance boundary
- Fixed chance=0 edge case in PassiveEventBus: a zero-chance passive can no longer activate when Unity Random.value returns exactly zero; chance=1 remains guaranteed.
- Static validator now checks the explicit guard. Commits: `8404318f75a839627d7ab72821292153d9695cc3` and `4b3727a4869f919bfe6f715932413b837e741d5b`.
- CI pending; no PlayMode/device testing and no APK/player build. Current 30-creature catalog remains without authored passives.


## 2027-01-01 — passive runtime compile and test-suite checkpoint
- GitHub Actions run #1326 (run ID `53107794580`, attempt 2) on branch `work/ui-responsive-increment13`, HEAD `1d3611d5c2f9ac3ecc404438144e0ef827195867`: Static project validation SUCCESS; Unity 6.3 C# compile-only SUCCESS on the disposable project copy.
- The first attempt's Unity compile job was cancelled; the compile job was rerun by itself. The successful attempt completed the Unity Editor compile and uploaded diagnostics. Windows x64 player SKIPPED; PlayMode SKIPPED; Android ARM64 APK SKIPPED. No player/APK was built.
- Passive PlayMode test source is generated into the disposable Unity copy. Eight NUnit tests cover all ten lifecycle trigger policies, owner filtering and duplicate registration, owner-turn cooldown, deterministic chance including 0/1 boundaries, per-battle activation cap, safe target selection/fallback, death-event de-duplication, and fail-closed catalog validation. These tests are authored and compile with the project, but PlayMode execution is NOT verified (job skipped).
- GitLab latest mirror pipelines all SUCCESS: Battle `3270754335` (pipeline SHA `be9af4df117a8842bab229d1cd13d141359878e8`), Progression `3270754410` (SHA `2bb760db6220905a1b442f272c2a73c52b81ffa5`), UI `3270754469` (SHA `10e9b87d4bb77fa397740cc0a633a643452ac6d2`). These are mirror validation pipelines, not Unity runtime tests.
- The current 30-creature catalog still has no authored passives. Do not invent passive data or balance. The event bus has per-owner state; the generated runtime uses the shared owner/target/death policy helpers. Runtime gameplay behavior still needs PlayMode/device validation.
- Next: strengthen tests for independent owners sharing the same passive ID and for failed effect application (no activation/cooldown consumption); inspect lifecycle ordering around passive-caused deaths and burn damage; keep catalog passives empty until design approval.
- main, the pinned baseline, and `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY` remain untouched. No APK/player build.


## 2027-01-01 — passive runtime regression coverage increment
- Added two generated PlayMode regression tests to ApplyPassiveBattleIntegration.py: independent cooldown/activation state for two owners sharing the same passive ID, and failed TryApply must not consume activation count or internal cooldown. RecordingContext now supports a configurable apply result.
- validate_ability_system.py now requires both test names and the failure-path harness markers. The live 30-creature catalog remains unchanged with empty passives[]; no passive design or balance was invented.
- GitHub Actions run #1335 (run ID 53123456401) failed at the Python py_compile step on the first attempt because the inserted C# string literal BattleStart was not escaped inside the Python generator. The quoting was corrected in commit fa4d3ff441183c0c86c29d284a6d87a61575a0ec; the generator has an explanatory regression-coverage comment (ce5b6758ef884887dd64f67cb4209ed9780e8ae3), and validator harness assertions were added in 4985d84f5446fe3818d7255dde9f7d09add18b6b.
- GitLab mirrors were updated on all three working branches. Pipelines 3271000946 (Battle, SHA 7c5394d24004c5d6e93e78ccac63a35bdc003ad1), 3271001024 (Progression, SHA 5b4c3e7d12354a5df6ed3ed730f470b320553ff1), and 3271001084 (UI, SHA 7d5b1e8e29f714583fb2ceed31b93ae72dad93ae) all SUCCESS. Job traces confirm Python py_compile, validate_ability_system.py, validate_gitlab_mirror.py and validate_story_system.py passed. These are static mirror checks only; no Unity compile or PlayMode execution was performed by GitLab.
- The GitHub Unity compile success from run #1333 predates these regression-test edits. A fresh GitHub Unity compile for the corrected generator/test source is not yet confirmed. PlayMode remains SKIPPED; the two new tests are authored, not executed. No APK/player build.
- Next: obtain a fresh GitHub static + Unity compile result for the corrected commit; then enable/execute PlayMode tests when a supported Unity license/runner is available. Continue review of damage/burn/death event ordering without changing semantics until tested.
- Protected Unity source, baseline branch and main remain untouched. No catalog passive entries, progression data or balance values changed.


## 2027-01-01 — GitLab regression-check rerun
- After mirroring the final validator assertions and worklog entries, all three GitLab branch pipelines passed again: Battle #3271004172 (commit 01fc97cbcf3f23eb7619d60f7afd2c06eb690086), Progression #3271004212 (commit 82f01fe912ff487d6dfce7dd34e053192ac71a6a), UI #3271004271 (commit 9ba9f2d0ce614f1d3b62d75e875c3c2a325748d4).
- Job traces explicitly confirm Python py_compile, ability validator PASS, mirror validator PASS and job success on all three branches. These checks validate Python/static mirror files only; they do not compile generated Unity C# or execute PlayMode.
- GitHub Actions #1335 remains the only run on the new regression-test edit and failed before the quote fix. No fresh GitHub Unity compile result is available yet; run #1333 compile success is from the prior source revision. Do not mark the new C# tests as compiled or executed.


## 2027-01-01 — final worklog mirror pipelines
- After the worklog synchronization, all three latest GitLab pipelines passed: Battle #3271006867 (SHA 468b3ae6d4884732acaa9e915b9c339eca49d986), Progression #3271006927 (SHA 8244ec0c0c097515529a4ff9d7e28d2153c9d40b), UI #3271006983 (SHA abe659477114ae5e9e163784b385d2b0bc190c07).
- Their job traces confirm Python py_compile, ability validator, mirror validator and job success. These are static mirror checks only; no Unity C# compile or PlayMode execution.


## 2027-01-01 — art pipeline and ATB localization follow-up
- Branch HEAD before this follow-up: `a47eb7efc0dfaef9e13d18304f7783008a558c69`.
- CI #1352 (`fc6d102c816c560af9a925ed7fe9fef3ee54a248`) completed successfully: static validation and Unity C# compile-only passed; APK and PlayMode were skipped.
- CI #1353 failed in the disposable-copy patch stage, before compilation. Root cause: `ApplyAtbCombatSystem.py` still expected/generated the English `SPD` caption after the UI source had been localized. This is a patch-chain anchor mismatch, not a Unity compile error.
- Fix in progress: align both ATB UI replacement strings with Russian `СКР.`; keep a validator that prevents English `SPD` from returning.
- Added/updated the creature artwork crosswalk and checks for the menu/arena/Fx art pipeline. Visual review of all assets, bestiary archive extraction, and in-device layout are still outstanding.
- APK remains intentionally deferred. No APK job was run; PlayMode was skipped.


## 2027-01-01 — approved starter roster aligned with game plan
- Used the uploaded canonical game plan (dated 2027-01-01) as the source of truth for the first 18 creatures and their proposed four-element distribution.
- Corrected catalog assignments: Pella Air→Water, Nox Fire→Air, Fenra Earth→Air. Other 15 starter assignments already matched.
- Added validator assertions for all 18 named starter creatures and exact distribution Fire 5 / Water 4 / Earth 5 / Air 4. This prevents accidental drift from the game plan.
- No rarity, role, stats, skills, summon probabilities, or non-starter creature data changed. APK was not requested or built.
- Next ordered task: audit combat mechanics and status-effect interactions against the plan (ATB, cooldowns, auto-battle ×2, Hack/Rewrite/Glitch/Network/Erase), then review summon/collection/runes and story chapter I. Keep all findings and fixes in the worklog.


## 2027-01-01 — combat signature-effect audit
- Compared the approved game-plan effects (Hack, Rewrite, Glitch, Network, Erase) with the current ability contract and runtime adapter.
- Current adapter supports Damage, Heal, Shield, BuffAttack, ApplyBurn, Freeze, Stun and Cleanse. DebuffAttack, Summon and area-target rules currently fail closed. None of the five named GLIKA signature effects is implemented as a distinct runtime contract yet.
- Added Battle/SPECIAL_EFFECTS_DESIGN.md with explicit semantics, target rules, duration/stacking requirements, deterministic testing and a safe implementation order. This is a design handoff, not a claim that the mechanics are implemented.
- Avoided editing Abilities/AbilityContract.cs and Abilities/PassiveEventBus.cs because PR #2 overlaps those paths. No protected Unity source changed. No APK build.
- Next: reconcile PR #2 ability-contract changes with current branch; then implement Hack/Rewrite without disturbing existing status effects. Glitch, Network and Erase follow in the documented order.


## Продолжение 01.01.2027 — координация PR #2
- Актуальный HEAD рабочей ветки на момент аудита: `15effed4b1a09b86cabe5738a36062d3a87b8120`.
- PR #2 остаётся открытым черновиком, не влит. Он пересекается с контрактом/исполнителем способностей, PassiveEventBus, генератором Summoning, боевой интеграцией, валидаторами и workflow. Поэтому не менять эти общие файлы до ответа Claude и согласования пересечений.
- CI #1356 на текущем HEAD: статическая проверка PASS и Unity 6.3 C# compile-only PASS на одноразовой копии. APK, Windows player и PlayMode пропущены; APK не собирался.
- Следующий шаг: согласовать PR #2, затем реализовать Взлом и Перезапись. Подробности: `Battle/PR2_COORDINATION_AUDIT_2027-01-01.md`.


## Дополнение 01.01.2027 — технические конфликты PR #2
- Полный diff PR #2 проверен. Это не узкий PR: затронуты battle ability/passive, генератор интеграции, каталог/миграция сохранений, экипировка по InstanceId, UI, art orchestration и CI workflow.
- Обнаружено несовпадение API PassiveEventBus: в нашей ветке используются CanTrigger и TryApply с полным PassiveEvent; PR заменяет это на IsRelevant и TryApply с target/magnitude. Новый генератор боя PR также отличается от нашей текущей реализации с deterministic RNG, owner policy и отложенной обработкой смертей.
- Основание PR — claude/review-fixes, а не текущая рабочая ветка. Слепое слияние небезопасно. PR оставлен открытым, его изменения не переносились.
- Следующее действие: дождаться статуса/границ работы Claude и затем выборочно согласовать совместимые изменения. Подробности добавлены в Battle/PR2_COORDINATION_AUDIT_2027-01-01.md.


## 2027-01-01 — ATB / status lifecycle continuation
- Рабочая ветка: `work/ui-responsive-increment13`, HEAD на момент аудита `9ffbf005f1accf922c43c19cd2dfce8d8b3277c0`; PR #3 уже был слит в main до этой работы. Main не изменялся.
- Проверен путь ATB → AdvanceTurn → PlayerAction/EnemyTurn → EndTurn, cooldown владельца, Burn/Stun/Freeze, босс и автобой. Это трассировка исходников, не игровой PlayMode-тест.
- Добавлен `Battle/ATB_TURN_LIFECYCLE_AUDIT_2027-01-01.md` с тест-матрицей: очередь, сброс шкалы, cooldown, эффекты, очистка, босс, пауза, ×2 и автобой.
- CI #1358: статическая проверка PASS и Unity 6.3 C# compile-only PASS. PlayMode, APK и Windows player пропущены. APK не собирался.
- Не менять Ability/Passive shared files до координации PR #2 с Claude. Следующий шаг — изолированные PlayMode тесты; пока продолжать независимый аудит. Защищённый Unity source и baseline не трогать.


## 2027-01-01 — призыв / коллекция / руны
- Проверены каталог из 30 бойцов, вероятности трёх свитков и стартовые 18 имён: все присутствуют, стихии Fire 5 / Water 4 / Earth 5 / Air 4.
- Вероятности BASIC 55/28/12/4,5/0,5%; RARE 70/25/5%; LEGENDARY 100%. Все таблицы = 10000 bps, у каждой ненулевой редкости есть пул.
- Руны: 24 предмета, 4 набора по 6 слотов; пороги 2/4/6 дают +5/+10/+15%. Прокачка +0..+15: x1,0..x2,5, стоимость 100..1500 золота. Уровень хранится по RuneId, поэтому одинаковые копии разделяют уровень.
- В CI есть FixRuneEquipNoOp.py после ApplyRuneSystem.py; он исправляет повторное надевание той же руны при нулевом количестве в инвентаре.
- Найдена ошибка локализации: названия рун, коды наборов, HP/ATK/DEF/SPD и RUNE DROP попадают в UI на английском. Описано в Battle/SUMMON_COLLECTION_RUNE_AUDIT_2027-01-01.md. UI/workflow пересекаются с PR #2 — до ответа Claude не редактировать общие файлы.
- Проверка исходников/данных, не PlayMode и не тест устройства. Следующий шаг после координации — локализовать отображение без переименования ID и добавить тесты сохранения/экипировки/бонусов/дропа. APK не собирать.


## 2027-01-01 — исправление сохранения сюжетной сцены
- Нашёл дефект: сцена AfterVictory/ChapterComplete помечалась просмотренной даже при ошибке `CampaignProgress.RecordVictory`.
- Исправил `ApplyStorySystem.py`: сюжет после победы запускается только если сохранение прогресса успешно. `validate_story_system.py` проверяет этот контракт.
- Изменены только story installer и validator; PR #2 эти файлы не затрагивает.
- CI #1361: static PASS, Unity compile отменён последующими push. Новый CI #1367 запущен на исправлении; результат ещё не подтверждён.
- Сюжетные тексты, ID, награды и save schema не менял. PlayMode/device/APK нет.


## 2027-01-01 — синхронизация трёх GitLab workstream
- Story save-gate fix и validator синхронизированы во все три GitLab-ветки без переписывания их истории.
- В Battle добавлены аудиты ATB/ходов и призыва/рун; в Progression — аудит призыва/рун; в UI — handoff по русской локализации рун. Обновлены Story handoff и три WORKLOG.
- Все три GitLab pipeline прошли: Battle 3271193868, Progression 3271193941, UI 3271195345.
- GitHub Actions #1370: static PASS и Unity 6.3 C# compile-only PASS. PlayMode, player и APK не запускались.
- PR #2 открыт Draft, ответа Claude нет. Пересекающиеся UI/ability/passive/workflow файлы не менялись. main, baseline и защищённый Unity source не трогать.

## 2027-01-02 — свитки и русские руны
- Исправлена двойная выдача свитков за первое прохождение. Теперь один свиток: обычный этап — BASIC, босс — RARE, финал — LEGENDARY.
- Руны, комплекты и журнал добычи показываются по-русски. Внутренние ID не менялись.
- Локально: патчи и валидаторы PASS, Unity 6.3 compile PASS. APK собран: `Builds/Android/GLIKA-SUMMONERS.apk`. PlayMode и телефон ещё не проверялись.
- Для полной игры ещё не сделаны: фирменные эффекты Взлом/Перезапись/Глитч/Сеть/Стирание, пассивки в каталоге, сюжет глав 2–3.

## 2027-01-02 — локальный APK после Matrix-арта
- Локально собран Android APK с новыми картинами Matrix: `Builds/Android/GLIKA-SUMMONERS.apk`, 49 457 608 байт, пакет `com.glika.summoners`, ARM64.
- В player попали 43 существа и новые фон/значки магазина. PlayMode и установка на телефон ещё не проверялись.

## 2027-01-02 — главы II–V по спецификации сетки
- Этапы 6–28 взяты только из спецификации владельца: 23 этапа, кредиты и ядра, диалоги дословно. Старые этапы Echo 6–15 сняты. Глава I остаётся боем Echo.
- Данные: `GLIKA-SUMMONERS-PATCHES/Data/TzGridCampaign.v1.json`. Установщик: `ApplyTzGridCampaign.py`. Проверка: `validate_tz_grid_campaign.py`.
- Кредиты хранятся как кредиты, ядра — в сохранении кампании с миграцией до версии 7. Повтор этапа награду не выдаёт. Erase открывается после этапа 11.
- Числа и тексты, которых нет в спецификации, не заполнялись в данных этапов. PlayMode недоступен: статическая проверка и Unity compile не являются прохождением этапов. APK не собирался. Коммита не было.
- 02.01.2027 независимый аудит отклонил главы II–V. Исправлены русские имена этапов, говорящих, концовок и кнопок; HUD глав II–V показывает кредиты. Шаг 12 NOT DONE: этапы 6–28 в PlayMode не проходились. Концовка C по-прежнему 18 ядер против 21.
- 02.01.2027 второй аудит снова отклонил работу. Убраны выдуманные runtime-числа: клетки патруля, клетки Глитча, волна каждый ход, рывок Импульса на 1 клетку, missNext, автосмена фаз боссов. Этап 6 делит 50% урона во время боя 2 хода. Кнопки умений русские. Мини-босс этапа 20 — Плавун, этап — Свалка. На карте глав II–V видны ядра. Пробелы без чисел владельца остаются открытыми.
- 02.01.2027 владелец закрыл недостающие числа, затем прислал TZ2. В JSON, runtime и валидатор внесены HP глав 35/40/45/50, стоимости и уровни умений, расстановки TZ2, мягкие лимиты ходов, жёсткий провал только III-5 и V-3, скрытые ядра до 21, концовка C при 21 ядре и всех умениях 3. II-1 самоуничтожение через 2 хода. II-3 поле 8x3, мост (2,2)..(7,2). Шаг 12 NOT DONE: этапы не игрались. APK не собирался.
- 02.01.2027 аудит отклонил runtime глав II–V. Runtime переписан: одно действие за ход, без кнопки ЖДАТЬ, кнопки умений гаснут без энергии, клоны копируют умение этапа, Импульс использует ignoreCells, Перезапись возвращает щит, Стирание снимает баффы и щиты по уровню. Пробелы владельца не заполнялись: старт II-3, HP дронов II-6/V-5, координаты турелей провала V-3, маршруты патрулей вне II-2. Шаг 12 NOT DONE.
- 02.01.2027 второй аудит после переработки снова отклонил работу. Исправлены: Стирание сначала бьёт щит/реген врага, V-3 реген останавливается, Перезапись II-4 держит щит снятым ходы 2–3, провал II-4 после 4 ходов, клоны ходят на 1 клетку, дроны IV-5 призываются, III-4 можно закрыть после таймера, турели провала V-3 без координат не бьют, Импульс на II-3 снова обязателен для лимита 5 ходов. Смена типа урона помечена как пробел: числа владелец не задал. Шаг 12 NOT DONE.
- 02.01.2027 последний аудит снова отклонил главы II–V. Исправлены только оставшиеся расхождения ТЗ: провал V-3 закрывает этап как поражение после появления 3 турелей без выдуманных координат; Сеть на V-3 связывает только двух дронов и не связывает турель; скрипт HP 46/40/36/26/26 применяется только если Глитч был на турели, иначе берётся фактический урон CSV; ложный пробел III-5 про pathLength 8 снят, манхэттен (1,2)->(8,3) равен 8. Пробелы владельца не заполнялись: дальность умений, старт II-3, HP призывов II-6/V-5, координаты турелей провала V-3, маршруты патрулей, числа смены типа урона, раскладки штрафных появлений. Шаг 12 NOT DONE: этапы не игрались. APK не собирался.
- 02.01.2027 аудит снова отклонил V-3: Сеть закрывала шаг головоломки даже если связано меньше двух дронов. Теперь puzzleStep становится 3 только если живых связанных дронов >= 2. Валидатор падает, если шаг может пройти при меньшем числе. Шаг 12 NOT DONE. APK в этом проходе не пересобирался. Ранее, 02.01.2027 17:14, APK всё же был пересобран: Builds/Android/GLIKA-SUMMONERS.apk, versionCode 9 / 1.0.9.
- 02.01.2027 аудит снова отклонил долю урона Сети. Доля теперь идёт другим связанным целям на всех этапах, где используется Сеть, включая V-3. IV-4 берёт процент текущего уровня Сети: L1 50%, L2 65%, L3 75%, а не всегда 50. Валидатор падает, если доля есть только на II-1 или если IV-4 игнорирует уровень Сети. Шаг 12 NOT DONE. APK не пересобирался.
- 02.01.2027 Перезапись больше не даёт глобальный +50% входящего урона. Этот бонус остаётся только на этапах, где владелец задал rewriteDamageTakenPct: II-4 и V-3. Шаг 12 NOT DONE. APK не пересобирался.
- 02.01.2027 аудит снова отклонил Сеть. Самоуничтожение после таймера Сети осталось только на II-1. На V-3 Сеть длится по уровню и только делит урон. На IV-4 цель — связать три щита и делить урон, без самоуничтожения. Доля IV-4 начинается только после связи всех трёх щитов. Доля урона идёт через щит и HP, как обычный удар. Шаг 12 NOT DONE. APK не пересобирался.
- 02.01.2027 таймер Сети теперь тикает в конце раунда после действий врагов. На II-1 самоуничтожение происходит в конце второго связанного хода, после хода дронов. На III-6 связь клонов с боссом снимается, когда Сеть заканчивается. Шаг 12 NOT DONE. APK не пересобирался.
- 02.01.2027 клоны V-2 копируют Маскировку, но по TZ2 ходят на 1 клетку и бьют с дистанции 1. Они больше не уходят в Маскировку каждый ход и не пропускают удар. На III-6 урон клона идёт боссу только пока Сеть активна и этот клон ещё связан. Если связанные клоны погибли, clonesLinked снимается сразу. Позже призванный клон старую связь не наследует. Шаг 12 NOT DONE. APK не пересобирался.
- 02.01.2027 владелец закрыл оставшиеся пробелы глав II–V. Радиусы умений манхэттен: Перезапись 3, Глитч 2, Сеть 4, Стирание 2, Маскировка 0, базовая атака 1. II-3 старт (1,2), выход (8,2). Дроны Смотрителя HP 6 урон 2, Архитектора HP 8 урон 3, по 2 каждые 2 хода, максимум 2, клетки (9,2) и (9,6). Провал V-3: в начале хода 6 турели (8,1), (8,5), (5,6), затем этап закрывается как поражение. Маршруты III-5 и V-4 заданы. Типы урона Ф/Э: Инверсия, смена полярности, ускоренная полярность. Стартовый тип игрока владелец не назвал: взят Ф, потому что базовая атака 4 в этом каноне физическая и при Инверсии становится 3. Штраф II-3: турель (8,3). Закрытые пункты убраны из ownerGaps. Валидаторы PASS. Шаг 12 NOT DONE: этапы не игрались. PlayMode не запускался. APK не пересобирался. Коммита не было.
- 02.01.2027 PlayMode нашёл две runtime-ошибки. Клетки больше не делятся: шаг игрока не входит на занятую клетку, враг и босс не входят на клетку игрока, Импульс не садится на юнита. Если враг рядом, он бьёт. Этап 9 после Перезаписи закрыт в PlayMode. На этапах 11 и 27 босс стоял рядом, не на клетке игрока, HP босса падало. Этап 11 в этом PlayMode не закрыт, Стирание не открылось. Этап 27 не закрыт, фазы 40–21 и <=20 не подтверждены. Полный проход 6–28 не заявляется. Валидаторы PASS. APK не пересобирался. Коммита не было.

- 02.01.2027 продолжен PlayMode глав II–V. Закрыты этапы 10, 12, 13, 15, 16, 18, 19, 20, 23, 26. Этап 28 открыт тестовой разблокировкой и закрыт выбором концовки, это не проход Архитектора. Этапы 11, 14, 17, 21, 22, 24, 25, 27 в этом PlayMode не закрыты. Смотритель не убит, Стирание после живого прохождения этапа 11 не подтверждено. Архитектор снижен только до 52 HP, фазы 40–21 и <=20 не достигнуты. Полный проход 6–28 не заявляется. Шаг 12 NOT DONE.
- PlayMode нашёл runtime-ошибку V-3: Перезапись ставила боевой откат, потому что этап final_puzzle не считался головоломкой. Откат для V-3 снят, как у обычной головоломки. Числа боя не менялись.
- Безопасная правка вида: HP над юнитами, камера чуть выше для читаемости, кнопки сетки крупнее, примитивный пол и линии рун спрятаны, чтобы не спорить с ареной владельца. PNG владельца не менялись, новая графика персонажей не создавалась, 3D не начиналось. На телефоне вид ещё не смотрели.
- Валидаторы PASS. APK не пересобирался. Коммита не было.

- 02.01.2027 продолжен PlayMode оставшихся этапов 11, 14, 17, 21, 22, 24, 25, 27. Числа боя владельца не менялись. Коммита, push и APK не было. PNG владельца не менялись.
- PlayMode нашёл две runtime-ошибки. Маскировка L1 спадала в конце хода применения, поэтому удар в спину на следующем ходе был невозможен. Теперь длительность Маскировки не списывается в ход применения, как у окна Перезаписи. Доля урона Сети считалась после поглощения щитом и на IV-4 часто становилась 0. Доля теперь берётся от входящего удара и по-прежнему идёт через щит/HP цели.
- Этап 14 закрыт в PlayMode после исправления Маскировки: stealthAfterCast=1, этап пройден.
- Этап 11 не закрыт. Стирание закрыто до победы. Бой шёл Перезаписью, Сетью и Глитчем. Щит снимался на окно Перезаписи, HP Смотрителя падало 40→32, фазы 24–13 и ≤12 не достигнуты. Игрок погибал. Это конфликт ТЗ: слабость этапа — Стирание щита, но Стирание открывается только после этой победы. Обходные числа не вводились.
- Этап 17 не закрыт. Сеть связывала клонов, HP Копировщика минимум 45 в последнем прогоне. Стирание в тесте было открыто флагом, живой победы этапа 11 не было.
- Этап 21 не закрыт. Сеть связывала все три щита, доля урона начинала снимать щиты, этап не закрыт, игрок погибал.
- Этап 22 не закрыт. Перезапись применялась, HP Плавуна-старшего минимум 36, игрок погибал.
- Этап 24 не закрыт. Маскировка держалась на следующий ход, Импульс через турель и удар в спину в этом PlayMode не завершили этап.
- Этап 25 не закрыт. Перезапись прошла, за 5 ходов Глитч турели, Сеть двух дронов и Стирание регена не успевают при одном действии за ход, старте (1,3) и радиусах владельца. Жёсткий провал V-3 сработал. Числа не менялись.
- Этап 27 не закрыт. Стирание сняло щит 12, HP Архитектора минимум 44. Фазы 40–21 и ≤20 не достигнуты, ярость не подтверждена. Стирание в этом прогоне стояло тестовым флагом, не после живой победы этапа 11.
- Валидаторы PASS. Полный проход 6–28 не заявляется. Шаг 12 NOT DONE.
