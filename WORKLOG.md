# GLIKA: SUMMONERS — WORKLOG

## Назначение ветки
Отряд, состав команды и передача принадлежащих игроку бойцов в боевую систему

## Правила
- Unity 6.3 (6000.3.0f1); не изменять main и защищённую исходную папку Unity напрямую.
- Изменения вносить через патчи/временные копии.
- APK запускать только по явной просьбе; готовым считать только проверенный артефакт.
- Перед работой сверять журнал с фактическим состоянием ветки и CI.

## Общий backlog
1. Довести проверки призыва и передачи бойцов в бой.
2. Призыв: портал, анимация раскрытия и появления существа, эффекты по редкости, звук.
3. Полноценные модели существ вместо кубов и шаров.
4. Анимации idle, movement, attack, hit, cast/skill, death/summon.
5. Проверить риги, материалы, Animator Controllers, масштаб и производительность Android.

## Контрольная точка
2026-12-28: изменения призыва/звёздности находятся также в GitLab feature/summoners-progression; Unity compile/runtime ещё не подтверждены. Последний известный GitHub Actions run 52229970021 (ветка claude/review-fixes) был queued после исправления валидатора; перепроверить актуальный статус и наличие APK artifact. Этот журнал не подтверждает, что код уже синхронизирован в эту ветку.


## 2026-12-28 — battle skill validation and six-branch synchronization
- User explicitly authorized necessary Unity source changes and the next APK build; do not request or merge into `main`. Keep six working branches active.
- GitHub `claude/review-fixes`: run 604 (52231196513) passed static validation but Android build stopped before Unity compilation because GameCI semantic versioning detected a dirty worktree. Root cause: `ApplySummonCinematics.py` wrote its insertion into the tracked patch UI file instead of the disposable Unity copy. Corrected the patch to modify only `GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs`.
- Run 605 (52232871997) exposed that the runtime panel is installed under `Scripts/Summoning`, not `Scripts/UI`; corrected the target path.
- Run 606 (52232944291): static validation success, but Android job skipped because this commit did not include `[build-apk]`. No APK produced.
- Added catalog skill target-rule enforcement in `ApplySummoningSystem.py`: Heal must use `AllyLowestHpRatio`; Shield/Buff must use `SelfOrAlly`; Damage/ApplyBurn/Freeze/Stun must use `EnemySingle`. Unsupported combinations now fail visibly instead of silently selecting an arbitrary target. Added floating feedback and impact visuals for Shield and Buff.
- Run 607 (52233431268): all static project, generated C# syntax, Unity project, summon catalog and fighter handoff checks passed; Android job skipped (no `[build-apk]` marker). No APK produced.
- Synced the focused skill target-rule changes to GitHub `feature/summoners-parallel-1`, `feature/summoners-parallel-2` and GitLab `feature/summoners-ui`, `feature/summoners-battle`, `feature/summoners-progression` without replacing their branch-specific modules.
- GitLab validation pipelines created: UI 3254312935, battle 3254312990, progression 3254313064; statuses were created/queued at journal update, poll before claiming results.
- Next: verify all three GitLab pipeline results; continue battle execution tests (damage, healing, shield, buff, burn, freeze, stun, cooldown, invalid target and turn handoff); audit InstanceId squad-to-combatant transfer and per-instance stats/health; only then trigger a new Android ARM64 build with `[build-apk]` and preserve the verified APK artifact.
- Unity source and protected source folder remain untouched so far; current Unity changes are applied to disposable CI copies. User has now explicitly allowed direct Unity changes if needed, but `main` remains prohibited.
