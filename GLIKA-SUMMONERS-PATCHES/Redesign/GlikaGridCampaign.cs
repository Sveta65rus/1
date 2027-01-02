using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    [Serializable] public sealed class TzGridRoot
    {
        public int schemaVersion, playerHpBase, playerHpPerChapter, playerEnergyMax, playerEnergyPerTurn, basicAttack;
        public TzGridStage[] stages;
        public TzSkillUpgrade[] skillUpgrade;
        public string[] skills;
    }
    [Serializable] public sealed class TzSkillUpgrade { public int from, to, cores, credits; }
    [Serializable] public sealed class TzEnemySpec { public string id, name; public int hp, dmg, shield, radius; }
    [Serializable] public sealed class TzGridStage
    {
        public int n, ch, credits, cores, cells, bindCount, selfDestructTurns, splashPct;
        public int visionRadius, visionAngle, glitchCells, glitchChance, glitchMissTurns;
        public int surviveTurns, laserDmg, laserCycle, laserCount, backstab, puzzleTurns, switches, escapeTurns;
        public int pressDmg, pressCycle, interceptChance, sharePct;
        public string title, kind;
        public bool unlockErase;
        public TzEnemySpec[] enemies, failEnemies, wave0, wave1, wave2;
    }

    public sealed class GlikaGridCampaign : MonoBehaviour
    {
        private sealed class Unit
        {
            public string name, id, copiedSkill;
            public int hp, maxHp, dmg, shield, maxShield, cell, bound, miss;
            public bool alive = true, shieldOpen;
        }

        private static GlikaGridCampaign active;
        private TzGridRoot data;
        private TzGridStage stage;
        private Action<bool> finished;
        private readonly List<Unit> foes = new List<Unit>();
        private Text hud, log;
        private int playerHp, playerMax, energy, turn, cell, wave, surviveLeft, puzzleLeft, switchesOn;
        private int bindTimer, selected, missTurns, camouflage, interceptReady, lasers = 4;
        private int puzzleStep, cloneExplode, lastSkill;
        private bool eraseUnlocked, rewriteReady, glitchArmed, summoned, rageOn, typeAlt;
        private string damageType = "прямой";
        private string lastUsedSkill = "Сеть";

        public static bool IsGridStage(int stageNumber) => stageNumber >= 6;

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
            if (stage == null) { Close(false); return; }
            eraseUnlocked = PlayerPrefs.GetInt("GLIKA_TZ_ERASE", 0) == 1;
            playerMax = data.playerHpBase + data.playerHpPerChapter * (stage.ch - 1);
            playerHp = playerMax;
            energy = data.playerEnergyMax;
            turn = 1; cell = 0; wave = 0; selected = 0;
            surviveLeft = stage.surviveTurns;
            puzzleLeft = stage.puzzleTurns;
            lasers = stage.laserCount > 0 ? stage.laserCount : 4;
            BuildUi();
            if (stage.kind == "dialogue")
            {
                GrantAndClose(true);
                return;
            }
            if (stage.kind == "epilogue")
            {
                ShowEpilogue();
                return;
            }
            if (stage.kind == "survive") SpawnWave(stage.wave0);
            else SpawnWave(stage.enemies);
            if (stage.kind == "boss_watch") SummonDrones(2);
            Refresh();
        }

        private TzGridStage FindStage(int n)
        {
            if (data == null || data.stages == null) return null;
            foreach (var item in data.stages) if (item != null && item.n == n) return item;
            return null;
        }

        private void SpawnWave(TzEnemySpec[] specs)
        {
            foes.Clear();
            if (specs == null) return;
            for (int i = 0; i < specs.Length; i++)
            {
                var spec = specs[i];
                if (spec == null) continue;
                int dmg = spec.dmg > 0 ? spec.dmg : data.basicAttack;
                foes.Add(new Unit
                {
                    id = spec.id, name = spec.name, hp = spec.hp, maxHp = spec.hp,
                    dmg = dmg, shield = spec.shield, maxShield = spec.shield,
                    cell = Math.Min(Math.Max(stage.cells, 1) - 1, i + 1),
                    copiedSkill = spec.id == "clone" ? lastUsedSkill : null
                });
            }
        }

        private void SummonDrones(int count)
        {
            for (int i = 0; i < count; i++)
                foes.Add(new Unit { id = "drone", name = "Дрон", hp = 6, maxHp = 6, dmg = 2, alive = true, cell = 1 });
        }

        private void BuildUi()
        {
            GlikaUi.Panel(transform, 960, 443, 1920, 886, new Color32(0, 0, 0, 220), GlikaUi.Line, 0);
            hud = GlikaUi.Label(transform, "", 960, 40, 1700, 40, 22, Color.white);
            log = GlikaUi.Label(transform, "", 960, 820, 1700, 50, 18, GlikaUi.GoldText);
            Make("ШАГ", 220, 760, Step);
            Make("АТАКА", 460, 760, Attack);
            Make("СЕТЬ", 700, 760, () => Use("Сеть"));
            Make("МАСКИРОВКА", 980, 760, () => Use("Маскировка"));
            Make("ГЛИТЧ", 1240, 760, () => Use("Глитч"));
            Make("ПЕРЕЗАПИСЬ", 1500, 760, () => Use("Перезапись"));
            Make("ИМПУЛЬС", 1760, 760, () => Use("Импульс"));
            Make("СТИРАНИЕ", 700, 700, () => Use("Стирание"));
            Make("ПЕРЕХВАТ", 980, 700, () => Use("Перехват"));
            Make("ЖДАТЬ", 1240, 700, WaitTurn);
            Make("УЛУЧШИТЬ", 1500, 700, UpgradeSelected);
        }

        private void Make(string caption, float x, float y, UnityEngine.Events.UnityAction action)
        {
            GlikaUi.Button(transform, caption, x, y, 220, 56, 20, GlikaUi.Line, GlikaUi.Dark, action);
        }

        private void Step()
        {
            if (stage.cells <= 0) { EndTurn(); return; }
            if (stage.kind == "stealth" && InVision()) Hurt(CurrentPatrolDmg());
            cell = Math.Min(stage.cells - 1, cell + 1);
            if (stage.kind == "lasers" && LaserOn()) Hurt(stage.laserDmg);
            if (stage.kind == "conveyor" && turn % stage.pressCycle == 0) Hurt(stage.pressDmg);
            if (stage.kind == "bridge" && IsGlitchCell(cell)) TryTurretGlitch();
            if (ReachedExit()) { GrantAndClose(true); return; }
            EndTurn();
        }

        private bool ReachedExit()
        {
            if (cell < stage.cells - 1) return false;
            if (stage.kind == "escape" && turn > stage.escapeTurns) { Close(false); return true; }
            return stage.kind == "stealth" || stage.kind == "bridge" || stage.kind == "lasers" || stage.kind == "escape";
        }

        private bool IsGlitchCell(int at)
        {
            if (stage.glitchCells < 2 || stage.cells < 3) return false;
            return at == 1 || at == stage.cells - 2;
        }

        private void Attack()
        {
            var target = FirstAlive();
            if (target == null)
            {
                if (stage.kind == "survive" || stage.kind == "puzzle" || stage.kind == "final_puzzle") { EndTurn(); return; }
                GrantAndClose(true);
                return;
            }
            if (missTurns > 0) { missTurns--; EndTurn(); return; }
            int dmg = data.basicAttack;
            if ((stage.kind == "clones" || stage.kind == "mirrors") && camouflage > 0) dmg *= stage.backstab > 0 ? stage.backstab : 2;
            Hit(target, dmg);
            EndTurn();
        }

        private void Use(string skill)
        {
            if (skill == "Стирание" && !eraseUnlocked) return;
            lastUsedSkill = skill;
            if (skill == "Сеть") ApplyNetwork();
            else if (skill == "Маскировка") camouflage = 1;
            else if (skill == "Глитч") ApplyGlitch();
            else if (skill == "Перезапись") ApplyRewrite();
            else if (skill == "Импульс")
            {
                int span = stage.cells > 0 ? stage.cells : 1;
                cell = Math.Min(span - 1, cell + 2);
                if (stage.kind == "mirrors")
                {
                    var turret = FirstOf("turret");
                    if (turret != null) turret.miss = 1;
                }
                if (ReachedExit()) { GrantAndClose(true); return; }
            }
            else if (skill == "Стирание") ApplyErase();
            else if (skill == "Перехват") interceptReady = 1;
            EndTurn();
        }

        private void ApplyNetwork()
        {
            int need = stage.bindCount > 0 ? stage.bindCount : 2;
            int bound = 0;
            foreach (var foe in foes)
            {
                if (!foe.alive) continue;
                if (stage.kind == "boss_watch" && foe.id != "drone") continue;
                if (stage.kind == "boss_copy" && foe.id != "clone") continue;
                if (stage.kind == "boss_float" && foe.id != "drone") continue;
                if (stage.kind == "boss_arch" && foe.id != "drone") continue;
                foe.bound = 1;
                bound++;
                if (bound >= need) break;
            }
            bindTimer = stage.selfDestructTurns > 0 ? stage.selfDestructTurns : 2;
            if (stage.kind == "final_puzzle" && bound >= 2) puzzleStep = Math.Max(puzzleStep, 3);
        }

        private void TryTurretGlitch()
        {
            int chance = stage.glitchChance > 0 ? stage.glitchChance : 25;
            int missFor = stage.glitchMissTurns > 0 ? stage.glitchMissTurns : 1;
            if (UnityEngine.Random.Range(0, 100) < chance)
            {
                foreach (var foe in foes)
                    if (foe.alive && foe.id == "turret") foe.miss = missFor;
            }
        }

        private void ApplyGlitch()
        {
            glitchArmed = true;
            int chance = stage.glitchChance > 0 ? stage.glitchChance : 25;
            int missFor = stage.glitchMissTurns > 0 ? stage.glitchMissTurns : 1;
            if (UnityEngine.Random.Range(0, 100) < chance)
            {
                foreach (var foe in foes)
                    if (foe.alive && (foe.id == "turret" || foe.id == "boss")) foe.miss = missFor;
            }
            if (stage.kind == "final_puzzle" && puzzleStep >= 1) puzzleStep = Math.Max(puzzleStep, 2);
        }

        private void ApplyRewrite()
        {
            rewriteReady = true;
            damageType = damageType == "прямой" ? "противоположный" : "прямой";
            var target = FirstAlive();
            if (target != null && target.shield > 0)
            {
                target.shieldOpen = true;
                target.shield = 0;
            }
            if (stage.kind == "puzzle")
            {
                switchesOn++;
            }
            if (stage.kind == "final_puzzle") puzzleStep = Math.Max(puzzleStep, 1);
        }

        private void ApplyErase()
        {
            playerBuffSafe();
            var target = FirstAlive();
            if (target == null) return;
            if (target.shield > 0) { target.shield = 0; target.shieldOpen = true; }
            if (target.id == "clone") { target.alive = false; target.hp = 0; }
            foreach (var foe in foes)
                if (foe.alive && foe.id == "clone" && stage.kind == "boss_copy") { foe.alive = false; foe.hp = 0; }
            if (stage.kind == "final_puzzle" && puzzleStep >= 3) puzzleStep = 4;
        }

        private void playerBuffSafe() { }

        private void WaitTurn() => EndTurn();

        private void UpgradeSelected()
        {
            string skill = data.skills[Mathf.Clamp(selected, 0, data.skills.Length - 1)];
            selected = (selected + 1) % data.skills.Length;
            int lv = SkillLevel(skill);
            TzSkillUpgrade rule = null;
            foreach (var item in data.skillUpgrade) if (item.from == lv) rule = item;
            if (rule == null) { Write(skill + " 3"); return; }
            int cores = PlayerPrefs.GetInt("GLIKA_TZ_CORES", 0);
            if (cores < rule.cores || CampaignProgress.Current.GoldBalance < rule.credits)
            { Write(skill); return; }
            PlayerPrefs.SetInt("GLIKA_TZ_CORES", cores - rule.cores);
            CampaignProgress.Current.GoldBalance -= rule.credits;
            CampaignProgress.Save();
            PlayerPrefs.SetInt("GLIKA_TZ_SKILL_" + skill, lv + 1);
            PlayerPrefs.Save();
            Write(skill + " " + (lv + 1));
        }

        private void EndTurn()
        {
            if (playerHp <= 0) { Close(false); return; }
            TickBind();
            EnemyAct();
            if (playerHp <= 0) { Close(false); return; }
            turn++;
            energy = Math.Min(data.playerEnergyMax, energy + data.playerEnergyPerTurn);
            if (camouflage > 0) camouflage--;
            if (surviveLeft > 0)
            {
                surviveLeft--;
                if (stage.kind == "survive" && wave == 0 && surviveLeft == stage.surviveTurns - 2)
                { wave = 1; SpawnWave(stage.wave1); }
                if (stage.kind == "survive" && wave == 1 && stage.wave2 != null && stage.wave2.Length > 0 && surviveLeft == 1)
                { wave = 2; SpawnWave(stage.wave2); }
                if (surviveLeft <= 0) { GrantAndClose(true); return; }
            }
            if (puzzleLeft > 0)
            {
                puzzleLeft--;
                bool done = stage.kind == "final_puzzle" ? puzzleStep >= 4 : switchesOn >= stage.switches;
                if (done) { GrantAndClose(true); return; }
                if (puzzleLeft <= 0) SpawnWave(stage.failEnemies);
            }
            if (stage.kind == "escape" && turn > stage.escapeTurns && cell < stage.cells - 1) { Close(false); return; }
            if (AllDead() && stage.kind != "stealth" && stage.kind != "bridge" && stage.kind != "lasers" &&
                stage.kind != "escape" && stage.kind != "survive" && stage.kind != "puzzle" && stage.kind != "final_puzzle")
            { GrantAndClose(true); return; }
            Refresh();
        }

        private void TickBind()
        {
            bool any = false;
            foreach (var foe in foes) if (foe.alive && foe.bound > 0) any = true;
            if (!any) return;
            bindTimer--;
            if (bindTimer > 0) return;
            int splash = 0;
            foreach (var foe in foes)
            {
                if (!foe.alive || foe.bound == 0) continue;
                splash += foe.maxHp * (stage.splashPct > 0 ? stage.splashPct : 50) / 100;
                foe.alive = false; foe.hp = 0;
            }
            if (stage.kind == "bind" && splash > 0) Hurt(splash);
        }

        private void EnemyAct()
        {
            foreach (var foe in foes)
            {
                if (!foe.alive) continue;
                if (foe.miss > 0) { foe.miss--; continue; }
                if (camouflage > 0 && (stage.kind == "stealth" || stage.kind == "clones" || stage.kind == "mirrors")) continue;
                if (foe.bound > 0) continue;
                int dmg = foe.dmg;
                if (foe.id == "clone" && !string.IsNullOrEmpty(foe.copiedSkill)) dmg = data.basicAttack;
                ApplyBossRules(foe, ref dmg);
                if (interceptReady > 0 && stage.interceptChance > 0 && UnityEngine.Random.Range(0, 100) < stage.interceptChance)
                { energy = Math.Min(data.playerEnergyMax, energy + 1); interceptReady = 0; }
                Hurt(dmg);
            }
            if (stage.kind == "boss_copy" && turn % 2 == 0 && Count("clone") < 3)
                foes.Add(new Unit { id = "clone", name = "Копия", hp = 10, maxHp = 10, dmg = data.basicAttack, alive = true, copiedSkill = data.skills[0] });
            if (stage.kind == "boss_arch")
            {
                var boss = FirstOf("boss");
                if (boss != null && boss.hp > 40 && turn % 2 == 0) SummonDrones(2);
            }
            if (stage.kind == "boss_float" && !summoned) { SummonDrones(2); summoned = true; }
        }

        private void ApplyBossRules(Unit foe, ref int dmg)
        {
            if (foe.id != "boss") return;
            if (stage.kind == "boss_watch")
            {
                if (foe.shield <= 0) rageOn = turn >= 3;
                if (rageOn) dmg = 7;
                if (foe.shield <= 0 && turn % 3 == 0) Write("Стирание");
            }
            if (stage.kind == "boss_copy")
            {
                if (turn >= 3) damageType = "противоположный";
                if (turn >= 5 && cloneExplode == 0)
                {
                    cloneExplode = 1;
                    Hurt(5);
                }
            }
            if (stage.kind == "miniboss" || stage.kind == "boss_float")
            {
                if (turn % 2 == 0) typeAlt = !typeAlt;
                if (stage.kind == "boss_float" && turn >= 3 && turn % 2 == 0 &&
                    UnityEngine.Random.Range(0, 100) < 25) missTurns = 1;
                if (stage.kind == "boss_float" && turn >= 5) dmg = 8;
            }
            if (stage.kind == "boss_arch")
            {
                if (foe.hp > 40) { foe.shield = Math.Max(foe.shield, 12); dmg = 6; }
                else if (foe.hp > 20) { dmg = 7; }
                else
                {
                    dmg = 9;
                    if (turn % 2 == 0) Hurt(dmg);
                }
            }
        }

        private void Hit(Unit target, int dmg)
        {
            if (target.shield > 0 && !target.shieldOpen && !rewriteReady)
            {
                int soak = Math.Min(target.shield, dmg);
                target.shield -= soak;
                dmg -= soak;
                if (dmg <= 0) { Write(target.name); return; }
            }
            rewriteReady = false;
            target.hp -= dmg;
            if (stage.kind == "reactor" && BoundCount() >= 3)
            {
                int share = dmg * stage.sharePct / 100;
                foreach (var foe in foes) if (foe.alive && foe != target) foe.hp -= share;
            }
            if (target.hp <= 0) { target.alive = false; target.hp = 0; }
            Write(target.name);
        }

        private void Hurt(int dmg) { playerHp -= dmg; Write("HP " + playerHp); }

        private bool AllDead() { foreach (var foe in foes) if (foe.alive) return false; return foes.Count > 0; }
        private int Count(string id) { int n = 0; foreach (var foe in foes) if (foe.alive && foe.id == id) n++; return n; }
        private int BoundCount() { int n = 0; foreach (var foe in foes) if (foe.alive && foe.bound > 0) n++; return n; }
        private Unit FirstAlive() { foreach (var foe in foes) if (foe.alive) return foe; return null; }
        private Unit FirstOf(string id) { foreach (var foe in foes) if (foe.alive && foe.id == id) return foe; return null; }
        private bool LaserOn() => turn % stage.laserCycle != 0;
        private bool InVision()
        {
            if (camouflage > 0) return false;
            foreach (var foe in foes)
            {
                if (!foe.alive || foe.id != "patrol") continue;
                int dist = Math.Abs(cell - foe.cell);
                if (dist <= stage.visionRadius && stage.visionAngle >= 90) return true;
            }
            return false;
        }
        private int CurrentPatrolDmg() { foreach (var foe in foes) if (foe.alive && foe.id == "patrol") return foe.dmg; return 3; }
        private int SkillLevel(string skill) => Math.Max(1, PlayerPrefs.GetInt("GLIKA_TZ_SKILL_" + skill, 1));

        private void ShowEpilogue()
        {
            Make("СТЕРЕТЬ ЯДРО", 560, 400, () => FinishEnding("A"));
            Make("ПЕРЕПИСАТЬ ЯДРО", 960, 400, () => FinishEnding("B"));
            if (AllSkillsMax()) Make("СВЯЗАТЬ ЯДРО", 1360, 400, () => FinishEnding("C"));
            Write("Архитектор: «Ты выбрал… стереть или переписать?»");
        }

        private bool AllSkillsMax()
        {
            foreach (var skill in data.skills) if (SkillLevel(skill) < 3) return false;
            return true;
        }

        private void FinishEnding(string code)
        {
            PlayerPrefs.SetString("GLIKA_TZ_ENDING", code);
            PlayerPrefs.Save();
            GrantAndClose(true);
        }

        private void GrantAndClose(bool won)
        {
            if (won && stage != null)
            {
                bool first = stage.n > CampaignProgress.HighestCompletedStage;
                CampaignProgress.RecordVictory(stage.n, stage.credits, 0);
                if (first && stage.cores > 0)
                    PlayerPrefs.SetInt("GLIKA_TZ_CORES", PlayerPrefs.GetInt("GLIKA_TZ_CORES", 0) + stage.cores);
                if (stage.unlockErase) PlayerPrefs.SetInt("GLIKA_TZ_ERASE", 1);
                PlayerPrefs.Save();
            }
            Close(won);
        }

        private void Refresh()
        {
            if (hud == null || stage == null || data == null) return;
            hud.text = stage.title + "   HP " + playerHp + "/" + playerMax + "   ЭН " + energy + "/" + data.playerEnergyMax +
                "   ХОД " + turn + "   ЯДРА " + PlayerPrefs.GetInt("GLIKA_TZ_CORES", 0);
        }

        private void Write(string text) { if (log != null) log.text = text; Refresh(); }

        private void Close(bool won)
        {
            var cb = finished; finished = null;
            if (active == this) active = null;
            Destroy(gameObject);
            if (cb != null) cb(won);
        }
    }
}
