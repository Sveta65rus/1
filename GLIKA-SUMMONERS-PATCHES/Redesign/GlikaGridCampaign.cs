using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    [Serializable] public sealed class TzGridRoot
    {
        public int schemaVersion, stageCount, gridStageFirst, gridStageLast;
        public int playerHpBase, playerHpPerChapter, playerEnergyMax, playerEnergyPerTurn, basicAttack;
        public int eraseLockedUntilStage, attackRange, stepCells, defaultAttackRange, turretAttackRange, patrolChaseCells;
        public int endingCRequiresCores, endingCRequiresAllSkillsLevel, interceptL3CreditPerProc;
        public int puzzleRewriteCost, puzzleGlitchCost, puzzleNetCost, puzzleEraseCost, switchRewriteCost;
        public int rewriteRadius, glitchRadius, netRadius, eraseRadius, stealthRadius;
        public int inversionEveryTurns, inversionDurationTurns, inversionAttack, inversionCooldown;
        public int polarityEveryTurns, polarityResistPct, polarityVulnPct;
        public int acceleratedPolarityDamage, acceleratedPolarityRadius;
        public int patrolSpeed, patrolPauseTurns, patrolConeRadius, patrolConeAngle;
        public bool interceptPassive, stepOrthogonal, attackOrthogonal, softTurnLimits, deathRetriesStage;
        public bool skillRadiusManhattan, impulseSelf, interceptPassiveNoTarget;
        public string playerStartDamageType, playerStartDamageTypeNote, damageTypePhysical, damageTypeEnergy;
        public TzChapterHp[] playerHpByChapter;
        public TzSkillUpgrade[] skillUpgrade;
        public TzSkillCost[] skillCosts;
        public TzSkillLevel[] skillLevels;
        public string[] skills;
        public TzCoreChecksum[] coreChecksumByChapter;
        public TzGridChapter[] chapters;
        public TzGridScene[] scenes;
        public TzGridEnding[] endings;
        public TzGridStage[] stages;
        public int[] hardFailStages;
        public string[] ownerGaps;
    }

    [Serializable] public sealed class TzChapterHp { public int chapter, hp; }
    [Serializable] public sealed class TzSkillUpgrade { public int from, to, cores, credits; }
    [Serializable] public sealed class TzSkillCost { public string skill; public int cost; }
    [Serializable] public sealed class TzSkillLevel
    {
        public string skill;
        public int level, rangeCells, ignoreCells, turns, chancePct, cooldown, splashPct, stealEnergy, stealCredits, removeCount, radius;
        public bool manhattan, self, movement, passive;
    }
    [Serializable] public sealed class TzCoreChecksum { public int chapter, cores; }
    [Serializable] public sealed class TzGridChapter
    {
        public int id, startStage, endStage, unlockAfterStage;
        public string title;
    }
    [Serializable] public sealed class TzGridScene
    {
        public string eventId, trigger, sceneTitleRu;
        public int stageNumber;
        public bool oncePerStage;
        public TzGridLine[] lines;
    }
    [Serializable] public sealed class TzGridLine { public string speakerNameRu, textRu; public bool glikaSignal; }
    [Serializable] public sealed class TzGridEnding
    {
        public string id, choice, result;
        public int requiresAllSkillsLevel, requiresCores;
    }
    [Serializable] public sealed class TzCell { public int x, y; public string name; }
    [Serializable] public sealed class TzPatrolRoute { public int x, y, toX, toY; }
    [Serializable] public sealed class TzEnemySpec
    {
        public string kind, copiesSkill, damageType;
        public int hp, dmg, shield, range, regen, x, y;
        public bool @static, copiesOneSkill;
    }
    [Serializable] public sealed class TzWaveSpec { public TzEnemySpec[] enemies; }
    [Serializable] public sealed class TzPhaseSpec
    {
        public int order, shield, summonCount, erasePlayerBuffsEveryTurns, dmg;
        public int hpFrom, hpTo, missChancePct, summonEveryTurns, explodeDmg, summonHp, summonDmg, summonMax;
        public string summonKind;
        public bool rage, clones, rewriteChangesPlayerDamageType, clonesExplode, aoe;
        public bool typeChange, glitchOnPlayer, doubleAttackEveryOtherTurn;
    }
    [Serializable] public sealed class TzGoalSpec
    {
        public string skill;
        public int bindCount, splashPct, selfDestructTurns, backstabMultiplier, crossCells, exitInTurns, sharePct;
        public bool waitSelfDestruct, reachExit, avoidVisionCone, crossBridge;
        public bool rewriteDamageToOpposite, shieldBecomesVulnerable, clonesLoseTarget;
        public bool dashThroughObstacle, rewriteEachSwitchToNeededType, impulseShortensPath;
        public int impulseShortenCells;
        public string[] sequence;
    }
    [Serializable] public sealed class TzGridStage
    {
        public int n, ch, credits, cores;
        public int visionRadius, visionAngle, stealthClearsAggroTurns;
        public int bridgeCells, glitchChancePct, glitchMissTurns;
        public int surviveTurns, hallCells, laserCount, laserDmgPerTurn, laserCycleTurns;
        public int puzzleTurns, switches, escapeTurns, cloneHp, cloneEveryTurns, cloneMax, cloneDmg;
        public int pressCount, pressDmg, pressCycleTurns, interceptChancePct, interceptStealEnergy;
        public int damageTypeChangeEveryTurns, summonCount, goalTurns, pathLength, pathSteps;
        public int fieldW, fieldH, startX, startY, exitX, exitY, hallY, bridgeY, bridgeX0, bridgeX1;
        public int laserOnTurns, laserOffTurns, rewriteOffTurns, rewriteDamageTakenPct;
        public int failRestoreShield, failDamageBonus, playerHpStart, scriptedNoDamageTurn;
        public int summonHp, summonDmg, summonMax, summonEveryTurns, penaltyAfterTurns, failSpawnAtTurn;
        public int inversionEveryTurns, inversionDurationTurns, inversionAttack, inversionCooldown;
        public int polarityEveryTurns, polarityResistPct, polarityVulnPct;
        public int acceleratedPolarityDamage, acceleratedPolarityRadius;
        public string title, kind, laserCycle, summonKind, hiddenCore, copiesSkill;
        public string inversionNameRu, polarityNameRu;
        public bool unlockErase, bossHintIsThisDialogue, noReward, glitchGuaranteed;
        public bool softTurnLimit, hardFail, impulseRequiredForTurnLimit, coreRequiresTurnLimit;
        public bool laserOnAtTurn1, undetectedNeverEnteredCone, noDamageHpNeverDecreased;
        public bool startGap, exitIsBridgeEnd, summonHpGap, failTurretCoordsGap, damageTypeGap;
        public bool summonAtBossTurnStart, failSpawnBeforePlayer;
        public TzEnemySpec[] enemies, failEnemies, penaltyEnemies;
        public TzWaveSpec[] waves;
        public TzPhaseSpec[] phasesInOrder, phases;
        public TzGoalSpec goal;
        public TzCell[] glitchCells, summonPositions, switchesPos, pressCells;
        public TzPatrolRoute[] patrols;
        public int[] waveStartTurns, laserCells, safeCells, pressHitTurns;
        public int[] bossAttackTurns, turretAttackTurns, droneAttackTurns, playerHpAfterTurns;
        public string[] weakness, switchOrder;
    }

    public sealed class GlikaGridCampaign : MonoBehaviour
    {
        private sealed class Unit
        {
            public string kind, copiesSkill, damageType;
            public int hp, maxHp, dmg, shield, savedShield, range, missTurns, regen, x, y, facingX, facingY;
            public int routeIndex, pauseTurns, chaseLeft, homeX, homeY, toX, toY, rewriteLeft, rewriteAppliedTurn, stealthTurns;
            public bool alive = true, hasDamage, hasShield, bound, isStatic, rewritten, unspecifiedHp, unspecifiedPos, hasRoute, buff = true, regenBuff;
        }

        private static GlikaGridCampaign active;
        private TzGridRoot data;
        private TzGridStage stage;
        private Action<bool> finished;
        private readonly List<Unit> foes = new List<Unit>();
        private readonly List<Button> skillButtons = new List<Button>();
        private Text hud, log, gap;
        private int playerHp, playerMax, energy, turn, px, py, facingX = 1, facingY;
        private int stealthTurns, stealthAppliedTurn, bindTimer, surviveLeft, puzzleLeft, puzzleStep, switchesOn;
        private int wave, selectedSkill, phaseOrder, pendingPhase, cloneTimer, rewriteCd, playerMissTurns;
        private int damageTaken, startHp, pressTurnApplied, invertLeft, invertCd, playerAttack;
        private bool playerBuff = true, clonesLinked, damageTypeRewritten, playerDamageTypeChanged;
        private bool endingChosen, mirrorStealth, mirrorImpulse, mirrorBackstab, enteredCone, missedSoft, puzzleFailed;
        private bool grantStageCore = true, hiddenEligible = true, usedImpulse, netGoalStarted, killWithoutNetNoted, ii4FailApplied, regenStopped, v3GlitchOnTurret;
        private bool ii3PenaltySpawned, v3FailSpawned;
        private string playerDamageType = "physical";

        public static bool IsGridStage(int stageNumber) => stageNumber >= 6 && stageNumber <= 28;

        public static void Play(Transform parent, int stageNumber, Action<bool> onDone)
        {
            if (active != null) return;
            var go = new GameObject("GLIKA Grid Campaign", typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero; rect.offsetMax = Vector2.zero;
            active = go.AddComponent<GlikaGridCampaign>();
            active.finished = onDone;
            active.Begin(stageNumber);
        }

        private void Begin(int stageNumber)
        {
            var asset = Resources.Load<TextAsset>("GLIKA_TzGridCampaign");
            data = asset == null ? null : JsonUtility.FromJson<TzGridRoot>(asset.text);
            stage = FindStage(stageNumber);
            if (data == null || stage == null) { Close(false); return; }
            playerMax = stage.playerHpStart > 0 ? stage.playerHpStart : HpForChapter(stage.ch);
            playerHp = playerMax;
            startHp = playerHp;
            energy = data.playerEnergyMax;
            turn = 1; wave = 0; phaseOrder = 1; pendingPhase = 0; selectedSkill = 0;
            px = stage.startX > 0 ? stage.startX : 1;
            py = stage.startY > 0 ? stage.startY : 1;
            surviveLeft = stage.surviveTurns;
            puzzleLeft = stage.puzzleTurns;
            damageTaken = 0; enteredCone = false; missedSoft = false; puzzleFailed = false;
            grantStageCore = true; hiddenEligible = true; usedImpulse = false;
            stealthTurns = 0; stealthAppliedTurn = 0; bindTimer = 0; rewriteCd = 0; cloneTimer = 0; playerMissTurns = 0;
            puzzleStep = 0; switchesOn = 0; mirrorStealth = false; mirrorImpulse = false; mirrorBackstab = false;
            netGoalStarted = false; killWithoutNetNoted = false; pressTurnApplied = 0;
            ii4FailApplied = false; regenStopped = false; v3GlitchOnTurret = false;
            ii3PenaltySpawned = false; v3FailSpawned = false;
            invertLeft = 0; invertCd = 0;
            playerDamageType = string.IsNullOrEmpty(data.playerStartDamageType) ? "physical" : data.playerStartDamageType;
            playerAttack = data.basicAttack;
            playerBuff = true; clonesLinked = false; damageTypeRewritten = false; playerDamageTypeChanged = false;
            foes.Clear();
            skillButtons.Clear();
            BuildUi();
            NoteGaps();
            if (stage.kind == "dialogue")
            {
                Write(stage.bossHintIsThisDialogue ? "Подсказка босса — этот диалог." : "Этап без врагов.");
                Win();
                return;
            }
            if (stage.kind == "epilogue")
            {
                ShowEndingChoice();
                return;
            }
            SpawnStartOfRound();
            ApplyPhaseStart();
            Refresh();
        }

        private int HpForChapter(int chapter)
        {
            if (data.playerHpByChapter != null)
                foreach (var row in data.playerHpByChapter)
                    if (row != null && row.chapter == chapter) return row.hp;
            return data.playerHpBase;
        }

        private TzGridStage FindStage(int n)
        {
            if (data == null || data.stages == null) return null;
            foreach (var item in data.stages) if (item != null && item.n == n) return item;
            return null;
        }

        private void SpawnStartOfRound()
        {
            if (stage.n == 25 && puzzleFailed && !v3FailSpawned && turn >= (stage.failSpawnAtTurn > 0 ? stage.failSpawnAtTurn : 6))
            {
                AddSpecs(stage.failEnemies, false);
                v3FailSpawned = true;
                Write("Головоломка провалена. Появились 3 турели на (8,1), (8,5) и (5,6).");
                Close(false);
                return;
            }
            if (stage.enemies != null && foes.Count == 0) AddSpecs(stage.enemies, false);
            if (stage.n == 8 && missedSoft && !ii3PenaltySpawned && stage.penaltyEnemies != null)
            {
                AddSpecs(stage.penaltyEnemies, false);
                ii3PenaltySpawned = true;
                Write("Лимит 5 ходов превышен. Турель появилась на (8,3).");
            }
            if (stage.waves == null || stage.waveStartTurns == null) return;
            for (int i = 0; i < stage.waves.Length && i < stage.waveStartTurns.Length; i++)
            {
                if (stage.waveStartTurns[i] != turn) continue;
                if (i < wave) continue;
                AddSpecs(stage.waves[i].enemies, false);
                wave = i + 1;
                Write("Волна " + wave + " вышла в начале хода.");
            }
        }

        private void AddSpecs(TzEnemySpec[] specs, bool unspecifiedPos)
        {
            if (specs == null) return;
            int patrol = 0;
            foreach (var spec in specs)
            {
                if (spec == null || spec.hp <= 0) continue;
                var unit = MakeUnit(spec);
                unit.unspecifiedPos = unspecifiedPos || (spec.x <= 0 && spec.y <= 0);
                if (spec.kind == "patrol" && stage.patrols != null && patrol < stage.patrols.Length)
                {
                    var route = stage.patrols[patrol++];
                    unit.x = route.x; unit.y = route.y;
                    unit.homeX = route.x; unit.homeY = route.y;
                    unit.toX = route.toX; unit.toY = route.toY;
                    unit.hasRoute = true;
                    unit.facingX = Math.Sign(route.toX - route.x);
                    unit.facingY = Math.Sign(route.toY - route.y);
                    if (unit.facingX == 0 && unit.facingY == 0) unit.facingX = 1;
                }
                else if (spec.kind == "patrol")
                {
                    unit.hasRoute = false;
                    unit.homeX = spec.x; unit.homeY = spec.y;
                }
                if (string.IsNullOrEmpty(unit.copiesSkill) && spec.kind == "clone")
                    unit.copiesSkill = stage.copiesSkill;
                foes.Add(unit);
            }
        }

        private static Unit MakeUnit(TzEnemySpec spec)
        {
            int range = spec.range > 0 ? spec.range : (spec.kind == "turret" ? 3 : 1);
            return new Unit
            {
                kind = spec.kind, copiesSkill = spec.copiesSkill, hp = spec.hp, maxHp = spec.hp,
                dmg = spec.dmg, hasDamage = spec.dmg > 0, shield = spec.shield, savedShield = spec.shield,
                hasShield = spec.shield > 0, range = range, regen = spec.regen, regenBuff = spec.regen > 0, x = spec.x, y = spec.y,
                isStatic = spec.@static || spec.kind == "turret", facingX = -1,
                damageType = string.IsNullOrEmpty(spec.damageType) ? DefaultDamageType(spec.kind) : spec.damageType
            };
        }

        private void ApplyPhaseStart()
        {
            if (stage.n == 11)
                Write("Фаза 1: щит. Дроны призываются в начале хода босса каждые 2 хода.");
            if (stage.n == 22)
            {
                SummonAt(stage.summonPositions, "drone");
                Write("Плавун-старший призвал дронов HP 6 урон 2.");
            }
            if (stage.n == 27)
            {
                var boss = FirstOf("Архитектор");
                if (boss != null) { boss.shield = 12; boss.hasShield = true; boss.savedShield = 12; }
            }
        }

        private void SummonBossTurnStart()
        {
            if (stage.n != 11 && stage.n != 27) return;
            if (stage.n == 11 && phaseOrder != 1) return;
            if (stage.n == 27 && phaseOrder != 1) return;
            int every = stage.summonEveryTurns > 0 ? stage.summonEveryTurns : 2;
            if (every <= 0 || turn % every != 0) return;
            int max = stage.summonMax > 0 ? stage.summonMax : 2;
            if (CountKind("drone") >= max)
            {
                Write("Оба слота дронов заняты. Призыв пропущен.");
                return;
            }
            SummonAt(stage.summonPositions, "drone");
            Write(stage.n == 11 ? "Смотритель призвал дронов HP 6 урон 2." : "Архитектор призвал дронов HP 8 урон 3.");
        }

        private void SummonAt(TzCell[] cells, string kind)
        {
            if (cells == null) return;
            int hp = stage.summonHp;
            int dmg = stage.summonDmg;
            if (stage.n == 22) { hp = 6; dmg = 2; }
            int max = stage.summonMax > 0 ? stage.summonMax : 2;
            foreach (var cell in cells)
            {
                if (cell == null) continue;
                if (CountKind(kind) >= max) break;
                if (Occupied(cell.x, cell.y)) continue;
                foes.Add(new Unit
                {
                    kind = kind, hp = hp, maxHp = hp, dmg = dmg, hasDamage = dmg > 0,
                    range = 1, x = cell.x, y = cell.y, unspecifiedHp = hp <= 0, alive = true, facingX = -1,
                    damageType = "physical"
                });
            }
        }

        private bool Occupied(int x, int y)
        {
            foreach (var foe in foes)
                if (foe.alive && foe.x == x && foe.y == y) return true;
            return px == x && py == y;
        }

        private static string DefaultDamageType(string kind)
        {
            if (kind == "Плавун" || kind == "Плавун-старший" || kind == "shield") return "physical";
            return "";
        }

        private static string TypeLabel(string type)
        {
            return type == "energy" ? "Э" : "Ф";
        }

        private static string OppositeType(string type)
        {
            return type == "energy" ? "physical" : "energy";
        }

        private void BuildUi()
        {
            GlikaUi.Panel(transform, 960, 443, 1920, 886, new Color32(0, 0, 0, 220), GlikaUi.Line, 0);
            hud = GlikaUi.Label(transform, "", 960, 36, 1760, 36, 20, Color.white);
            log = GlikaUi.Label(transform, "", 960, 800, 1760, 40, 18, GlikaUi.GoldText);
            gap = GlikaUi.Label(transform, "", 960, 848, 1760, 32, 15, GlikaUi.Grey);
            Make("ВЛЕВО", 180, 742, () => Step(-1, 0));
            Make("ВПРАВО", 420, 742, () => Step(1, 0));
            Make("ВВЕРХ", 660, 742, () => Step(0, 1));
            Make("ВНИЗ", 900, 742, () => Step(0, -1));
            Make("АТАКА", 1140, 742, Attack);
            skillButtons.Add(Make("Сеть", 180, 662, () => Use("Net")));
            skillButtons.Add(Make("Маскировка", 420, 662, () => Use("Stealth")));
            skillButtons.Add(Make("Глитч", 660, 662, () => Use("Glitch")));
            skillButtons.Add(Make("Перезапись", 900, 662, () => Use("Rewrite")));
            skillButtons.Add(Make("Импульс", 1140, 662, () => Use("Impulse")));
            skillButtons.Add(Make("Стирание", 1380, 662, () => Use("Erase")));
            Make("Перехват", 1620, 662, ShowIntercept);
            Make("УЛУЧШИТЬ", 1620, 742, UpgradeSelected);
        }

        private Button Make(string caption, float x, float y, UnityEngine.Events.UnityAction action)
        {
            return GlikaUi.Button(transform, caption, x, y, 228, 68, 20, GlikaUi.Line, GlikaUi.Dark, action);
        }

        private void ShowIntercept()
        {
            Write("Перехват пассивный: срабатывает сам и ход не тратит.");
        }

        private bool CanAct()
        {
            return finished != null && playerHp > 0 && stage != null;
        }

        private void Step(int dx, int dy)
        {
            if (!CanAct()) return;
            int nx = px + dx, ny = py + dy;
            if (!CanStand(nx, ny) || UnitAt(nx, ny) != null) { Write("Сюда шагнуть нельзя."); return; }
            px = nx; py = ny; facingX = dx; facingY = dy;
            AfterMove();
            if (finished == null) return;
            EndPlayerTurn();
        }

        private bool CanStand(int x, int y)
        {
            if (!Inside(x, y)) return false;
            if (stage.kind == "bridge")
            {
                if (x == stage.startX && y == stage.startY) return true;
                if (x == stage.exitX && y == stage.exitY) return true;
                return y == stage.bridgeY && x >= stage.bridgeX0 && x <= stage.bridgeX1;
            }
            if (stage.kind == "lasers")
                return y == stage.hallY && x >= 1 && x <= stage.hallCells;
            return true;
        }

        private void AfterMove()
        {
            MarkCone();
            if (stage.kind == "bridge" && IsGlitchCell()) ApplyBridgeGlitch();
            if (stage.kind == "lasers" && LaserOn() && IsLaserCell()) Hurt(stage.laserDmgPerTurn);
            ApplyPressOnce();
            if (ReachedExit()) Win();
        }

        private bool ReachedExit()
        {
            if (stage.exitX <= 0) return false;
            if (stage.kind == "stealth" || stage.kind == "bridge" || stage.kind == "lasers" ||
                stage.kind == "escape" || stage.kind == "conveyor")
                return px == stage.exitX && py == stage.exitY;
            return false;
        }

        private void Attack()
        {
            if (!CanAct()) return;
            if (playerMissTurns > 0)
            {
                playerMissTurns--;
                Write("Игрок промахнулся.");
                EndPlayerTurn();
                return;
            }
            var target = AdjacentFoe();
            if (stealthTurns > 0 && stage.goal != null && stage.goal.backstabMultiplier > 0)
            {
                var back = AdjacentBackstabFoe();
                if (back != null) target = back;
            }
            if (target == null) { Write("Нет цели на соседней клетке."); return; }
            int dmg = playerAttack > 0 ? playerAttack : data.basicAttack;
            dmg = ApplyTypeMultiplier(target, dmg);
            bool backstab = stealthTurns > 0 && IsBackstab(target) && stage.goal != null && stage.goal.backstabMultiplier > 0;
            if (backstab) dmg *= stage.goal.backstabMultiplier;
            if (stage.n == 24)
            {
                if (!mirrorStealth || !mirrorImpulse || !backstab)
                {
                    Write("Зал отражений: нужна последовательность Маскировка → Импульс через турель → удар в спину.");
                    Hit(target, data.basicAttack);
                    EndPlayerTurn();
                    return;
                }
                mirrorBackstab = true;
            }
            Hit(target, dmg);
            if (stage.n == 24 && mirrorBackstab) { Win(); return; }
            EndPlayerTurn();
        }

        private bool IsBackstab(Unit target)
        {
            int fx = target.facingX, fy = target.facingY;
            if (fx == 0 && fy == 0) fx = -1;
            return px == target.x - fx && py == target.y - fy;
        }

        private Unit AdjacentFoe()
        {
            foreach (var foe in foes)
                if (foe.alive && !foe.unspecifiedPos && Ortho(px, py, foe.x, foe.y) == 1) return foe;
            return null;
        }

        private Unit AdjacentBackstabFoe()
        {
            foreach (var foe in foes)
                if (foe.alive && !foe.unspecifiedPos && Ortho(px, py, foe.x, foe.y) == 1 && IsBackstab(foe)) return foe;
            return null;
        }

        private void Use(string skill)
        {
            if (!CanAct()) return;
            if (skill == "Erase" && !CampaignProgress.EraseUnlocked)
            { Write("Стирание закрыто до прохождения Смотрителя."); return; }
            int cost = SkillCost(skill);
            if (energy < cost) return;
            if (skill == "Rewrite" && rewriteCd > 0 && stage.kind != "puzzle" && stage.kind != "final_puzzle") return;
            energy -= cost;
            bool applied = true;
            if (skill == "Net") applied = ApplyNet();
            else if (skill == "Stealth") ApplyStealth();
            else if (skill == "Glitch") applied = ApplyGlitch();
            else if (skill == "Rewrite") applied = ApplyRewrite();
            else if (skill == "Impulse") ApplyImpulse();
            else if (skill == "Erase") applied = ApplyErase();
            if (!applied)
            {
                energy += cost;
                Write("Нет допустимой цели в радиусе умения.");
                return;
            }
            if (finished == null) return;
            EndPlayerTurn();
        }

        private int SkillRadius(string skill)
        {
            if (skill == "Rewrite") return data.rewriteRadius > 0 ? data.rewriteRadius : 3;
            if (skill == "Glitch") return data.glitchRadius > 0 ? data.glitchRadius : 2;
            if (skill == "Net") return data.netRadius > 0 ? data.netRadius : 4;
            if (skill == "Erase") return data.eraseRadius > 0 ? data.eraseRadius : 2;
            if (skill == "Stealth") return data.stealthRadius;
            var row = SkillRow(skill);
            if (row != null && row.radius > 0) return row.radius;
            return 0;
        }

        private bool InRadius(Unit foe, int radius)
        {
            return foe != null && foe.alive && !foe.unspecifiedPos && Ortho(px, py, foe.x, foe.y) <= radius;
        }

        private Unit FirstInRadius(int radius, string kind)
        {
            foreach (var foe in foes)
            {
                if (!InRadius(foe, radius)) continue;
                if (!string.IsNullOrEmpty(kind) && foe.kind != kind) continue;
                return foe;
            }
            return null;
        }

        private int CountInRadius(int radius, string kind)
        {
            int n = 0;
            foreach (var foe in foes)
            {
                if (!InRadius(foe, radius)) continue;
                if (!string.IsNullOrEmpty(kind) && foe.kind != kind) continue;
                n++;
            }
            return n;
        }

        private int SkillCost(string skill)
        {
            if (stage != null && stage.kind == "puzzle" && skill == "Rewrite")
                return data.switchRewriteCost > 0 ? data.switchRewriteCost : 1;
            if (stage != null && stage.kind == "final_puzzle")
            {
                if (skill == "Rewrite") return data.puzzleRewriteCost;
                if (skill == "Glitch") return data.puzzleGlitchCost;
                if (skill == "Net") return data.puzzleNetCost;
                if (skill == "Erase") return data.puzzleEraseCost;
            }
            if (data.skillCosts != null)
                foreach (var row in data.skillCosts)
                    if (row != null && row.skill == skill) return row.cost;
            return 0;
        }

        private TzSkillLevel SkillRow(string skill)
        {
            int level = CampaignProgress.GetSkillLevel(skill);
            if (data.skillLevels == null) return null;
            foreach (var row in data.skillLevels)
                if (row != null && row.skill == skill && row.level == level) return row;
            return null;
        }

        private TzSkillLevel SkillRowL1(string skill)
        {
            if (data.skillLevels == null) return null;
            foreach (var row in data.skillLevels)
                if (row != null && row.skill == skill && row.level == 1) return row;
            return null;
        }

        private bool ApplyNet()
        {
            int radius = SkillRadius("Net");
            int need = stage.goal != null ? stage.goal.bindCount : 0;
            if (need <= 0 && (stage.n == 17 || stage.n == 11 || stage.n == 22 || stage.n == 27 || stage.n == 25))
                need = stage.n == 25 ? 2 : Math.Max(1, CountKind("drone") + CountKind("clone"));
            if (need <= 0) need = 2;
            int available = 0;
            foreach (var foe in foes)
            {
                if (!foe.alive || foe.bound || !InRadius(foe, radius)) continue;
                if ((stage.n == 11 || stage.n == 22 || stage.n == 27) && foe.kind != "drone") continue;
                if (stage.n == 17 && foe.kind != "clone" && foe.kind != "Копировщик") continue;
                if (stage.n == 25 && foe.kind != "drone") continue;
                available++;
            }
            if (available < 2) return false;
            if (stage.n == 25 && puzzleStep != 2) { FailPuzzle(); return true; }
            int bound = 0;
            foreach (var foe in foes)
            {
                if (!foe.alive || foe.bound || !InRadius(foe, radius)) continue;
                if ((stage.n == 11 || stage.n == 22 || stage.n == 27) && foe.kind != "drone") continue;
                if (stage.n == 17 && foe.kind != "clone" && foe.kind != "Копировщик") continue;
                if (stage.n == 25 && foe.kind != "drone") continue;
                foe.bound = true;
                bound++;
                if (stage.n != 17 && bound >= need) break;
            }
            var net = SkillRow("Net");
            bindTimer = net != null && net.turns > 0 ? net.turns : 2;
            if (stage.goal != null && stage.goal.selfDestructTurns > 0) bindTimer = stage.goal.selfDestructTurns;
            if (stage.n == 6 && bound >= 2) netGoalStarted = true;
            if (stage.n == 17) clonesLinked = bound > 0;
            if (stage.n == 25)
            {
                int dronesBound = 0;
                foreach (var foe in foes)
                    if (foe.alive && foe.bound && foe.kind == "drone") dronesBound++;
                if (dronesBound >= 2) puzzleStep = 3;
            }
            Write("Сеть: связано " + bound + ".");
            return true;
        }

        private void ApplyStealth()
        {
            var row = SkillRow("Stealth");
            stealthTurns = row != null && row.turns > 0 ? row.turns : 1;
            stealthAppliedTurn = turn;
            if (stage.n == 24) mirrorStealth = true;
            Write("Маскировка на " + stealthTurns + " ход.");
        }

        private bool ApplyGlitch()
        {
            int radius = SkillRadius("Glitch");
            if (stage.n == 25 && puzzleStep != 1) { FailPuzzle(); return true; }
            Unit target = stage.n == 25 ? FirstInRadius(radius, "turret") : FirstInRadius(radius, null);
            if (target == null) return false;
            bool puzzle = stage.kind == "final_puzzle";
            int chance = 25;
            var row = SkillRow("Glitch");
            if (row != null && row.chancePct > 0) chance = row.chancePct;
            if (stage.n == 25) puzzleStep = 2;
            bool hit = puzzle || stage.glitchGuaranteed || UnityEngine.Random.Range(0, 100) < chance;
            if (hit) target.missTurns = 1;
            if (stage.n == 25 && hit && target.kind == "turret") v3GlitchOnTurret = true;
            Write(hit ? "Глитч: промах на 1 ход." : "Глитч не сработал.");
            return true;
        }

        private bool ApplyRewrite()
        {
            var row = SkillRow("Rewrite");
            int duration = stage.rewriteOffTurns > 0 ? stage.rewriteOffTurns : (row != null && row.turns > 0 ? row.turns : 2);
            int radius = SkillRadius("Rewrite");
            if (stage.kind != "puzzle" && stage.kind != "final_puzzle") rewriteCd = row != null && row.cooldown > 0 ? row.cooldown : 4;
            if (stage.kind == "puzzle")
                return ApplySwitchRewrite(radius);
            if (stage.n == 25 && puzzleStep != 0) { FailPuzzle(); return true; }
            var target = FirstInRadius(radius, stage.n == 25 ? "страж" : null);
            if (target == null) target = FirstShieldInRadius(radius);
            if (target == null) return false;
            if (target.hasShield)
            {
                if (target.savedShield <= 0) target.savedShield = target.shield > 0 ? target.shield : stage.failRestoreShield;
                target.rewritten = true;
                target.rewriteLeft = duration;
                target.rewriteAppliedTurn = turn;
                target.shield = 0;
            }
            if (!string.IsNullOrEmpty(target.damageType) || stage.n == 9 || stage.n == 20 || stage.n == 22)
            {
                if (string.IsNullOrEmpty(target.damageType)) target.damageType = "physical";
                target.damageType = OppositeType(target.damageType);
            }
            damageTypeRewritten = true;
            if (stage.n == 25) puzzleStep = 1;
            if (stage.rewriteDamageTakenPct > 0)
                Write("Перезапись: щит снят на " + duration + " хода, входящий урон +" + stage.rewriteDamageTakenPct + "%, тип " + TypeLabel(target.damageType) + ".");
            else
                Write("Перезапись: щит снят на " + duration + " хода.");
            return true;
        }

        private Unit FirstShieldInRadius(int radius)
        {
            foreach (var foe in foes)
                if (InRadius(foe, radius) && foe.hasShield) return foe;
            return FirstInRadius(radius, null);
        }

        private bool ApplySwitchRewrite(int radius)
        {
            string here = SwitchInRadius(radius);
            if (string.IsNullOrEmpty(here)) return false;
            string need = stage.switchOrder != null && switchesOn < stage.switchOrder.Length ? stage.switchOrder[switchesOn] : "";
            if (here != need)
            {
                switchesOn = 0;
                Write("Неверный порядок. Переключатели сброшены.");
                return true;
            }
            switchesOn++;
            Write("Перезапись переключателя " + here + " " + switchesOn + "/" + stage.switches + ".");
            return true;
        }

        private string SwitchHere()
        {
            return SwitchInRadius(0);
        }

        private string SwitchInRadius(int radius)
        {
            if (stage.switchesPos == null) return "";
            string need = stage.switchOrder != null && switchesOn < stage.switchOrder.Length ? stage.switchOrder[switchesOn] : "";
            string standing = "";
            string needed = "";
            string any = "";
            foreach (var cell in stage.switchesPos)
            {
                if (cell == null) continue;
                int dist = Ortho(px, py, cell.x, cell.y);
                if (dist > radius) continue;
                if (dist == 0) standing = cell.name;
                if (cell.name == need) needed = cell.name;
                if (string.IsNullOrEmpty(any)) any = cell.name;
            }
            if (!string.IsNullOrEmpty(standing)) return standing;
            if (!string.IsNullOrEmpty(needed)) return needed;
            return any;
        }

        private void ApplyImpulse()
        {
            var row = SkillRow("Impulse");
            int range = row != null && row.rangeCells > 0 ? row.rangeCells : 2;
            int ignore = row != null ? row.ignoreCells : 1;
            usedImpulse = true;
            if (stage.n == 24)
            {
                if (!mirrorStealth) { Write("Сначала Маскировка."); energy += SkillCost("Impulse"); return; }
            }
            int dx = facingX, dy = facingY;
            if (dx == 0 && dy == 0) dx = 1;
            facingX = dx; facingY = dy;
            int passed = 0;
            bool throughTurret = false;
            int lastX = px, lastY = py;
            for (int i = 0; i < range; i++)
            {
                int nx = px + dx, ny = py + dy;
                if (!CanStand(nx, ny) && !(stage.kind == "lasers" && Inside(nx, ny) && ny == stage.hallY)) break;
                if (!Inside(nx, ny)) break;
                if (stage.kind == "bridge" && !CanStand(nx, ny) && !(Inside(nx, ny) && ny == stage.bridgeY)) break;
                if (stage.kind == "lasers" && ny != stage.hallY) break;
                var blocker = UnitAt(nx, ny);
                if (blocker != null)
                {
                    if (passed >= ignore) break;
                    passed++;
                    if (blocker.kind == "turret") throughTurret = true;
                    px = nx; py = ny;
                    continue;
                }
                px = nx; py = ny;
                lastX = px; lastY = py;
            }
            if (UnitAt(px, py) != null) { px = lastX; py = lastY; }
            if (stage.n == 24 && throughTurret) mirrorImpulse = true;
            AfterMove();
            Write("Импульс на " + range + " клетки, пропуск промежуточных " + ignore + ".");
        }

        private Unit UnitAt(int x, int y)
        {
            foreach (var foe in foes)
                if (foe.alive && !foe.unspecifiedPos && foe.x == x && foe.y == y) return foe;
            return null;
        }

        private bool CanOccupy(Unit mover, int x, int y)
        {
            if (!Inside(x, y)) return false;
            if (px == x && py == y) return false;
            foreach (var foe in foes)
                if (foe != mover && foe.alive && !foe.unspecifiedPos && foe.x == x && foe.y == y) return false;
            return true;
        }

        private bool ApplyErase()
        {
            var row = SkillRow("Erase");
            int left = row != null && row.removeCount > 0 ? row.removeCount : 1;
            int radius = SkillRadius("Erase");
            if (stage.n == 25 && puzzleStep != 3) { FailPuzzle(); return true; }
            var target = stage.n == 17 ? FirstInRadius(radius, "clone") : FirstInRadius(radius, BossKind());
            if (target == null) target = FirstInRadius(radius, "страж");
            if (target == null) target = FirstInRadius(radius, null);
            if (target == null && invertLeft <= 0 && !playerBuff) return false;
            if (target == null && invertLeft <= 0) target = null;
            if (target == null && FirstInRadius(radius, null) == null && invertLeft <= 0)
            {
                bool anyBuff = playerBuff;
                foreach (var foe in foes) if (foe.alive && InRadius(foe, radius) && (foe.hasShield || foe.regenBuff || foe.buff)) anyBuff = true;
                if (!anyBuff) return false;
            }
            if (target != null)
            {
                if (stage.n == 25 && left > 0 && target.regenBuff)
                {
                    target.regen = 0; target.regenBuff = false; regenStopped = true;
                    left--;
                }
                if (left > 0 && target.hasShield && target.shield > 0)
                {
                    target.shield = 0; target.savedShield = 0; target.hasShield = false;
                    target.rewritten = false; target.rewriteLeft = 0;
                    left--;
                }
                if (left > 0 && target.regenBuff)
                {
                    target.regen = 0; target.regenBuff = false; regenStopped = true;
                    left--;
                }
                if (left > 0 && target.buff) { target.buff = false; left--; }
            }
            foreach (var foe in foes)
            {
                if (!foe.alive || left <= 0 || foe == target || !InRadius(foe, radius)) continue;
                bool removed = false;
                if (foe.hasShield && (foe.shield > 0 || foe.rewritten))
                {
                    foe.shield = 0; foe.savedShield = 0; foe.hasShield = false; foe.rewritten = false; foe.rewriteLeft = 0;
                    removed = true;
                }
                else if (foe.regenBuff) { foe.regen = 0; foe.regenBuff = false; regenStopped = true; removed = true; }
                else if (foe.buff) { foe.buff = false; removed = true; }
                if (removed) left--;
            }
            if (left > 0 && invertLeft > 0)
            {
                invertLeft = 0;
                playerDamageType = "physical";
                playerAttack = data.basicAttack;
                playerDamageTypeChanged = false;
                left--;
            }
            if (left > 0 && playerBuff) { playerBuff = false; left--; }
            if (stage.n == 17)
                foreach (var foe in foes)
                    if (foe.alive && foe.kind == "clone" && InRadius(foe, radius)) { foe.alive = false; foe.hp = 0; }
            if (stage.n == 25)
            {
                if (!regenStopped) { FailPuzzle(); return true; }
                puzzleStep = 4;
            }
            Write("Стирание снимает баффы и щиты.");
            return true;
        }

        private string BossKind()
        {
            var boss = Boss();
            return boss != null ? boss.kind : "";
        }

        private void UpgradeSelected()
        {
            if (data.skills == null || data.skills.Length == 0) return;
            string skill = data.skills[Mathf.Clamp(selectedSkill, 0, data.skills.Length - 1)];
            selectedSkill = (selectedSkill + 1) % data.skills.Length;
            int level = CampaignProgress.GetSkillLevel(skill);
            TzSkillUpgrade rule = null;
            if (data.skillUpgrade != null)
                foreach (var item in data.skillUpgrade) if (item != null && item.from == level) rule = item;
            if (rule == null) { Write(SkillCaption(skill) + " уже 3."); return; }
            if (!CampaignProgress.TrySpendCreditsAndCores(rule.credits, rule.cores))
            { Write("Нужно " + rule.cores + " ядер и " + rule.credits + " кредитов."); return; }
            CampaignProgress.TryRaiseSkill(skill);
            Write(SkillCaption(skill) + " ур. " + CampaignProgress.GetSkillLevel(skill) + ".");
        }

        private static string SkillCaption(string skill)
        {
            if (skill == "Net") return "Сеть";
            if (skill == "Stealth") return "Маскировка";
            if (skill == "Glitch") return "Глитч";
            if (skill == "Rewrite") return "Перезапись";
            if (skill == "Impulse") return "Импульс";
            if (skill == "Erase") return "Стирание";
            if (skill == "Intercept") return "Перехват";
            return skill;
        }

        private void EndPlayerTurn()
        {
            if (finished == null) return;
            if (playerHp <= 0) { Retry(); return; }
            bool stealthFresh = stealthAppliedTurn == turn;
            EnemyAct();
            TickBoss();
            EndRoundChecks();
            TickBind();
            if (finished == null) return;
            TickRewriteRestore();
            if (playerHp <= 0) { Retry(); return; }
            NoteIi1Kills();
            if (CheckStageClear()) { Win(); return; }
            turn++;
            energy = Math.Min(data.playerEnergyMax, energy + data.playerEnergyPerTurn);
            if (stealthTurns > 0 && !stealthFresh) stealthTurns--;
            if (rewriteCd > 0) rewriteCd--;
            if (invertCd > 0) invertCd--;
            if (invertLeft > 0)
            {
                invertLeft--;
                if (invertLeft <= 0)
                {
                    playerDamageType = "physical";
                    playerAttack = data.basicAttack;
                    playerDamageTypeChanged = false;
                    Write("Инверсия кончилась. Тип урона снова Ф, атака 4.");
                }
            }
            if (surviveLeft > 0)
            {
                surviveLeft--;
                if (surviveLeft <= 0) { Win(); return; }
            }
            if (puzzleLeft > 0)
            {
                puzzleLeft--;
                bool done = stage.kind == "final_puzzle" ? (puzzleStep >= 4 && regenStopped && !puzzleFailed) : switchesOn >= stage.switches;
                if (done) { Win(); return; }
                if (puzzleLeft <= 0) FailPuzzle();
            }
            if (stage.kind == "puzzle" && switchesOn >= stage.switches) { Win(); return; }
            if (stage.n == 9 && turn > stage.goalTurns) ApplyIi4Fail();
            if (stage.hardFail && stage.n == 16 && stage.goalTurns > 0 && turn > stage.goalTurns && !ReachedExit())
            {
                Write("Архив закрылся.");
                Close(false);
                return;
            }
            if (stage.softTurnLimit && stage.goalTurns > 0 && turn > stage.goalTurns && !missedSoft)
            {
                missedSoft = true;
                hiddenEligible = false;
                if (stage.coreRequiresTurnLimit || stage.impulseRequiredForTurnLimit) grantStageCore = false;
                if (stage.impulseRequiredForTurnLimit && !usedImpulse) grantStageCore = false;
                Write("Лимит ходов пропущен. Скрытое ядро и бонус не выдаются.");
            }
            SpawnStartOfRound();
            if (pendingPhase > 0) { phaseOrder = pendingPhase; pendingPhase = 0; ApplyPhaseEnter(); }
            Refresh();
        }

        private void FailPuzzle()
        {
            if (puzzleFailed) return;
            puzzleFailed = true;
            hiddenEligible = false;
            if (stage.n == 25)
            {
                Write("Головоломка провалена. Турели появятся в начале хода 6.");
                return;
            }
            AddSpecs(stage.failEnemies, false);
            Write("Таймер вышел. Появились турели. Переключатели ещё можно закрыть.");
        }

        private void ApplyIi4Fail()
        {
            if (ii4FailApplied) return;
            var target = FirstAlive();
            if (target == null) return;
            ii4FailApplied = true;
            target.shield = stage.failRestoreShield > 0 ? stage.failRestoreShield : 6;
            target.hasShield = target.shield > 0;
            target.rewritten = false;
            target.rewriteLeft = 0;
            if (stage.failDamageBonus > 0) target.dmg += stage.failDamageBonus;
            Write("II-4 не закрыт за 4 хода: щит 6 возвращён, урон +2.");
        }

        private void TickRewriteRestore()
        {
            foreach (var foe in foes)
            {
                if (!foe.alive || !foe.rewritten) continue;
                if (turn <= foe.rewriteAppliedTurn) continue;
                foe.rewriteLeft--;
                if (foe.rewriteLeft > 0) continue;
                foe.rewritten = false;
                foe.shield = foe.savedShield;
                foe.hasShield = foe.shield > 0;
                Write("Перезапись кончилась. Щит возвращён.");
            }
        }

        private void EndRoundChecks()
        {
            foreach (var foe in foes)
                if (foe.alive && foe.regenBuff && foe.regen > 0) foe.hp = Math.Min(foe.maxHp, foe.hp + foe.regen);
            var phases = stage.phasesInOrder ?? stage.phases;
            var boss = Boss();
            if (phases == null || boss == null) return;
            int next = phaseOrder;
            if (boss.hp <= PhaseFloor(phases, 2)) next = Math.Max(next, 2);
            if (boss.hp <= PhaseFloor(phases, 3)) next = 3;
            if (next > phaseOrder) pendingPhase = next;
        }

        private static int PhaseFloor(TzPhaseSpec[] phases, int order)
        {
            foreach (var phase in phases) if (phase != null && phase.order == order) return phase.hpFrom;
            return 0;
        }

        private void ApplyPhaseEnter()
        {
            Write("Фаза " + phaseOrder + ".");
            if (stage.n == 17 && phaseOrder == 2) Write("Копировщик: Инверсия каждые 3 хода.");
            if (stage.n == 17 && phaseOrder == 3) ExplodeClones();
        }

        private void ExplodeClones()
        {
            int dmg = 5;
            var phases = stage.phasesInOrder;
            if (phases != null)
                foreach (var phase in phases)
                    if (phase != null && phase.explodeDmg > 0) dmg = phase.explodeDmg;
            foreach (var foe in foes)
                if (foe.alive && foe.kind == "clone") { foe.alive = false; foe.hp = 0; }
            Hurt(dmg);
            Write("Клоны взорвались: " + dmg + " по площади.");
        }

        private bool CheckStageClear()
        {
            if (stage.kind == "stealth" || stage.kind == "bridge" || stage.kind == "lasers" ||
                stage.kind == "survive" || stage.kind == "puzzle" || stage.kind == "final_puzzle" ||
                stage.kind == "escape" || stage.kind == "dialogue" || stage.kind == "epilogue" ||
                stage.kind == "conveyor")
                return false;
            if (stage.n == 6) return false;
            if (stage.n == 24) return mirrorStealth && mirrorImpulse && mirrorBackstab;
            if (stage.n == 11) return FirstOf("Смотритель") == null;
            if (stage.n == 17) return FirstOf("Копировщик") == null;
            if (stage.n == 20) return FirstOf("Плавун") == null;
            if (stage.n == 22) return FirstOf("Плавун-старший") == null;
            if (stage.n == 27) return FirstOf("Архитектор") == null;
            return AllDead();
        }

        private void TickBind()
        {
            if (bindTimer <= 0) return;
            bool any = false;
            foreach (var foe in foes) if (foe.alive && foe.bound) any = true;
            if (!any) return;
            bindTimer--;
            if (bindTimer > 0) return;
            if (stage.n == 6)
            {
                bool both = BoundCount() >= 2;
                foreach (var foe in foes)
                    if (foe.alive && foe.bound) { foe.alive = false; foe.hp = 0; }
                Write("Связанные самоуничтожились.");
                if (both && netGoalStarted) Win();
                return;
            }
            foreach (var foe in foes) foe.bound = false;
            clonesLinked = false;
            Write("Сеть закончилась.");
        }

        private void RefreshCloneLink()
        {
            if (stage == null || stage.n != 17) return;
            bool anyBoundClone = false;
            foreach (var foe in foes)
                if (foe.alive && foe.bound && foe.kind == "clone") anyBoundClone = true;
            if (!anyBoundClone || bindTimer <= 0) clonesLinked = false;
        }

        private void NoteIi1Kills()
        {
            if (stage.n != 6 || netGoalStarted || killWithoutNetNoted) return;
            if (!AllDead()) return;
            killWithoutNetNoted = true;
            Write("Дроны убиты без Сети. Второй способ победы владелец не задал.");
        }

        private void EnemyAct()
        {
            SummonBossTurnStart();
            if (stage.n == 25 && !puzzleFailed) { ScriptedV3(); return; }
            foreach (var foe in foes)
            {
                if (!foe.alive) continue;
                if (foe.missTurns > 0) { foe.missTurns--; continue; }
                if (foe.stealthTurns > 0) foe.stealthTurns--;
                if (stealthTurns > 0 && (stage.kind == "stealth" || stage.kind == "clones" || stage.kind == "mirrors")) continue;
                if (foe.kind == "clone") ActClone(foe);
                else ActAi(foe);
            }
            ApplyPressOnce();
            ApplyBossPhaseEffects();
        }

        private void ScriptedV3()
        {
            if (v3GlitchOnTurret && stage.playerHpAfterTurns != null && turn - 1 < stage.playerHpAfterTurns.Length)
            {
                int expect = stage.playerHpAfterTurns[turn - 1];
                if (playerHp > expect) Hurt(playerHp - expect);
                playerHp = expect;
                return;
            }
            foreach (var foe in foes)
            {
                if (!foe.alive) continue;
                if (foe.missTurns > 0) { foe.missTurns--; continue; }
                if (!TurnListed(foe)) continue;
                if (foe.hasDamage) HurtResolved(foe, foe.dmg);
            }
        }

        private bool TurnListed(Unit foe)
        {
            int[] turns = null;
            if (foe.kind == "drone") turns = stage.droneAttackTurns;
            else if (foe.kind == "turret") turns = stage.turretAttackTurns;
            else turns = stage.bossAttackTurns;
            if (turns == null) return false;
            foreach (int item in turns) if (item == turn) return true;
            return false;
        }

        private void ActClone(Unit foe)
        {
            string skill = !string.IsNullOrEmpty(foe.copiesSkill) ? foe.copiesSkill : stage.copiesSkill;
            MoveToward(foe, px, py, 1);
            if (skill == "Impulse")
            {
                Write("Клон копирует Импульс, но ход TZ2 — 1 клетка.");
            }
            else if (skill == "Stealth")
            {
                Write("Клон копирует Маскировку. Ход TZ2 — шаг на 1 клетку и удар.");
            }
            else if (skill == "Rewrite")
            {
                Write("Клон копирует Перезапись.");
            }
            else if (skill == "Glitch")
            {
                var row = SkillRowL1("Glitch");
                int chance = row != null && row.chancePct > 0 ? row.chancePct : 25;
                if (UnityEngine.Random.Range(0, 100) < chance) playerMissTurns = 1;
            }
            TryAttack(foe, foe.range > 0 ? foe.range : 1, false);
        }

        private void ActAi(Unit foe)
        {
            if (foe.kind == "patrol") ActPatrol(foe);
            else if (foe.kind == "turret")
            {
                if (foe.unspecifiedPos) return;
                else TryAttack(foe, foe.range > 0 ? foe.range : 3, true);
            }
            else
            {
                if (!foe.isStatic && !foe.unspecifiedPos) MoveToward(foe, px, py, 1);
                TryAttack(foe, foe.range > 0 ? foe.range : 1, false);
            }
        }

        private void ActPatrol(Unit foe)
        {
            bool seen = InCone(foe, px, py);
            if (seen) enteredCone = true;
            if (seen && stealthTurns <= 0)
                foe.chaseLeft = data.patrolChaseCells > 0 ? data.patrolChaseCells : 3;
            if (foe.chaseLeft > 0 && stealthTurns <= 0)
            {
                MoveToward(foe, px, py, 1);
                foe.chaseLeft--;
            }
            else if (foe.hasRoute) FollowRoute(foe);
            TryAttack(foe, 1, false);
        }

        private void FollowRoute(Unit foe)
        {
            if (!foe.hasRoute) return;
            if (foe.pauseTurns > 0) { foe.pauseTurns--; return; }
            int pause = data.patrolPauseTurns > 0 ? data.patrolPauseTurns : 1;
            int tx = foe.routeIndex == 0 ? foe.toX : foe.homeX;
            int ty = foe.routeIndex == 0 ? foe.toY : foe.homeY;
            if (foe.x == tx && foe.y == ty)
            {
                foe.routeIndex = 1 - foe.routeIndex;
                foe.pauseTurns = pause;
                return;
            }
            int dx = Math.Sign(tx - foe.x), dy = Math.Sign(ty - foe.y);
            int nx = foe.x, ny = foe.y;
            if (dx != 0) nx += dx;
            else if (dy != 0) ny += dy;
            if (!CanOccupy(foe, nx, ny)) return;
            foe.facingX = Math.Sign(nx - foe.x);
            foe.facingY = Math.Sign(ny - foe.y);
            foe.x = nx; foe.y = ny;
        }

        private void MoveToward(Unit foe, int tx, int ty, int steps)
        {
            if (foe.unspecifiedPos) return;
            for (int i = 0; i < steps; i++)
            {
                int dx = Math.Sign(tx - foe.x), dy = Math.Sign(ty - foe.y);
                int nx = foe.x, ny = foe.y;
                if (Math.Abs(tx - foe.x) >= Math.Abs(ty - foe.y) && dx != 0) nx += dx;
                else if (dy != 0) ny += dy;
                else if (dx != 0) nx += dx;
                if (!CanOccupy(foe, nx, ny)) break;
                foe.facingX = Math.Sign(nx - foe.x);
                foe.facingY = Math.Sign(ny - foe.y);
                foe.x = nx; foe.y = ny;
            }
        }

        private void TryAttack(Unit foe, int range, bool orthogonalOnly)
        {
            if (!foe.hasDamage || foe.unspecifiedPos) return;
            int dist = orthogonalOnly ? OrthoLine(px, py, foe.x, foe.y) : Ortho(px, py, foe.x, foe.y);
            if (orthogonalOnly && dist < 0) return;
            if (dist <= 0 || dist > range) return;
            int dmg = foe.dmg;
            if (stage.n == 11 && foe.kind == "Смотритель" && phaseOrder >= 3) dmg = 7;
            if (stage.n == 22 && foe.kind == "Плавун-старший" && phaseOrder >= 3) dmg = 8;
            if (stage.n == 27 && foe.kind == "Архитектор")
            {
                if (phaseOrder >= 3) dmg = 9;
                else if (phaseOrder == 2) dmg = 7;
                HurtResolved(foe, dmg);
                if (phaseOrder >= 3 && turn % 2 == 0) HurtResolved(foe, dmg);
                return;
            }
            HurtResolved(foe, dmg);
        }

        private void ApplyBossPhaseEffects()
        {
            if (stage.n == 11 && phaseOrder == 2 && turn % 3 == 0) { playerBuff = false; Write("Смотритель стёр бафф игрока."); }
            if (stage.n == 27 && phaseOrder == 2 && turn % 2 == 0) { playerBuff = false; Write("Архитектор стёр бафф игрока."); }
            if (stage.n == 17)
            {
                int every = stage.inversionEveryTurns > 0 ? stage.inversionEveryTurns : 3;
                if (every > 0 && turn % every == 0 && invertCd <= 0) ApplyInversion();
            }
            if ((stage.n == 20 || stage.n == 22) && stage.damageTypeChangeEveryTurns > 0 && turn % stage.damageTypeChangeEveryTurns == 0)
                FlipPolarity();
            if (stage.n == 22 && phaseOrder == 2)
            {
                int chance = 25;
                var phases = stage.phasesInOrder;
                if (phases != null)
                    foreach (var phase in phases)
                        if (phase != null && phase.missChancePct > 0) chance = phase.missChancePct;
                if (UnityEngine.Random.Range(0, 100) < chance) { playerMissTurns = 1; Write("Глитч Плавуна-старшего: промах игрока."); }
            }
        }

        private void HurtResolved(Unit foe, int dmg)
        {
            int before = playerHp;
            Hurt(dmg);
            int lost = before - playerHp;
            if (lost > 0) TryIntercept();
        }

        private void TryIntercept()
        {
            var row = SkillRow("Intercept");
            int chance = row != null ? row.chancePct : 30;
            if (UnityEngine.Random.Range(0, 100) >= chance) return;
            energy = Math.Min(data.playerEnergyMax, energy + (row != null ? row.stealEnergy : 1));
            if (row != null && row.stealCredits > 0) CampaignProgress.AddCredits(row.stealCredits);
            Write("Перехват украл энергию.");
        }

        private void TickBoss()
        {
            if (stage.n == 17)
            {
                cloneTimer++;
                if (stage.cloneEveryTurns > 0 && cloneTimer % stage.cloneEveryTurns == 0 && CountKind("clone") < stage.cloneMax && stage.cloneHp > 0)
                    SummonClone();
            }
            if (stage.n == 21 && BoundCount() >= 3)
            {
                var net = SkillRow("Net");
                int splash = net != null && net.splashPct > 0 ? net.splashPct : 50;
                Write("Три щита связаны. " + splash + "% урона двум другим.");
            }
        }

        private void SummonClone()
        {
            if (stage.summonPositions == null) return;
            int slot = CountKind("clone");
            if (slot >= stage.summonPositions.Length) return;
            var cell = stage.summonPositions[slot];
            foes.Add(new Unit
            {
                kind = "clone", hp = stage.cloneHp, maxHp = stage.cloneHp, dmg = stage.cloneDmg,
                hasDamage = stage.cloneDmg > 0, range = 1, x = cell.x, y = cell.y,
                copiesSkill = stage.copiesSkill, alive = true, facingX = -1
            });
        }

        private int ApplyIncoming(Unit target, int dmg)
        {
            if (target.rewritten && stage.rewriteDamageTakenPct > 0)
            {
                dmg += dmg * stage.rewriteDamageTakenPct / 100;
            }
            else if (target.hasShield && target.shield > 0)
            {
                int soak = Math.Min(target.shield, dmg);
                target.shield -= soak;
                dmg -= soak;
            }
            if (!target.unspecifiedHp) target.hp -= Math.Max(0, dmg);
            return Math.Max(0, dmg);
        }

        private void Hit(Unit target, int dmg)
        {
            int incoming = dmg;
            dmg = ApplyIncoming(target, dmg);
            int splash = 50;
            var net = SkillRow("Net");
            if (net != null && net.splashPct > 0) splash = net.splashPct;
            bool shareReady = bindTimer > 0 && target.bound;
            if (stage.n == 21 && BoundCount() < 3) shareReady = false;
            if (shareReady)
            {
                int share = Math.Max(0, incoming) * splash / 100;
                foreach (var foe in foes)
                    if (foe.alive && foe.bound && foe != target) ApplyIncoming(foe, share);
                Write("Сеть: " + splash + "% урона другим связанным целям.");
            }
            if (clonesLinked && bindTimer > 0 && target.kind == "clone" && target.bound)
            {
                var boss = FirstOf("Копировщик");
                if (boss != null) ApplyIncoming(boss, incoming);
            }
            foreach (var foe in foes)
                if (!foe.unspecifiedHp && foe.hp <= 0) { foe.alive = false; foe.hp = 0; }
            RefreshCloneLink();
            Write("Удар " + dmg + ".");
        }

        private void Hurt(int dmg)
        {
            if (dmg <= 0) return;
            playerHp -= dmg;
            damageTaken += dmg;
        }

        private void ApplyPressOnce()
        {
            if (stage.kind != "conveyor" || pressTurnApplied == turn) return;
            if (!IsPressCell() || !PressHits()) return;
            pressTurnApplied = turn;
            Hurt(stage.pressDmg);
        }

        private void MarkCone()
        {
            foreach (var foe in foes)
                if (foe.alive && foe.kind == "patrol" && InCone(foe, px, py)) enteredCone = true;
        }

        private bool InCone(Unit foe, int x, int y)
        {
            if (stage.visionRadius <= 0 || foe.unspecifiedPos) return false;
            int dx = x - foe.x, dy = y - foe.y;
            int dist = Math.Abs(dx) + Math.Abs(dy);
            if (dist <= 0 || dist > stage.visionRadius) return false;
            int fx = foe.facingX, fy = foe.facingY;
            if (fx == 0 && fy == 0) fx = 1;
            int forward = dx * fx + dy * fy;
            int side = Math.Abs(dx * fy - dy * fx);
            return forward >= 1 && forward <= stage.visionRadius && side <= 1;
        }

        private bool LaserOn()
        {
            int on = stage.laserOnTurns > 0 ? stage.laserOnTurns : 2;
            int off = stage.laserOffTurns > 0 ? stage.laserOffTurns : 2;
            int cycle = on + off;
            int slot = (turn - 1) % cycle;
            return slot < on;
        }

        private bool IsLaserCell()
        {
            if (stage.laserCells == null || py != stage.hallY) return false;
            foreach (int cell in stage.laserCells) if (cell == px) return true;
            return false;
        }

        private bool IsGlitchCell()
        {
            if (stage.glitchCells == null) return false;
            foreach (var cell in stage.glitchCells)
                if (cell != null && cell.x == px && cell.y == py) return true;
            return false;
        }

        private void ApplyBridgeGlitch()
        {
            foreach (var foe in foes)
                if (foe.alive && foe.kind == "turret") foe.missTurns = 1;
            Write("Клетка Глитч: гарантированный промах турели на 1 ход.");
        }

        private bool IsPressCell()
        {
            if (stage.pressCells == null) return false;
            foreach (var cell in stage.pressCells)
                if (cell != null && cell.x == px && cell.y == py) return true;
            return false;
        }

        private bool PressHits()
        {
            if (stage.pressHitTurns == null || stage.pressHitTurns.Length == 0) return false;
            int first = stage.pressHitTurns[0];
            int cycle = stage.pressCycleTurns > 0 ? stage.pressCycleTurns : 3;
            return turn >= first && (turn - first) % cycle == 0;
        }

        private void ShowEndingChoice()
        {
            string saved = CampaignProgress.GridEnding;
            if (!string.IsNullOrEmpty(saved))
            {
                Write(EndingResult(saved));
                Win();
                return;
            }
            Make("Стереть ядро", 560, 400, () => FinishEnding("A"));
            Make("Переписать ядро", 960, 400, () => FinishEnding("B"));
            if (EndingCOpen()) Make("Связать ядро", 1360, 400, () => FinishEnding("C"));
            Write("Архитектор: Ты выбрал… стереть или переписать?");
        }

        private bool EndingCOpen()
        {
            int needCores = data.endingCRequiresCores > 0 ? data.endingCRequiresCores : 21;
            return AllSkillsMax() && CampaignProgress.CoreBalance >= needCores;
        }

        private string EndingResult(string code)
        {
            if (data.endings != null)
                foreach (var row in data.endings)
                    if (row != null && row.id == code) return row.result;
            if (code == "A") return "система падает, хаос";
            if (code == "B") return "новый порядок, правила игрока";
            return "сеть на себя, симбиоз";
        }

        private bool AllSkillsMax()
        {
            if (data.skills == null) return false;
            foreach (var skill in data.skills) if (CampaignProgress.GetSkillLevel(skill) < 3) return false;
            return true;
        }

        private void FinishEnding(string code)
        {
            endingChosen = true;
            CampaignProgress.SetGridEnding(code);
            Write(EndingResult(code));
            Win();
        }

        private void Win()
        {
            if (stage != null)
            {
                if (stage.impulseRequiredForTurnLimit && !usedImpulse) grantStageCore = false;
                CampaignProgress.RecordGridVictory(stage.n, grantStageCore);
                if (hiddenEligible && HiddenOk()) CampaignProgress.TryGrantHiddenCore(stage.n);
            }
            Close(true);
        }

        private bool HiddenOk()
        {
            if (string.IsNullOrEmpty(stage.hiddenCore)) return false;
            if (stage.hiddenCore == "undetected") return !enteredCone;
            if (stage.hiddenCore == "solveIn3NoFail") return !puzzleFailed && turn <= 3;
            if (stage.hiddenCore == "noDamage") return damageTaken <= 0 && playerHp == startHp;
            return false;
        }

        private void Retry()
        {
            Write("Поражение. Этап начинается сначала.");
            int n = stage.n;
            Begin(n);
        }

        private void NoteGaps()
        {
            if (gap == null || stage == null) return;
            gap.text = "";
        }

        private void ApplyInversion()
        {
            playerDamageType = OppositeType(playerDamageType);
            playerDamageTypeChanged = true;
            invertLeft = stage.inversionDurationTurns > 0 ? stage.inversionDurationTurns : 2;
            invertCd = stage.inversionCooldown > 0 ? stage.inversionCooldown : 3;
            playerAttack = stage.inversionAttack > 0 ? stage.inversionAttack : 3;
            Write("Инверсия: тип урона " + TypeLabel(playerDamageType) + ", атака " + playerAttack + " на 2 хода.");
        }

        private void FlipPolarity()
        {
            var boss = stage.n == 22 ? FirstOf("Плавун-старший") : FirstOf("Плавун");
            if (boss == null) return;
            if (string.IsNullOrEmpty(boss.damageType)) boss.damageType = "physical";
            boss.damageType = OppositeType(boss.damageType);
            Write((stage.n == 22 ? "Ускоренная полярность: " : "Смена полярности: ") + TypeLabel(boss.damageType) + ".");
            if (stage.n == 22)
            {
                int radius = stage.acceleratedPolarityRadius > 0 ? stage.acceleratedPolarityRadius : 1;
                int dmg = stage.acceleratedPolarityDamage > 0 ? stage.acceleratedPolarityDamage : 3;
                if (Ortho(px, py, boss.x, boss.y) > 0 && Ortho(px, py, boss.x, boss.y) <= radius && OrthoLine(px, py, boss.x, boss.y) > 0)
                    HurtResolved(boss, dmg);
            }
        }

        private int ApplyTypeMultiplier(Unit target, int dmg)
        {
            if (target == null || string.IsNullOrEmpty(target.damageType)) return dmg;
            bool polarityStage = stage != null && (stage.n == 20 || stage.n == 22 || stage.damageTypeChangeEveryTurns > 0);
            if (!polarityStage) return dmg;
            int resist = data.polarityResistPct > 0 ? data.polarityResistPct : 50;
            int vuln = data.polarityVulnPct > 0 ? data.polarityVulnPct : 150;
            if (playerDamageType == target.damageType) return dmg * resist / 100;
            return dmg * vuln / 100;
        }

        private void Refresh()
        {
            if (hud == null || stage == null || data == null) return;
            string foeType = "";
            var typed = FirstOf("Плавун") ?? FirstOf("Плавун-старший") ?? FirstOf("shield");
            if (typed != null && !string.IsNullOrEmpty(typed.damageType))
                foeType = "   ВРАГ " + TypeLabel(typed.damageType);
            hud.text = stage.title + "   HP " + playerHp + "/" + playerMax +
                "   ЭН " + energy + "/" + data.playerEnergyMax +
                "   АТАКА " + (playerAttack > 0 ? playerAttack : data.basicAttack) +
                "   ТИП " + TypeLabel(playerDamageType) + foeType +
                "   ХОД " + turn +
                "   КЛЕТКА " + px + "," + py +
                "   КРЕДИТЫ " + CampaignProgress.CreditBalance +
                "   ЯДРА " + CampaignProgress.CoreBalance;
            if (hud != null)
                hud.color = playerDamageType == "energy" ? new Color(0.35f, 0.85f, 1f) : Color.white;
            RefreshSkillButtons();
        }

        private void RefreshSkillButtons()
        {
            string[] names = { "Net", "Stealth", "Glitch", "Rewrite", "Impulse", "Erase" };
            for (int i = 0; i < skillButtons.Count && i < names.Length; i++)
            {
                if (skillButtons[i] == null) continue;
                bool locked = names[i] == "Erase" && !CampaignProgress.EraseUnlocked;
                bool cd = names[i] == "Rewrite" && rewriteCd > 0 && stage.kind != "puzzle" && stage.kind != "final_puzzle";
                skillButtons[i].interactable = !locked && !cd && energy >= SkillCost(names[i]);
            }
        }

        private void Write(string text) { if (log != null) log.text = text; Refresh(); }

        private void Close(bool won)
        {
            var cb = finished; finished = null;
            if (active == this) active = null;
            Destroy(gameObject);
            if (cb != null) cb(won);
        }

        private bool Inside(int x, int y)
        {
            int w = stage.fieldW > 0 ? stage.fieldW : 8;
            int h = stage.fieldH > 0 ? stage.fieldH : 6;
            return x >= 1 && y >= 1 && x <= w && y <= h;
        }

        private static int Ortho(int x0, int y0, int x1, int y1) => Math.Abs(x0 - x1) + Math.Abs(y0 - y1);
        private static int OrthoLine(int x0, int y0, int x1, int y1)
        {
            if (x0 == x1) return Math.Abs(y0 - y1);
            if (y0 == y1) return Math.Abs(x0 - x1);
            return -1;
        }
        private bool AllDead()
        {
            bool any = false;
            foreach (var foe in foes)
            {
                if (foe.unspecifiedHp) continue;
                any = true;
                if (foe.alive) return false;
            }
            return any;
        }
        private int CountKind(string kind) { int n = 0; foreach (var foe in foes) if (foe.alive && foe.kind == kind) n++; return n; }
        private int BoundCount() { int n = 0; foreach (var foe in foes) if (foe.alive && foe.bound) n++; return n; }
        private Unit FirstAlive()
        {
            foreach (var foe in foes) if (foe.alive && !foe.unspecifiedHp) return foe;
            foreach (var foe in foes) if (foe.alive) return foe;
            return null;
        }
        private Unit FirstOf(string kind) { foreach (var foe in foes) if (foe.alive && foe.kind == kind) return foe; return null; }
        private Unit Boss()
        {
            return FirstOf("Смотритель") ?? FirstOf("Копировщик") ?? FirstOf("Плавун-старший") ?? FirstOf("Архитектор") ?? FirstOf("Плавун") ?? FirstOf("страж");
        }
    }
}
