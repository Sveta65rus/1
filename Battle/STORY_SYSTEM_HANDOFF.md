# GLIKA: SUMMONERS — Chapter 1 story runtime handoff

Date: 2027-01-01  
Implementation scope: data-driven Russian story overlay for the first five campaign stages.

## Trigger map
| Stage | Trigger | Scene |
|---|---|---|
| 1 | BeforeFirstBattle | Пробуждение |
| 1 | AfterVictory | Первый узел открыт |
| 3 | BeforeFirstBattle | Осколки памяти |
| 4 | BeforeFirstBattle | Ложный рассвет |
| 5 | BeforeFirstBattle | Нулевой страж |
| 5 | ChapterComplete | Первый слой симуляции |

## Runtime rules
- Dialogue appears before combat or after victory, never during an active turn.
- Continue advances one line; Skip closes the scene.
- Completed/skipped scenes are recorded with stable PlayerPrefs event keys.
- Stage IDs, enemy IDs, rewards, campaign unlocks and save schema remain unchanged.
- Replay does not repeat scenes already marked as seen.
- Chapter completion temporarily hides the continue button and restores it when dialogue closes.
- UI uses a dark translucent GLIKA Matrix panel and neon-green accents.
- No new art, audio or package dependency is introduced.

## Validation boundary
- Static checks cover six events, Russian text, unique IDs and installer anchors.
- Unity C# compile is required before claiming compile success.
- In-Unity interaction, mobile safe-area layout and device rendering remain unverified until separately tested.
- No APK build is part of this increment.
- Protected Unity source is read-only; generated files go only into the disposable CI project.


## 2027-01-01 — CI result
- GitHub Actions run #1288: static validation passed and Unity C# compile-only passed.
- PlayMode and device rendering have not been tested; Android APK was not requested or built.
- The same patch, catalog and validator passed all three GitLab workstream pipelines: 3270644660, 3270644744 and 3270644815.
