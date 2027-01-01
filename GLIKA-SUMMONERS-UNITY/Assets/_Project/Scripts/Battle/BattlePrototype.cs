using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace Glika.Summoners
{
    public sealed partial class BattlePrototype : MonoBehaviour
    {
        private readonly List<Combatant> allies = new List<Combatant>();
        private readonly List<Combatant> enemies = new List<Combatant>();
        private readonly List<Combatant> turnQueue = new List<Combatant>();
        private readonly Dictionary<Combatant, GameObject> visuals = new Dictionary<Combatant, GameObject>();
        private readonly Dictionary<Combatant, Transform> healthBars = new Dictionary<Combatant, Transform>();
        private readonly Dictionary<Combatant, GameObject> targetMarkers = new Dictionary<Combatant, GameObject>();
        private Text statusText, turnText, logText, combatActionHint;
        private Button ultimateButton, attackButton, skillButton, defendButton, targetButton, continueButton;
        private Button previousStageButton, nextStageButton, startStageButton, shopButton, shopCloseButton, guardianButton;
        private Button collectionButton, collectionCloseButton;
        private Button pauseButton, resumeButton, returnToCampaignButton, returnAfterBattleButton;
        private GameObject pausePanel;
        private RectTransform safeAreaRoot;
        private Rect lastSafeArea = new Rect(-1f, -1f, -1f, -1f);
        private Transform arenaRoot;
        private bool paused;
        private Text collectionText, stageInfoText;
        private CollectionRosterPanel rosterPanel;
        private readonly List<Button> shopItemButtons = new List<Button>();
        private bool shopOpen, collectionOpen;
        private int selectedGuardianIndex;
        private int selectedStageNumber = 1;
        private bool battleStarted;
        private string squadBuildError;
        private readonly PassiveEventBus passiveEventBus = new PassiveEventBus();
        private readonly System.Collections.Generic.Dictionary<Combatant, System.Collections.Generic.List<PassiveRuntimeState>> passiveStatesByOwner =
            new System.Collections.Generic.Dictionary<Combatant, System.Collections.Generic.List<PassiveRuntimeState>>();
        private readonly PassiveDeathEventTracker passiveDeathEventsSent = new PassiveDeathEventTracker();
        private BattlePassiveExecutionContext passiveExecutionContext;
        private bool passiveDispatchInProgress;
        private bool drainingPassiveDeaths;
        private Combatant active, selectedTarget;
        private int round;
        private bool battleOver;
        private bool enemyTurnPending;
        private float lastPlayerActionTime = -1f;
        private CampaignStageDefinition currentStage;

        private static readonly CreatureSpec[] PlayerRoster =
        {
            new CreatureSpec("IGNIS", "FIRE", 125, 24, 13, 18, new Color(1f,.30f,.12f)),
            new CreatureSpec("SHIP", "EARTH", 145, 13, 17, 15, new Color(.25f,.82f,.38f)),
            new CreatureSpec("BRUM", "EARTH", 175, 17, 23, 8, new Color(.66f,.48f,.28f)),
            new CreatureSpec("FROST", "WATER", 120, 19, 12, 17, new Color(.32f,.78f,1f)),
            new CreatureSpec("VOLT", "AIR", 112, 21, 11, 23, new Color(1f,.86f,.22f))
        };
        private static readonly CreatureSpec[] EnemyRoster =
        {
            new CreatureSpec("CINDER", "FIRE", 112, 17, 11, 15, new Color(.75f,.22f,.16f)),
            new CreatureSpec("MOSS", "EARTH", 132, 13, 15, 12, new Color(.19f,.52f,.25f)),
            new CreatureSpec("BASALT", "EARTH", 158, 16, 19, 7, new Color(.42f,.35f,.30f)),
            new CreatureSpec("GLACIER", "WATER", 116, 18, 11, 14, new Color(.23f,.55f,.78f)),
            new CreatureSpec("SPARK", "AIR", 108, 19, 10, 20, new Color(.78f,.68f,.18f))
        };

        private sealed class CreatureSpec
        {
            public readonly string Name, Element, CreatureId, InstanceId, SkillName, SkillEffect, SkillTargetRule;
            public readonly float SkillPower, SkillChainDamageRatio;
            public readonly int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower;
            public readonly bool SkillChainToNextEnemy;
            public readonly int Level;
            public readonly int Hp, Attack, Defense, Speed;
            public readonly Color Color;
            public readonly CreatureDefinition Definition;
            public CreatureSpec(string name, string element, int hp, int attack, int defense, int speed, Color color, string skillName=null, string skillEffect=null, float skillPower=1f, int skillCooldown=3, string skillTargetRule=null, int skillDuration=0, int skillSecondaryPower=0, bool skillChainToNextEnemy=false, float skillChainDamageRatio=.5f, int level=1, string creatureId=null, string instanceId=null, CreatureDefinition definition=null)
            { Name=name; Element=element; CreatureId=string.IsNullOrEmpty(creatureId)?name:creatureId; InstanceId=instanceId; Hp=hp; Attack=attack; Defense=defense; Speed=speed; Color=color; SkillName=skillName; SkillEffect=skillEffect; SkillPower=skillPower; SkillCooldownTurns=skillCooldown; SkillTargetRule=skillTargetRule; SkillDurationTurns=skillDuration; SkillSecondaryPower=skillSecondaryPower; SkillChainToNextEnemy=skillChainToNextEnemy; SkillChainDamageRatio=skillChainDamageRatio; Level=Mathf.Max(1,level); Definition=definition; }
        }
        private sealed class Combatant
        {
            public string Name, Element, CreatureId, InstanceId, SkillName, SkillEffect, SkillTargetRule;
            public SkillDefinition SignatureSkill;
            public CreatureDefinition Definition;
            public float SkillPower, SkillChainDamageRatio;
            public int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower, BuffTurns, BuffAttackBonus;
            public bool SkillChainToNextEnemy;
            public AbilityRuntimeState AbilityState;
            public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, UltimateCooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns;
            public bool IsAlly, IsBoss, Defending, BossAbilityPrimed, BossPhaseTwo;
            public int Lane;
            public float AtbGauge;
            public int BossTurnCount;
            public bool Alive => Hp > 0;
        }

        private Canvas backdropCanvas;
        private RawImage backdropImage;
        private string backdropScene;

        // In the menu the picture covers the empty arena; in battle it sits behind it.
        private void UpdateBackdrop()
        {
            var view = Camera.main;
            if (view == null) return;
            if (backdropCanvas == null)
            {
                var holder = new GameObject("Backdrop");
                backdropCanvas = holder.AddComponent<Canvas>();
                backdropCanvas.renderMode = RenderMode.ScreenSpaceCamera;
                backdropCanvas.sortingOrder = -100;
                var picture = new GameObject("Picture", typeof(RectTransform));
                picture.transform.SetParent(holder.transform, false);
                backdropImage = picture.AddComponent<RawImage>();
                backdropImage.raycastTarget = false;
                var fit = picture.AddComponent<AspectRatioFitter>();
                fit.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fit.aspectRatio = 1846f / 852f;
            }
            // the menu keeps the temple; every fight gets the arena of its region or of its boss
            string scene = !battleStarted || currentStage == null ? "backdrop" :
                currentStage.BossId == "CINDER_ALPHA" ? "arena_fire" :
                currentStage.BossId == "MATRIX_SOVEREIGN" ? "arena_void" :
                currentStage.ArenaId == "deepwood" ? "arena_deepwood" :
                currentStage.ArenaId == "frozen_ruins" ? "arena_frozen" : "arena_emerald";
            if (backdropScene != scene)
            {
                backdropScene = scene;
                backdropImage.texture = Resources.Load<Texture2D>("Menu/" + scene);
            }
            backdropCanvas.worldCamera = view;
            backdropCanvas.planeDistance = battleStarted ? 80f : 1f;
            float light = battleStarted ? .82f : shopOpen || collectionOpen ? .35f : .75f;
            backdropImage.color = new Color(light, light, light, 1f);
            if (logText != null) logText.gameObject.SetActive(!collectionOpen);
            if (statusText != null) statusText.gameObject.SetActive(!collectionOpen);
            if (turnText != null) turnText.gameObject.SetActive(!collectionOpen);
            if (stageInfoText != null && !battleStarted) stageInfoText.gameObject.SetActive(!shopOpen && !collectionOpen);
        }

        private void Update()
        {
            UpdateBackdrop();
            TickAtbGauge();
            TickAutoBattle();
            UpdateUi();
            if (safeAreaRoot != null && Screen.safeArea != lastSafeArea)
                ApplySafeArea();
            EnsureCombatControlsVisible();
        }

        // Derive action-row visibility from battle state so menu transitions cannot hide it.
        private void EnsureCombatControlsVisible()
        {
            bool inBattle = battleStarted && !battleOver;
            if (attackButton != null && attackButton.gameObject.activeSelf != inBattle)
                attackButton.gameObject.SetActive(inBattle);
            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)
                skillButton.gameObject.SetActive(inBattle);
            if (ultimateButton != null && ultimateButton.gameObject.activeSelf != inBattle)
                ultimateButton.gameObject.SetActive(inBattle);
            if (autoButton != null && autoButton.gameObject.activeSelf != inBattle)
                autoButton.gameObject.SetActive(inBattle);
            if (speedButton != null && speedButton.gameObject.activeSelf != inBattle)
                speedButton.gameObject.SetActive(inBattle);
            if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)
                defendButton.gameObject.SetActive(inBattle);
            if (targetButton != null && targetButton.gameObject.activeSelf != inBattle)
                targetButton.gameObject.SetActive(inBattle);

            if (combatActionHint != null)
            {
                combatActionHint.gameObject.SetActive(inBattle);
                if (inBattle)
                {
                    bool playerTurn = !paused && !enemyTurnPending && active != null && active.IsAlly;
                    combatActionHint.text = playerTurn
                        ? (selectedTarget == null ? "ВАШ ХОД — ВЫБЕРИТЕ ЦЕЛЬ И ДЕЙСТВИЕ" : "ЦЕЛЬ ВЫБРАНА — ВЫБЕРИТЕ ДЕЙСТВИЕ")
                        : "ХОД ПРОТИВНИКА — ОЖИДАЙТЕ";
                }
            }
        }

        private void ApplySafeArea()
        {
            if (Screen.width <= 0 || Screen.height <= 0) return;
            Rect area = Screen.safeArea;
            lastSafeArea = area;
            safeAreaRoot.anchorMin = new Vector2(area.xMin / Screen.width, area.yMin / Screen.height);
            safeAreaRoot.anchorMax = new Vector2(area.xMax / Screen.width, area.yMax / Screen.height);
            safeAreaRoot.offsetMin = Vector2.zero;
            safeAreaRoot.offsetMax = Vector2.zero;
        }

        private void Start()
        {
            selectedStageNumber = CampaignProgress.HighestUnlockedStage;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            Application.targetFrameRate = 60;
            RenderSettings.ambientLight = new Color(.38f,.46f,.48f);
            BuildArena(); BuildCamera(); BuildHud(); LayoutUi();
            string startupMessage = "CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.";
            if (!CollectionRosterService.StarterRewardClaimed)
            {
                if (SummonService.TryClaimStarterRare(out SummonResult starter, out string starterError))
                    startupMessage = "ПОДАРОК: " + starter.DisplayName + " теперь в вашей коллекции.";
                else
                    Debug.LogWarning("[GLIKA] Starter reward was not granted: " + starterError);
            }
            if (PlayerPrefs.GetInt("GLIKA_starter_scrolls", 0) == 0 && CampaignProgress.GrantSummonScroll("BASIC", 3))
            {
                PlayerPrefs.SetInt("GLIKA_starter_scrolls", 1);
                PlayerPrefs.Save();
                startupMessage += "\nПОДАРОК: 3 СВИТКА ПРИЗЫВА.";
            }
            WriteLog(startupMessage);
            ShowStageSelection();
        }

        private void PauseBattle()
        {
            if (!battleStarted || battleOver || paused) return;
            paused = true;
            Time.timeScale = 0f;
            SetButtons(false);
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (pausePanel != null) pausePanel.SetActive(true);
        }

        private void ResumeBattle()
        {
            Time.timeScale = 1f;
            paused = false;
            if (pausePanel != null) pausePanel.SetActive(false);
            if (pauseButton != null) pauseButton.gameObject.SetActive(battleStarted && !battleOver);
            SetButtons(!battleOver && active != null && active.IsAlly);
            RefreshHud();
        }

        private void ReturnToCampaign()
        {
            CancelInvoke(nameof(EnemyTurn));
            enemyTurnPending = false;
            Time.timeScale = 1f;
            paused = false;
            if (pausePanel != null) pausePanel.SetActive(false);
            bool won = battleOver && !enemies.Any(x => x.Alive);
            foreach (var visual in visuals.Values)
                if (visual != null) Destroy(visual);
            allies.Clear(); enemies.Clear(); turnQueue.Clear();
            visuals.Clear(); healthBars.Clear(); targetMarkers.Clear();
            ClearTargetSelection();
            selectedStageNumber = currentStage == null || won ? CampaignProgress.HighestUnlockedStage : currentStage.StageNumber;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            battleStarted = false; battleOver = false; round = 0; active = null;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            SetButtons(false);
            BuildArena();
            BuildCamera();
            ShowStageSelection();
        }

        private void OnApplicationPause(bool applicationPaused)
        {
            if (applicationPaused && battleStarted && !battleOver)
                PauseBattle();
        }

        private void OnDestroy()
        {
            CancelInvoke();
            enemyTurnPending = false;
            Time.timeScale = 1f;
        }

        private void BuildArena()
        {
            if (arenaRoot != null) Destroy(arenaRoot.gameObject);
            var existingObjects = new HashSet<int>(
                FindObjectsByType<GameObject>(FindObjectsSortMode.None).Select(x => x.GetInstanceID()));
            string arenaId = currentStage == null ? "emerald_valley" : currentStage.ArenaId;
            bool deepwood = arenaId == "deepwood";
            bool frozen = arenaId == "frozen_ruins";
            Color floorColor = frozen ? new Color(.035f,.09f,.16f) :
                deepwood ? new Color(.025f,.105f,.055f) : new Color(.025f,.075f,.065f);
            Color runeColor = frozen ? new Color(.18f,.72f,1f) :
                deepwood ? new Color(.18f,.68f,.24f) : new Color(.08f,.48f,.28f);
            Color beaconColor = frozen ? new Color(.35f,.86f,1f) :
                deepwood ? new Color(.32f,.92f,.3f) : new Color(.12f,.95f,.48f);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.name = frozen ? "Frozen Ruins Battlefield" : deepwood ? "Deepwood Battlefield" : "Emerald Battlefield";
            floor.transform.position = new Vector3(0,-.42f,0);
            floor.transform.localScale = new Vector3(17,.6f,10);
            SetMaterial(floor,floorColor);
            for (int i=-8;i<=8;i++)
            {
                var line=GameObject.CreatePrimitive(PrimitiveType.Cube);
                line.name="Emerald Rune";
                line.transform.position=new Vector3(i,-.105f,0);
                line.transform.localScale=new Vector3(.018f,.012f,9);
                SetMaterial(line,runeColor);
                Destroy(line.GetComponent<Collider>());
            }
            for (int side=-1;side<=1;side+=2)
            {
                var pillar=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                pillar.name="Ancient Pillar";
                pillar.transform.position=new Vector3(side*7,.65f,0);
                pillar.transform.localScale=new Vector3(.38f,1.1f,.38f);
                SetMaterial(pillar,new Color(.07f,.19f,.15f));
                var crystal=GameObject.CreatePrimitive(PrimitiveType.Sphere);
                crystal.name="Emerald Beacon";
                crystal.transform.position=new Vector3(side*7,1.9f,0);
                crystal.transform.localScale=new Vector3(.42f,.72f,.42f);
                SetMaterial(crystal,beaconColor);
                Destroy(crystal.GetComponent<Collider>());
            }
            for (int lane=0;lane<5;lane++)
            {
                float z=(lane-2)*1.5f;
                var allyPad=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                allyPad.name="Summoner Rune";
                allyPad.transform.position=new Vector3(-LaneX(lane),-.08f,z);
                allyPad.transform.localScale=new Vector3(1.05f,.035f,1.05f);
                SetMaterial(allyPad,runeColor);
                Destroy(allyPad.GetComponent<Collider>());
                var enemyPad=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                enemyPad.name="Corruption Rune";
                enemyPad.transform.position=new Vector3(LaneX(lane),-.075f,z);
                enemyPad.transform.localScale=new Vector3(1.05f,.035f,1.05f);
                SetMaterial(enemyPad,new Color(.42f,.12f,.16f));
                Destroy(enemyPad.GetComponent<Collider>());
            }
            // Region landmarks make the three campaign chapters visually distinct.
            for (int i = 0; i < 6; i++)
            {
                float x = -6.5f + i * 2.6f;
                float zOffset = i % 2 == 0 ? 4.25f : -4.25f;
                if (frozen)
                {
                    var shard = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                    shard.name = "Frozen Crystal Spire";
                    shard.transform.position = new Vector3(x, .72f, zOffset);
                    shard.transform.localScale = new Vector3(.28f, 1.15f + (i % 3) * .32f, .28f);
                    shard.transform.rotation = Quaternion.Euler(0, 0, (i % 2 == 0 ? -1 : 1) * 12f);
                    SetMaterial(shard, new Color(.24f,.72f,1f));
                    Destroy(shard.GetComponent<Collider>());
                }
                else if (deepwood)
                {
                    var trunk = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                    trunk.name = "Ancient Deepwood Tree";
                    trunk.transform.position = new Vector3(x, .72f, zOffset);
                    trunk.transform.localScale = new Vector3(.32f, 1.1f, .32f);
                    SetMaterial(trunk, new Color(.18f,.12f,.065f));
                    var canopy = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                    canopy.name = "Deepwood Canopy";
                    canopy.transform.position = new Vector3(x, 2.05f, zOffset);
                    canopy.transform.localScale = new Vector3(1.05f, 1.35f, 1.05f);
                    SetMaterial(canopy, new Color(.08f,.34f,.13f));
                    Destroy(trunk.GetComponent<Collider>());
                    Destroy(canopy.GetComponent<Collider>());
                }
                else
                {
                    var monolith = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    monolith.name = "Emerald Valley Monolith";
                    monolith.transform.position = new Vector3(x, .55f, zOffset);
                    monolith.transform.localScale = new Vector3(.42f, 1.15f, .38f);
                    monolith.transform.rotation = Quaternion.Euler(0, i * 17f, 0);
                    SetMaterial(monolith, new Color(.045f,.22f,.16f));
                    Destroy(monolith.GetComponent<Collider>());
                }
            }
            var lightObject=new GameObject("Emerald Key Light");
            var light=lightObject.AddComponent<Light>();
            light.type=LightType.Directional;
            light.intensity=1.25f;
            light.color=frozen ? new Color(.72f,.86f,1f) :
                deepwood ? new Color(.78f,1f,.76f) : new Color(1f,.86f,.68f);
            light.shadows=LightShadows.Soft;
            light.shadowStrength=.72f;
            lightObject.transform.rotation=Quaternion.Euler(48,-28,0);
            var fillObject=new GameObject("Arena Ambient Fill");
            var fill=fillObject.AddComponent<Light>();
            fill.type=LightType.Point;
            fill.range=15f;
            fill.intensity=.8f;
            fill.color=beaconColor;
            fill.transform.position=new Vector3(0,4f,1f);

            foreach (var piece in FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                if (!existingObjects.Contains(piece.gameObject.GetInstanceID()))
                    piece.enabled = false;

            var root = new GameObject("Campaign Arena");
            arenaRoot = root.transform;
            foreach (var sceneObject in FindObjectsByType<GameObject>(FindObjectsSortMode.None))
            {
                if (!existingObjects.Contains(sceneObject.GetInstanceID()) && sceneObject != root)
                    sceneObject.transform.SetParent(arenaRoot, true);
            }
        }

        private void BuildCombatants()
        {
            var owned = CollectionRosterService.GetAll();
            var definitionById = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures")
                .Where(x => x != null && !string.IsNullOrEmpty(x.CreatureId))
                .GroupBy(x => x.CreatureId, StringComparer.Ordinal)
                .ToDictionary(x => x.Key, x => x.First(), StringComparer.Ordinal);
            var squadSlots = SquadRosterService.GetSlots();
            bool hasAssignedSquad = squadSlots.Any(x => !string.IsNullOrEmpty(x));
            int allyIndex = 0;
            int assignedCount = 0;
            int invalidCount = 0;
            squadBuildError = null;
            foreach (string instanceId in squadSlots)
            {
                if (string.IsNullOrEmpty(instanceId)) continue;
                assignedCount++;
                var instance = owned.FirstOrDefault(x => x.InstanceId == instanceId);
                if (instance == null)
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: один из назначенных бойцов отсутствует в коллекции. Проверьте состав.";
                    continue;
                }
                if (!SummonService.TryGetCreatureStats(instance.CreatureId, out int hp, out int attack, out int defense, out int speed, out string element))
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: для одного из бойцов нет корректных характеристик в каталоге.";
                    continue;
                }
                float starMultiplier = CollectionRosterService.GetStarStatMultiplier(instanceId);
                hp = Mathf.Max(1, Mathf.RoundToInt(hp * starMultiplier));
                attack = Mathf.Max(1, Mathf.RoundToInt(attack * starMultiplier));
                defense = Mathf.Max(1, Mathf.RoundToInt(defense * starMultiplier));
                string name = SummonService.GetCreatureName(instance.CreatureId);
                if (!SummonService.TryGetCreatureSkillData(instance.CreatureId, out string skillName, out string skillEffect, out float skillPower, out int skillCooldown, out string skillTarget, out int skillDuration, out int skillSecondaryPower, out bool skillChain, out float skillChainRatio))
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: у одного из бойцов отсутствует корректный навык. Проверьте каталог существ.";
                    Debug.LogError("[GLIKA] Missing or invalid signature skill for creature " + instance.CreatureId + ". Assigned squad was rejected.");
                    continue;
                }
                definitionById.TryGetValue(instance.CreatureId, out var creatureDefinition);
                if (creatureDefinition == null)
                    Debug.LogWarning("[GLIKA] No CreatureDefinition asset for " + instance.CreatureId + "; legacy catalog skill data will be used.");
                var spec = new CreatureSpec(name, element.ToUpperInvariant(), hp, attack, defense, speed,
                    SummonedElementColor(element), skillName, skillEffect, skillPower, skillCooldown, skillTarget,
                    skillDuration, skillSecondaryPower, skillChain, skillChainRatio, instance.Level,
                    instance.CreatureId, instance.InstanceId, creatureDefinition);
                allies.Add(CreateCombatant(spec, true, allyIndex++));
            }
            if (assignedCount > 0 && (invalidCount > 0 || allies.Count != assignedCount))
            {
                allies.Clear();
                if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: не удалось проверить всех назначенных бойцов. Проверьте состав и повторите попытку.";
            }
            // If no collection squad is assigned, use the authored ScriptableObject starter roster.
            if (allyIndex == 0 && !hasAssignedSquad)
            {
                var starterDefinitions = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures");
                var starterById = new Dictionary<string, CreatureDefinition>(StringComparer.Ordinal);
                foreach (var definition in starterDefinitions)
                    if (definition != null && !string.IsNullOrEmpty(definition.CreatureId) && !starterById.ContainsKey(definition.CreatureId))
                        starterById.Add(definition.CreatureId, definition);
                bool hasCompleteStarter = PlayerRoster.All(x => starterById.ContainsKey(x.Name));
                if (hasCompleteStarter)
                {
                    for (int i = 0; i < PlayerRoster.Length; i++)
                    {
                        var definition = starterById[PlayerRoster[i].Name];
                        var starterSpec = new CreatureSpec(definition.DisplayName, definition.Element.ToString().ToUpperInvariant(),
                            definition.MaxHealth, definition.Attack, definition.Defense, definition.Speed, definition.AccentColor,
                            definition: definition);
                        allies.Add(CreateCombatant(starterSpec, true, i));
                    }
                }
                else
                {
                    for (int i = 0; i < PlayerRoster.Length; i++) allies.Add(CreateCombatant(PlayerRoster[i], true, i));
                }
            }

            string[] enemyIds = currentStage != null ? currentStage.EnemyIds : new[] { "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK" };
            for (int i = 0; i < enemyIds.Length; i++)
            {
                var enemySpec = EnemyRoster.FirstOrDefault(x => x.Name == enemyIds[i]);
                if (enemySpec != null) enemies.Add(CreateCombatant(enemySpec, false, i));
            }
        }

        private Color SummonedElementColor(string element)
        {
            switch ((element ?? string.Empty).ToUpperInvariant())
            {
                case "FIRE": return new Color(1f,.30f,.12f);
                case "EARTH": return new Color(.66f,.48f,.28f);
                case "WATER": return new Color(.32f,.78f,1f);
                case "AIR": return new Color(1f,.86f,.22f);
                default: return new Color(.55f,.65f,.7f);
            }
        }

        private Combatant CreateCombatant(CreatureSpec spec,bool ally,int lane)
        {
            bool isBoss = !ally && currentStage != null && currentStage.IsBossStage &&
                          lane == currentStage.EnemyIds.Length - 1;
            string displayName = isBoss ? currentStage.BossId.Replace('_', ' ') : spec.Name;
            float stageSteps = currentStage == null ? 0f : Mathf.Max(0, currentStage.StageNumber - 1);
            // A gentle early curve becomes more demanding in later chapters.
            float stageScale = !ally && currentStage != null
                ? 1f + stageSteps * 0.04f + stageSteps * stageSteps * 0.0008f
                : 1f;
            int creatureLevel = ally ? Mathf.Max(spec.Level, CampaignProgress.GetCreatureLevel(spec.CreatureId ?? spec.Name)) : 1;
            float growth = ally ? 1f + (creatureLevel - 1) * 0.035f : 1f;
            EquipmentDefinition equipment = ally ? CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name) : null;
            RuneStatBonuses runes = ally ? CampaignProgress.GetRuneBonuses(spec.InstanceId) : default(RuneStatBonuses);
            int maxHp = Mathf.RoundToInt((spec.Hp * growth * stageScale * (isBoss ? 2.3f : 1f) +
                (equipment == null ? 0 : equipment.Health) + runes.Health) * (1f + runes.HealthPercent));
            string combatElement = isBoss ? BossElement(currentStage.BossId) : spec.Element;
            var unit=new Combatant{Name=displayName,Element=combatElement,MaxHp=maxHp,Hp=maxHp,
                Attack=Mathf.RoundToInt((spec.Attack * growth * stageScale * (isBoss ? 1.45f : 1f) +
                    (equipment == null ? 0 : equipment.Attack) + runes.Attack) * (1f + runes.AttackPercent)),
                Defense=Mathf.RoundToInt((spec.Defense * growth * stageScale * (isBoss ? 1.25f : 1f) +
                    (equipment == null ? 0 : equipment.Defense) + runes.Defense) * (1f + runes.DefensePercent)),
                Speed=Mathf.Max(1, Mathf.RoundToInt((spec.Speed + (equipment == null ? 0 : equipment.Speed) +
                    runes.Speed) * (1f + runes.SpeedPercent))),CreatureId=spec.CreatureId,InstanceId=spec.InstanceId,SkillName=spec.SkillName,SkillEffect=spec.SkillEffect,SkillPower=spec.SkillPower,SkillCooldownTurns=spec.SkillCooldownTurns,SkillDurationTurns=spec.SkillDurationTurns,SkillSecondaryPower=spec.SkillSecondaryPower,SkillChainToNextEnemy=spec.SkillChainToNextEnemy,SkillChainDamageRatio=spec.SkillChainDamageRatio,SkillTargetRule=spec.SkillTargetRule,SignatureSkill=ally && spec.Definition != null ? spec.Definition.SignatureSkill : null,Definition=spec.Definition,IsAlly=ally,IsBoss=isBoss,Lane=lane};
            if (ally)
                unit.Hp = Mathf.Clamp(Mathf.RoundToInt(maxHp * (!string.IsNullOrEmpty(spec.InstanceId) ? CollectionRosterService.GetHealthPermille(spec.InstanceId) : CampaignProgress.GetCreatureHealthPermille(spec.CreatureId ?? spec.Name)) / 1000f), 1, maxHp);
            var root=new GameObject(displayName);
            if (isBoss) root.transform.localScale = Vector3.one * 1.35f;
            root.transform.position=new Vector3(ally?-LaneX(lane):LaneX(lane),.05f,(lane-2)*1.5f);
            string visualId = ally ? spec.Name : isBoss ? BossVisualId(currentStage.BossId) : EnemyVisualId(spec.Name);
            Color visualAccent = isBoss ? BossAccent(currentStage.BossId) : spec.Color;
            var model=GuardianVisualFactory.Create(visualId,visualAccent,!ally,root.transform,isBoss);
            StartCoroutine(AnimateIdle(model.transform));
            if (visualId == "BRUM")
                StartCoroutine(AnimateBrumBreathing(model.transform));
            // One generous body hit area makes enemy selection reliable on touch screens.
            // Keep it on the model root so taps on the torso, head or shoulders select the same unit.
            var hitArea=model.AddComponent<CapsuleCollider>();
            hitArea.direction=1;
            hitArea.center=new Vector3(0,.88f,0);
            hitArea.height=2.05f;
            hitArea.radius=.72f;
            var click=model.AddComponent<TargetClick>();
            click.Initialize(this,ally,lane);
            var label=new GameObject("Nameplate");
            label.transform.SetParent(root.transform,false);
            label.transform.localPosition=new Vector3(0,3.0f,0);
            if (Camera.main != null)
                label.transform.rotation=Quaternion.LookRotation(Camera.main.transform.position-label.transform.position);
            var text=label.AddComponent<TextMesh>();GlikaWorldText.ApplyFont(text);
            label.AddComponent<GlikaNameplateBillboard>();text.text=GlikaRussianLocalization.Translate(ally ? displayName+"  Lv."+creatureLevel : displayName);text.fontSize=isBoss?52:44;text.characterSize=.065f;
            text.anchor=TextAnchor.MiddleCenter;text.alignment=TextAlignment.Center;text.color=Color.white;
            var bar=GameObject.CreatePrimitive(PrimitiveType.Cube);
            bar.name="HealthBar";bar.transform.SetParent(root.transform,false);
            bar.transform.localPosition=new Vector3(0,-.22f,-.9f);bar.transform.localScale=new Vector3(1.05f,.075f,.12f);
            SetMaterial(bar,new Color(.12f,.9f,.38f));Destroy(bar.GetComponent<Collider>());
            healthBars[unit]=bar.transform;visuals[unit]=root;
            {
                var marker=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name=ally ? "Ally Target Marker" : "Enemy Target Marker";marker.transform.SetParent(root.transform,false);
                marker.transform.localPosition=new Vector3(0,-.015f,0);
                marker.transform.localScale=new Vector3(1.45f,.018f,1.15f);
                SetMaterial(marker,ally ? new Color(.22f,.72f,1f) : new Color(.12f,1f,.72f));
                Destroy(marker.GetComponent<Collider>());marker.GetComponent<MeshRenderer>().enabled=false;MarkerGlow(marker.transform,ally);marker.SetActive(false);
                targetMarkers[unit]=marker;
            }
            return unit;
        }

        private string BossElement(string bossId)
        {
            switch (bossId)
            {
                case "CINDER_ALPHA": return "FIRE";
                case "MOSSHEART_COLOSSUS": return "EARTH";
                default: return "AIR";
            }
        }

        private Color BossAccent(string bossId)
        {
            switch (bossId)
            {
                case "CINDER_ALPHA": return new Color(1f,.2f,.055f);
                case "MOSSHEART_COLOSSUS": return new Color(.22f,.82f,.28f);
                default: return new Color(.16f,1f,.68f);
            }
        }

        private string BossVisualId(string bossId)
        {
            return bossId;
        }

        private string EnemyVisualId(string name)
        {
            return name;
        }

        private static float LaneX(int lane) { return lane % 2 == 0 ? 2.3f : 5.7f; }

        private void BuildCamera()
        {
            Camera mainCamera = Camera.main;
            GameObject go = mainCamera != null ? mainCamera.gameObject : GameObject.Find("Main Camera");
            if (go == null) go = new GameObject("Main Camera");
            go.tag = "MainCamera";

            // UnityEngine.Object overloads == for destroyed/missing native components.
            // The C# ?? operator does not use that Unity null semantics.
            Camera camera = go.GetComponent<Camera>();
            if (camera == null) camera = go.AddComponent<Camera>();
            if (go.GetComponent<PhysicsRaycaster>() == null)
                go.AddComponent<PhysicsRaycaster>();
            if (camera == null)
            {
                Debug.LogError("[GLIKA] Could not create the Main Camera component.");
                return;
            }

            // Lower, closer tactical view keeps the actual creature silhouettes readable.
            camera.transform.position=new Vector3(0,10.8f,-14.2f);
            camera.transform.rotation=Quaternion.Euler(32,0,0);
            camera.fieldOfView=37;
            camera.clearFlags=CameraClearFlags.SolidColor;
            camera.allowHDR=true;
            camera.allowMSAA=true;
            camera.backgroundColor=currentStage!=null&&currentStage.ArenaId=="frozen_ruins"?new Color(.015f,.045f,.085f):currentStage!=null&&currentStage.ArenaId=="deepwood"?new Color(.012f,.045f,.02f):new Color(.008f,.025f,.022f);
        }

        private void BuildHud()
        {
            var go=new GameObject("Battle HUD");
            var canvas=go.AddComponent<Canvas>();canvas.renderMode=RenderMode.ScreenSpaceOverlay;
            var scaler=go.AddComponent<CanvasScaler>();scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution=new Vector2(GlikaUi.Width,GlikaUi.Height);scaler.screenMatchMode=CanvasScaler.ScreenMatchMode.Expand;go.AddComponent<GraphicRaycaster>();
            var safeAreaObject = new GameObject("Safe Area");
            safeAreaObject.transform.SetParent(canvas.transform, false);
            safeAreaRoot = safeAreaObject.AddComponent<RectTransform>();
            ApplySafeArea();
            var es = FindFirstObjectByType<UnityEngine.EventSystems.EventSystem>();
            if (es == null)
            {
                var esObject = new GameObject("EventSystem");
                es = esObject.AddComponent<UnityEngine.EventSystems.EventSystem>();
            }
            if (es.GetComponent<UnityEngine.EventSystems.StandaloneInputModule>() == null)
                es.gameObject.AddComponent<UnityEngine.EventSystems.StandaloneInputModule>();
            statusText=MakeText(safeAreaRoot,"GLIKA  //  SUMMONERS",new Vector2(0,1),new Vector2(0,1),new Vector2(38,-28),30,TextAnchor.UpperLeft,new Color(.3f,1,.65f));
            turnText=MakeText(safeAreaRoot,"ROUND 1",new Vector2(1,1),new Vector2(1,1),new Vector2(-38,-28),24,TextAnchor.UpperRight,Color.white);
            stageInfoText=MakeText(safeAreaRoot,"",Vector2.zero,Vector2.zero,new Vector2(38,150),20,TextAnchor.UpperLeft,new Color(.72f,1f,.82f));
            stageInfoText.rectTransform.sizeDelta=new Vector2(820,150);
            MakeButton(safeAreaRoot,"PAUSE",new Vector2(.50f,.92f),new Vector2(150,54),PauseBattle,out pauseButton);
            pauseButton.gameObject.SetActive(false);
            pausePanel=new GameObject("Pause Overlay");
            pausePanel.transform.SetParent(safeAreaRoot,false);
            var pauseRect=pausePanel.AddComponent<RectTransform>();
            pauseRect.anchorMin=new Vector2(.5f,.5f);pauseRect.anchorMax=new Vector2(.5f,.5f);
            pauseRect.pivot=new Vector2(.5f,.5f);pauseRect.anchoredPosition=Vector2.zero;
            pauseRect.sizeDelta=new Vector2(650,430);
            var pauseImage=pausePanel.AddComponent<Image>();pauseImage.color=new Color(.008f,.035f,.025f,.97f);
            var pauseTitle=MakeText(pausePanel.transform,"GLIKA  //  PAUSED",new Vector2(.5f,.88f),new Vector2(.5f,.5f),Vector2.zero,34,TextAnchor.MiddleCenter,new Color(.3f,1f,.65f));
            pauseTitle.rectTransform.sizeDelta=new Vector2(600,80);
            MakeButton(pausePanel.transform,"RESUME",new Vector2(.5f,.58f),new Vector2(300,66),ResumeBattle,out resumeButton);
            MakeButton(pausePanel.transform,"RETURN TO CAMPAIGN",new Vector2(.5f,.34f),new Vector2(360,66),ReturnToCampaign,out returnToCampaignButton);
            pausePanel.SetActive(false);
            logText=MakeText(safeAreaRoot,"",new Vector2(0,1),new Vector2(0,1),new Vector2(38,-108),23,TextAnchor.UpperLeft,new Color(.75f,.92f,.82f));
            logText.rectTransform.sizeDelta = new Vector2(620,128);
            combatActionHint = MakeText(safeAreaRoot,"",new Vector2(.5f,.81f),new Vector2(.5f,.81f),Vector2.zero,28,TextAnchor.MiddleCenter,new Color(.55f,1f,.72f));
            combatActionHint.rectTransform.sizeDelta = new Vector2(1120,58);
            MakeButton(safeAreaRoot,"АТАКА",new Vector2(.20f,.115f),new Vector2(280,88),()=>PlayerAction("attack"),out attackButton);
            MakeButton(safeAreaRoot,"УМЕНИЕ",new Vector2(.40f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);
            MakeButton(safeAreaRoot,"МОЩНЫЙ УДАР",new Vector2(.50f,.115f),new Vector2(280,88),()=>PlayerAction("ultimate"),out ultimateButton);
            MakeButton(safeAreaRoot,"АВТО",new Vector2(.66f,.115f),new Vector2(140,88),ToggleAutoBattle,out autoButton);
            MakeButton(safeAreaRoot,"×1",new Vector2(.72f,.115f),new Vector2(140,88),ToggleBattleSpeed,out speedButton);
            MakeButton(safeAreaRoot,"ЗАЩИТА",new Vector2(.60f,.115f),new Vector2(280,88),()=>PlayerAction("defend"),out defendButton);
            MakeButton(safeAreaRoot,"ВЫБРАТЬ ЦЕЛЬ",new Vector2(.80f,.115f),new Vector2(280,88),SelectNextEnemy,out targetButton);
            MakeButton(safeAreaRoot,"NEXT STAGE",new Vector2(.80f,.20f),new Vector2(250,64),RestartStage,out continueButton);
            continueButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"RETURN TO CAMPAIGN",new Vector2(.56f,.20f),new Vector2(360,64),ReturnToCampaign,out returnAfterBattleButton);
            returnAfterBattleButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"<",new Vector2(.39f,.84f),new Vector2(90,64),()=>ChangeSelectedStage(-1),out previousStageButton);
            MakeButton(safeAreaRoot,">",new Vector2(.61f,.84f),new Vector2(90,64),()=>ChangeSelectedStage(1),out nextStageButton);
            MakeButton(safeAreaRoot,"START BATTLE",new Vector2(.50f,.73f),new Vector2(280,72),BeginSelectedStage,out startStageButton);
            MakeButton(safeAreaRoot,"EQUIPMENT SHOP",new Vector2(.50f,.61f),new Vector2(280,64),ToggleShop,out shopButton);
            MakeButton(safeAreaRoot,"ПРИЗЫВ И ГЕРОИ",new Vector2(.50f,.49f),new Vector2(280,64),ToggleCollection,out collectionButton);
            collectionText=MakeText(safeAreaRoot,"",new Vector2(.50f,.50f),new Vector2(.50f,.50f),Vector2.zero,25,TextAnchor.MiddleCenter,new Color(.72f,1f,.82f));
            collectionText.rectTransform.sizeDelta=new Vector2(1120,650);
            collectionText.resizeTextForBestFit=true;collectionText.resizeTextMinSize=14;collectionText.resizeTextMaxSize=25;
            collectionText.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"CLOSE CODEX",new Vector2(.50f,.17f),new Vector2(260,58),ToggleCollection,out collectionCloseButton);
            collectionCloseButton.gameObject.SetActive(false);
            rosterPanel = gameObject.AddComponent<CollectionRosterPanel>();
            rosterPanel.Initialize(safeAreaRoot, ToggleCollection);
            for (int i=0;i<EquipmentCatalog.Items.Count;i++)
            {
                int itemIndex=i;
                Button itemButton;
                MakeButton(safeAreaRoot,"",new Vector2(.12f+i*.19f,.47f),new Vector2(340,460),
                    ()=>PurchaseOrEquipItem(itemIndex),out itemButton);
                var caption = itemButton.GetComponentInChildren<Text>().rectTransform;
                caption.offsetMin = new Vector2(10f, 8f);
                caption.offsetMax = new Vector2(-10f, -292f);
                var icon = new GameObject("Icon", typeof(RectTransform));
                icon.transform.SetParent(itemButton.transform, false);
                var iconImage = icon.AddComponent<RawImage>();
                iconImage.texture = Resources.Load<Texture2D>("Menu/" + EquipmentCatalog.Items[i].Id);
                iconImage.raycastTarget = false;
                var iconRect = iconImage.rectTransform;
                iconRect.anchorMin = iconRect.anchorMax = new Vector2(.5f, 1f);
                iconRect.pivot = new Vector2(.5f, 1f);
                iconRect.anchoredPosition = new Vector2(0f, -10f);
                iconRect.sizeDelta = new Vector2(278f, 278f);
                itemButton.gameObject.SetActive(false);
                shopItemButtons.Add(itemButton);
            }
            MakeButton(safeAreaRoot,"GUARDIAN: IGNIS",new Vector2(.40f,.09f),new Vector2(380,70),CycleShopGuardian,out guardianButton);
            guardianButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"CLOSE SHOP",new Vector2(.62f,.09f),new Vector2(300,70),ToggleShop,out shopCloseButton);
            shopCloseButton.gameObject.SetActive(false);
            RefreshHud();
            SetButtons(false);
        }

        private Text MakeText(Transform parent,string value,Vector2 anchor,Vector2 pivot,Vector2 position,int size,TextAnchor alignment,Color color)
        {
            var go=new GameObject("Text");go.transform.SetParent(parent,false);
            var rect=go.AddComponent<RectTransform>();rect.anchorMin=anchor;rect.anchorMax=anchor;rect.pivot=pivot;
            rect.anchoredPosition=position;rect.sizeDelta=new Vector2(850,100);
            var text=go.AddComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.text=GlikaRussianLocalization.Translate(value);text.fontSize=size;text.alignment=alignment;text.color=color;
            var edge=go.AddComponent<Outline>();edge.effectColor=new Color(0f,0f,0f,.9f);edge.effectDistance=new Vector2(2f,-2f);return text;
        }

        private void MakeButton(Transform parent,string caption,Vector2 anchor,Vector2 size,Action action,out Button button)
        {
            var go=new GameObject(caption);go.transform.SetParent(parent,false);
            var rect=go.AddComponent<RectTransform>();rect.anchorMin=anchor;rect.anchorMax=anchor;
            rect.pivot=new Vector2(.5f,.5f);rect.anchoredPosition=Vector2.zero;rect.sizeDelta=size;
            var image=go.AddComponent<Image>();image.color=new Color(.025f,.15f,.105f,.97f);
            button=go.AddComponent<Button>();
            button.targetGraphic=image;
            // Debounce this control only: selecting a target must not suppress the next action button.
            float lastAcceptedClickTime = -1f;
            button.onClick.AddListener(() =>
            {
                float now = Time.unscaledTime;
                if (now - lastAcceptedClickTime < 0.18f) return;
                lastAcceptedClickTime = now;
                action();
            });
            var label=new GameObject("Label");label.transform.SetParent(go.transform,false);
            var lr=label.AddComponent<RectTransform>();lr.anchorMin=Vector2.zero;lr.anchorMax=Vector2.one;lr.offsetMin=Vector2.zero;lr.offsetMax=Vector2.zero;
            var text=label.AddComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.text=GlikaRussianLocalization.Translate(caption);text.fontSize=22;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.5f,1,.72f);
        }

        // ATB: each living unit fills according to its speed.
        // Gauges are frozen while an action is being chosen.
        private void StartRound()
        {
            if (allies.Count == 0 || enemies.Count == 0)
            {
                battleStarted = false;
                battleOver = false;
                if (pauseButton != null) pauseButton.gameObject.SetActive(false);
                if (shopButton != null) shopButton.gameObject.SetActive(true);
                if (collectionButton != null) collectionButton.gameObject.SetActive(true);
                ShowStageSelection();
                WriteLog(allies.Count == 0
                    ? (string.IsNullOrEmpty(squadBuildError) ? "ОТРЯД НЕ ГОТОВ: проверьте назначенных бойцов и их навыки в коллекции." : squadBuildError)
                    : "НЕ УДАЛОСЬ СОЗДАТЬ ПРОТИВНИКОВ ДЛЯ ЭТОГО ЭТАПА.");
                return;
            }
            turnQueue.Clear();
            active = null;
        }

        private float atbResumeTime;

        private Button autoButton, speedButton;
        private bool autoBattle, doubleSpeed, autoSettingsLoaded;
        private float autoNextAt;
        private Combatant autoSkillFailed;

        private void ToggleAutoBattle()
        {
            autoBattle = !autoBattle;
            autoNextAt = Time.time + .4f;
            PlayerPrefs.SetInt("GLIKA_auto_battle", autoBattle ? 1 : 0);
            PlayerPrefs.Save();
        }

        private void ToggleBattleSpeed()
        {
            doubleSpeed = !doubleSpeed;
            PlayerPrefs.SetInt("GLIKA_battle_speed_x2", doubleSpeed ? 1 : 0);
            PlayerPrefs.Save();
        }

        private void TickAutoBattle()
        {
            if (!autoSettingsLoaded)
            {
                autoSettingsLoaded = true;
                autoBattle = PlayerPrefs.GetInt("GLIKA_auto_battle", 0) == 1;
                doubleSpeed = PlayerPrefs.GetInt("GLIKA_battle_speed_x2", 0) == 1;
            }
            // Pause owns time scale zero; menus always run at normal speed.
            if (!paused) Time.timeScale = battleStarted && !battleOver && doubleSpeed ? 2f : 1f;
            SetToggleCaption(autoButton, autoBattle ? "АВТО ✓" : "АВТО");
            SetToggleCaption(speedButton, doubleSpeed ? "×2" : "×1");

            if (!autoBattle || !battleStarted || battleOver || paused || enemyTurnPending ||
                active == null || !active.IsAlly || Time.time < autoNextAt) return;
            autoNextAt = Time.time + .6f;

            if (selectedTarget == null || !selectedTarget.Alive)
                selectedTarget = enemies.Where(x => x.Alive).OrderBy(x => x.Hp).FirstOrDefault();

            string action = active.UltimateCooldown == 0 ? "ultimate"
                : active.Cooldown == 0 && autoSkillFailed != active ? "skill" : "attack";
            var actor = active;
            int turn = round;
            PlayerAction(action);
            // A skill with nothing to do (a heal at full health) keeps the turn: attack next time.
            autoSkillFailed = action == "skill" && active == actor && round == turn ? actor : null;
        }

        private static void SetToggleCaption(Button button, string caption)
        {
            if (button == null) return;
            var label = button.GetComponentInChildren<Text>(true);
            if (label != null) label.text = caption;
        }

        private void TickAtbGauge()
        {
            if (!battleStarted || battleOver || paused) return;

            var living = allies.Concat(enemies).Where(x => x.Alive).ToList();
            if (living.Count == 0) return;

            // Gauges stay frozen while a player chooses or an enemy action is running.
            if (active != null || enemyTurnPending || Time.time < atbResumeTime) return;

            // Resolve directly to the next ready unit; no real-time waiting is required.
            float step = living.Min(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed));
            foreach (var unit in living)
                unit.AtbGauge = Mathf.Min(100f, unit.AtbGauge + Mathf.Max(1, unit.Speed) * step);

            var ready = living
                .Where(x => x.AtbGauge >= 99.999f)
                .OrderByDescending(x => x.AtbGauge)
                .ThenByDescending(x => x.Speed)
                .ThenBy(x => x.IsAlly ? 0 : 1)
                .FirstOrDefault();
            if (ready == null) return;

            turnQueue.Clear();
            turnQueue.Add(ready);
            ready.Defending = false;
            round++;
            AdvanceTurn();
        }

        private void AdvanceTurn()
        {
            if(battleOver)return;
            bool storyEligible = false;
            if(!allies.Any(x=>x.Alive)||!enemies.Any(x=>x.Alive))
            {
                bool defeated = enemies.Any(x=>x.Alive);
                battleOver=true;
                if (defeated)
                {
                    statusText.text=GlikaRussianLocalization.Translate("DEFEAT");
                    if (continueButton != null)
                    {
                        continueButton.GetComponentInChildren<Text>().text=GlikaRussianLocalization.Translate("RETRY");
                        continueButton.gameObject.SetActive(true);
                    }
                }
                else
                {
                    int previousPlayerLevel = CampaignProgress.PlayerLevel;
                    var previousGuardianLevels = PlayerRoster.ToDictionary(x => x.Name,
                        x => CampaignProgress.GetCreatureLevel(x.Name));
                    bool firstClear = currentStage != null &&
                                      currentStage.StageNumber > CampaignProgress.HighestCompletedStage;
                    string[] partyIds = allies.Select(x => string.IsNullOrEmpty(x.CreatureId) ? x.Name : x.CreatureId).ToArray();
                    int[] partyHp = allies.Select(x => x.Hp).ToArray();
                    int[] partyMaxHp = allies.Select(x => x.MaxHp).ToArray();
                    bool healthSaved = CollectionRosterService.SaveSquadHealth(
                        allies.Select(x => x.InstanceId).ToArray(), allies.Select(x => x.Hp).ToArray(), allies.Select(x => x.MaxHp).ToArray());
                    if (!healthSaved) Debug.LogWarning("[GLIKA] Could not persist per-instance squad health.");
                    bool saved = currentStage != null && CampaignProgress.RecordVictory(
                        currentStage.StageNumber, currentStage.GoldReward, currentStage.ExperienceReward,
                        partyIds, partyHp, partyMaxHp);
                    storyEligible = saved;
                    if (saved && CampaignProgress.TryGrantRuneFirstClearDrops(currentStage.StageNumber, currentStage.IsBossStage, out RuneDefinition[] runeDrops)) foreach (var runeDrop in runeDrops) WriteLog("ПОЛУЧЕНА РУНА: " + runeDrop.Name + " [" + RuneCatalog.SetTitle(runeDrop.SetId) + "].");
                    if (saved && firstClear) CollectionRosterService.GrantSquadExperience(currentStage.ExperienceReward);
                    statusText.text=GlikaRussianLocalization.Translate(saved?"VICTORY  //  "+currentStage.Title.ToUpperInvariant():"VICTORY");
                    if (saved)
                    {
                        if (firstClear)
                        {
                            string scroll = currentStage.StageNumber == CampaignCatalog.StageCount ? "LEGENDARY" :
                                currentStage.IsBossStage ? "RARE" : "BASIC";
                            if (CampaignProgress.GrantSummonScroll(scroll, 1))
                                WriteLog("ПОЛУЧЕН СВИТОК ПРИЗЫВА: " + (scroll == "BASIC" ? "ОБЫЧНЫЙ" : scroll == "RARE" ? "РЕДКИЙ" : "ЛЕГЕНДАРНЫЙ") + ".");
                        }
                        if (firstClear)
                            WriteLog("FIRST CLEAR — "+currentStage.GoldReward+" GOLD, "+currentStage.ExperienceReward+" XP. LEVEL "+CampaignProgress.PlayerLevel+".");
                        else
                            WriteLog("REPLAY CLEAR — FIRST-CLEAR REWARDS ALREADY CLAIMED.");

                        if (CampaignProgress.PlayerLevel > previousPlayerLevel)
                            WriteLog("SUMMONER LEVEL UP!  LV."+CampaignProgress.PlayerLevel+".");
                        foreach (var guardian in PlayerRoster)
                        {
                            int newLevel = CampaignProgress.GetCreatureLevel(guardian.Name);
                            if (newLevel > previousGuardianLevels[guardian.Name])
                                WriteLog(guardian.Name+" LEVEL UP!  LV."+newLevel+".");
                        }
                    }
                    else
                        WriteLog("PROGRESS SAVE FAILED — stage rewards were not committed.");
                    if (continueButton != null)
                    {
                        continueButton.GetComponentInChildren<Text>().text = GlikaRussianLocalization.Translate(!saved ? "REPLAY STAGE" :
                            currentStage != null && currentStage.StageNumber == CampaignCatalog.StageCount ? "REPLAY FINAL" : "NEXT STAGE");
                        continueButton.gameObject.SetActive(true);
                    }
                }
                if (!defeated && storyEligible && currentStage != null)
                {
                    string storyTrigger = currentStage.StageNumber == 5 ? "ChapterComplete" : "AfterVictory";
                    if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, storyTrigger,
                        () => { if (continueButton != null) continueButton.gameObject.SetActive(true); }))
                    {
                        if (continueButton != null) continueButton.gameObject.SetActive(false);
                    }
                }
                turnText.text=GlikaRussianLocalization.Translate("BATTLE COMPLETE");
                if (pauseButton != null) pauseButton.gameObject.SetActive(false);
                if (returnAfterBattleButton != null) returnAfterBattleButton.gameObject.SetActive(true);
                SetButtons(false);return;
            }
            while(turnQueue.Count>0&&!turnQueue[0].Alive)turnQueue.RemoveAt(0);
            if(turnQueue.Count==0){StartRound();return;}
                        active=turnQueue[0];ClearTargetSelection();
            TickPassiveOwner(active);
            PublishPassiveEvent(PassiveTrigger.TurnStart, active, active, 1f);
            if (!active.Alive) { EndTurn(); return; }active.Defending=false;ClearTargetSelection();
            if(active.AbilityState!=null){active.AbilityState.TickTurn();active.Cooldown=active.AbilityState.CooldownRemaining;}else if(active.Cooldown>0)active.Cooldown--;
            if(active.EnemySkillCooldown>0)active.EnemySkillCooldown--;
            if(active.BossControlCooldown>0)active.BossControlCooldown--;
            if(active.UltimateCooldown>0)active.UltimateCooldown--;
                        if (active.BurnTurns > 0 && active.Alive)
                        {
                            int burnBefore = active.Hp;
                            PublishPassiveEvent(PassiveTrigger.BeforeDamage, null, active, active.BurnDamage);
                            if (active.Alive)
                            {
                                active.Hp = Mathf.Max(0, active.Hp - active.BurnDamage);
                                int burnApplied = burnBefore - active.Hp;
                                active.BurnTurns--;
                                UpdateHealthBar(active);
                                WriteLog(active.Name + " suffers " + active.BurnDamage + " burn damage.");
                                PublishPassiveEvent(PassiveTrigger.AfterDamage, null, active, burnApplied);
                                DispatchPassiveDeathEvents(null);
                            }
                        }
            if(!active.Alive){EndTurn();return;}
            if(active.StunTurns>0||active.FreezeTurns>0)
            {
                if(active.StunTurns>0)active.StunTurns--;if(active.FreezeTurns>0)active.FreezeTurns--;
                WriteLog(active.Name+" loses its turn.");EndTurn();return;
            }
            if(!active.IsAlly)
            {
                SetButtons(false);
                CancelInvoke(nameof(EnemyTurn));
                enemyTurnPending = true;
                Invoke(nameof(EnemyTurn),.65f);
            }
            else SetButtons(true);
            RefreshHud();
        }

        public void SelectEnemy(int lane)
        {
            if(!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly)return;
            ClearTargetSelection();
            selectedTarget=enemies.FirstOrDefault(x=>x.Lane==lane&&x.Alive);
            if(selectedTarget!=null)
            {
                if(targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);
                RefreshHud();WriteLog("Target selected: "+selectedTarget.Name+".");
            }
        }
        public void SelectAlly(int lane)
        {
            if(!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly)return;
            ClearTargetSelection();
            selectedTarget=allies.FirstOrDefault(x=>x.Lane==lane&&x.Alive);
            if(selectedTarget!=null){RefreshHud();WriteLog("Ally selected: "+selectedTarget.Name+".");}
        }

        private void SelectNextEnemy()
        {
            if (!battleStarted || battleOver || paused || enemyTurnPending || active == null || !active.IsAlly)
                return;
            var living = enemies.Where(x => x.Alive).OrderBy(x => x.Lane).ToList();
            if (living.Count == 0) return;
            int currentIndex = selectedTarget == null ? -1 : living.FindIndex(x => x == selectedTarget);
            SelectEnemy(living[(currentIndex + 1) % living.Count].Lane);
        }

        private void EnemyTurn()
        {
            if (!enemyTurnPending) return;
            enemyTurnPending = false;
            if(battleOver||active==null||active.IsAlly)return;
            bool bossTurn = currentStage != null && currentStage.IsBossStage &&
                            active.Lane == currentStage.EnemyIds.Length - 1;
            if (bossTurn) CheckBossPhase(active);
            if (bossTurn && active.BossAbilityPrimed)
            {
                // Resolve the warned attack on the boss's next actual turn.
                // A stun/freeze must delay the ability, not silently cancel it.
                ExecuteBossAbility(active);
                active.BossAbilityPrimed = false;
            }
            else if (bossTurn && active.BossTurnCount % 3 == 2)
            {
                active.BossAbilityPrimed = true;
                WriteLog(active.Name + " is charging " + BossAbilityName(currentStage.BossId) + ". BRACE FOR IMPACT!");
                if (visuals.TryGetValue(active, out var bossVisual))
                    SpawnImpact(bossVisual.transform.position, new Color(1f,.22f,.12f));
            }
            else if (!TryEnemySpecialAction(active))
            {
                var target=SelectEnemyTarget(active);
                if(target!=null)DealDamage(active,target,active.Attack,"strikes");
            }
            if (bossTurn) active.BossTurnCount++;
            EndTurn();
        }

        private Combatant SelectEnemyTarget(Combatant attacker)
        {
            return allies.Where(x=>x.Alive)
                .OrderBy(x=>(float)x.Hp/x.MaxHp + (ElementMultiplier(attacker.Element,x.Element)>1f ? -.12f : 0f))
                .FirstOrDefault();
        }

        private bool TryEnemySpecialAction(Combatant enemy)
        {
            if (enemy == null || enemy.IsBoss || enemy.EnemySkillCooldown > 0) return false;
            if (enemy.Name == "MOSS")
            {
                var wounded = enemies.Where(x=>x.Alive && x.Hp < x.MaxHp)
                    .OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                if (wounded == null) return false;
                int amount = Mathf.Min(Mathf.Max(1, wounded.MaxHp / 7), wounded.MaxHp - wounded.Hp);
                wounded.Hp += amount;
                UpdateHealthBar(wounded);
                PublishPassiveEvent(PassiveTrigger.AfterHeal, enemy, wounded, amount);
                if (visuals.TryGetValue(wounded, out var visual))
                    SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + amount + " HP", new Color(.3f,1f,.48f));
                WriteLog("MOSS uses ROOT MEND: " + wounded.Name + " recovers " + amount + " HP.");
                enemy.EnemySkillCooldown = 3;
                return true;
            }
            if (enemy.Name == "BASALT")
            {
                int cap = Mathf.Max(1, enemy.MaxHp * 2 / 5);
                int gained = Mathf.Min(Mathf.Max(1, enemy.MaxHp / 5), cap - enemy.Shield);
                if (gained <= 0) return false;
                enemy.Shield += gained;
                if (visuals.TryGetValue(enemy, out var visual))
                    SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + gained + " SHIELD", new Color(1f,.78f,.28f));
                WriteLog("BASALT raises STONE WALL: +" + gained + " shield.");
                enemy.EnemySkillCooldown = 3;
                return true;
            }
            if (enemy.Name == "GLACIER" || enemy.Name == "SPARK")
            {
                var target = SelectEnemyTarget(enemy);
                if (target == null) return false;
                if (enemy.Name == "GLACIER")
                {
                    if (target.FreezeTurns > 0) return false;
                    target.FreezeTurns = 1;
                    WriteLog("GLACIER uses FROST BIND: " + target.Name + " will lose its next turn.");
                }
                else
                {
                    if (target.StunTurns > 0) return false;
                    target.StunTurns = 1;
                    WriteLog("SPARK uses STATIC BURST: " + target.Name + " is stunned.");
                }
                enemy.EnemySkillCooldown = 4;
                if (visuals.TryGetValue(target, out var targetVisual))
                    SpawnImpact(targetVisual.transform.position, ElementColor(enemy.Element));
                return true;
            }
            return false;
        }

        private void CheckBossPhase(Combatant boss)
        {
            if (boss == null || boss.BossPhaseTwo || boss.Hp > boss.MaxHp / 2) return;
            boss.BossPhaseTwo = true;
            boss.Attack = Mathf.RoundToInt(boss.Attack * 1.15f);
            WriteLog(boss.Name + " enters PHASE TWO! Its attack power rises.");
            if (visuals.TryGetValue(boss, out var visual))
                SpawnImpact(visual.transform.position, new Color(1f,.12f,.72f));
        }

        private string BossAbilityName(string bossId)
        {
            switch (bossId)
            {
                case "CINDER_ALPHA": return "INFERNO WAVE";
                case "MOSSHEART_COLOSSUS": return "ANCIENT REGENERATION";
                default: return "MATRIX PULSE";
            }
        }

        private void ExecuteBossAbility(Combatant boss)
        {
            string bossId = currentStage == null ? string.Empty : currentStage.BossId;
            if (bossId == "CINDER_ALPHA")
            {
                WriteLog("CINDER ALPHA unleashes INFERNO WAVE!");
                foreach (var target in allies.Where(x => x.Alive).ToArray())
                {
                    DealDamage(boss, target, Mathf.RoundToInt(boss.Attack * (boss.BossPhaseTwo ? .72f : .62f)), "scorches");
                    if (target.Alive) { target.BurnTurns = 2; target.BurnDamage = 6; }
                }
            }
            else if (bossId == "MOSSHEART_COLOSSUS")
            {
                WriteLog("MOSSHEART COLOSSUS casts ANCIENT REGENERATION!");
                foreach (var target in enemies.Where(x => x.Alive).ToArray())
                {
                    int restored = Mathf.Min(Mathf.Max(1, target.MaxHp / (boss.BossPhaseTwo ? 6 : 8)), target.MaxHp - target.Hp);
                    if (restored <= 0) continue;
                    target.Hp += restored;
                    UpdateHealthBar(target);
                    PublishPassiveEvent(PassiveTrigger.AfterHeal, boss, target, restored);
                    if (visuals.TryGetValue(target, out var visual))
                    {
                        SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + restored + " HP", new Color(.3f,1f,.48f));
                        SpawnImpact(visual.transform.position, new Color(.2f,1f,.38f));
                    }
                }
            }
            else
            {
                WriteLog("MATRIX SOVEREIGN unleashes MATRIX PULSE!");
                foreach (var target in allies.Where(x => x.Alive).ToArray())
                {
                    DealDamage(boss, target, Mathf.RoundToInt(boss.Attack * (boss.BossPhaseTwo ? .88f : .78f)), "overloads");
                    if (target.Alive) target.StunTurns = 1;
                }
            }
        }

        private void PlayerAction(string action)
        {
            if(!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly)return;
            if(action!="attack"&&action!="skill"&&action!="defend"&&action!="ultimate")return;
            if(action=="ultimate"&&active.UltimateCooldown>0){WriteLog("Мощный удар перезаряжается: "+active.UltimateCooldown+" ходов.");RefreshHud();return;}
            if(action=="skill"&&active.Cooldown>0)
            {
                WriteLog("Skill recharging: "+active.Cooldown+" turns.");
                RefreshHud();
                return;
            }
            if(Time.unscaledTime-lastPlayerActionTime<.2f)return;
            lastPlayerActionTime=Time.unscaledTime;
            SetButtons(false);
            var target=selectedTarget!=null&&selectedTarget.Alive?selectedTarget:enemies.FirstOrDefault(x=>x.Alive);
            if ((action == "attack" || action == "ultimate") && (target == null || target.IsAlly))
                target = enemies.FirstOrDefault(x => x.Alive);
            if(action=="defend"){active.Defending=true;WriteLog(active.Name+" braces behind an energy guard.");}
            else if(action=="attack"&&target!=null)DealDamage(active,target,active.Attack,"attacks");
            else if(action=="ultimate"&&target!=null&&!target.IsAlly){DealDamage(active,target,Mathf.RoundToInt(active.Attack*2.5f),"crushes");active.UltimateCooldown=5;}
            else if(action=="skill" && !string.IsNullOrEmpty(active.SkillEffect))
            {
                if(active.Cooldown>0)
                {
                    WriteLog(active.SkillName+" — COOLDOWN: "+active.Cooldown+".");
                    RefreshHud();
                    return;
                }
                if (!ExecuteCatalogAbility(active, target)) { RefreshHud(); return; }
            }
            else if(action=="skill")
            {
                if(active.Cooldown>0){WriteLog("Skill recharging: "+active.Cooldown+" turns.");return;}
                int power=active.Attack*2;
                if (active.SignatureSkill != null)
                {
                    if (!ExecuteSignatureSkill(active, target))
                    {
                        RefreshHud();
                        return;
                    }
                    active.Cooldown = Mathf.Max(0, active.SignatureSkill.Cooldown);
                }
                else
                {
                if(active.Name=="SHIP")
                {
                    var wounded=allies.Where(x=>x.Alive && x.Hp < x.MaxHp)
                        .OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                    if (wounded == null)
                    {
                        WriteLog("VERDANT RENEWAL IS UNNECESSARY — ALL LIVING GUARDIANS ARE AT FULL HEALTH.");
                        RefreshHud();
                        return;
                    }
                    int restored=Mathf.Min(40,wounded.MaxHp-wounded.Hp);
                    wounded.Hp+=restored;UpdateHealthBar(wounded);
                    PublishPassiveEvent(PassiveTrigger.AfterHeal, active, wounded, restored);
                    SpawnRecoveryNumber(visuals[wounded].transform.position + Vector3.up * 1.8f, "+" + restored + " HP", new Color(.3f,1f,.48f));
                    SpawnImpact(visuals[wounded].transform.position,new Color(.2f,1f,.48f));
                    WriteLog("SHIP calls VERDANT RENEWAL. "+wounded.Name+" restores "+restored+" HP.");
                }
                else if(active.Name=="BRUM")
                {
                    int previousShield = active.Shield;
                    int shieldCap = Mathf.Max(1, active.MaxHp / 2);
                    active.Shield = Mathf.Min(shieldCap, active.Shield + 55);
                    int shieldGained = active.Shield - previousShield;
                    if (shieldGained > 0)
                    {
                        SpawnRecoveryNumber(visuals[active].transform.position + Vector3.up * 1.8f, "+" + shieldGained + " SHIELD", new Color(1f,.78f,.28f));
                        SpawnImpact(visuals[active].transform.position,new Color(1f,.72f,.24f));
                        WriteLog("BRUM raises STONE AEGIS: +" + shieldGained + " shield (" + active.Shield + "/" + shieldCap + ").");
                    }
                    else
                    {
                        WriteLog("BRUM'S STONE AEGIS IS AT MAXIMUM CAPACITY (" + shieldCap + ").");
                        RefreshHud();
                        return;
                    }
                }
                else if(target!=null)
                {
                    if (active.Name == "IGNIS" &&
                        visuals.TryGetValue(active, out var ignisAttacker) &&
                        visuals.TryGetValue(target, out var ignisVictim))
                        StartCoroutine(AnimateIgnisFlame(ignisAttacker.transform, ignisVictim.transform));
                    if (active.Name == "FROST" &&
                        visuals.TryGetValue(active, out var frostAttacker) &&
                        visuals.TryGetValue(target, out var frostVictim))
                        StartCoroutine(AnimateFrostLock(frostAttacker.transform, frostVictim.transform));
                    if (active.Name == "VOLT" &&
                        visuals.TryGetValue(active, out var voltAttacker) &&
                        visuals.TryGetValue(target, out var voltVictim))
                        StartCoroutine(AnimateVoltChain(voltAttacker.transform, voltVictim.transform));
                    if (active.Name == "SHIP" &&
                        visuals.TryGetValue(active, out var shipCaster))
                        StartCoroutine(AnimateShipRenewal(shipCaster.transform));
                    if (active.Name == "BRUM" &&
                        visuals.TryGetValue(active, out var brumCaster))
                        StartCoroutine(AnimateBrumAegis(brumCaster.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");
                    if(target.Alive)
                    {
                        if(active.Name=="IGNIS"){target.BurnTurns=3;target.BurnDamage=10;WriteLog(target.Name+" is burning for 3 turns.");}
                        if(active.Name=="FROST")ApplyPlayerControl(target, true);
                        if(active.Name=="VOLT")ApplyPlayerControl(target, false);
                    }
                    if(active.Name=="VOLT")
                    {
                        var chained=enemies.Where(x=>x.Alive&&x!=target).OrderBy(x=>x.Hp).FirstOrDefault();
                        if(chained!=null)
                        {
                            DealDamage(active,chained,Mathf.Max(1,power/2),"chains lightning into");
                            if(chained.Alive)ApplyPlayerControl(chained, false);
                        }
                    }
                }
                else return;
                active.Cooldown=3;
                }
            }
            else return;
            EndTurn();
        }
        private bool ExecuteSignatureSkill(Combatant caster, Combatant selected)
        {
            SkillDefinition skill = caster == null ? null : caster.SignatureSkill;
            if (skill == null) return false;
            int power = Mathf.Max(1, skill.Power);
            Combatant enemyTarget = selected != null && selected.Alive && !selected.IsAlly ? selected : enemies.FirstOrDefault(x => x.Alive);
            switch (skill.Effect)
            {
                case SkillEffect.Damage:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    return true;
                case SkillEffect.HealLowestAlly:
                {
                    Combatant wounded = allies.Where(x => x.Alive && x.Hp < x.MaxHp).OrderBy(x => (float)x.Hp / x.MaxHp).FirstOrDefault();
                    if (wounded == null) { WriteLog(skill.DisplayName + " is unnecessary — all living allies are at full health."); return false; }
                    int restored = Mathf.Min(power, wounded.MaxHp - wounded.Hp);
                    wounded.Hp += restored; UpdateHealthBar(wounded);
                    PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, wounded, restored);
                    if (visuals.TryGetValue(wounded, out var visual))
                    {
                        SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + restored + " HP", new Color(.3f,1f,.48f));
                        SpawnImpact(visual.transform.position, new Color(.2f,1f,.48f));
                    }
                    WriteLog(caster.Name + " uses " + skill.DisplayName + ". " + wounded.Name + " restores " + restored + " HP.");
                    return true;
                }
                case SkillEffect.GrantShield:
                {
                    Combatant shieldTarget = selected != null && selected.Alive && selected.IsAlly ? selected : caster;
                    int cap = Mathf.Max(1, shieldTarget.MaxHp / 2);
                    int previous = shieldTarget.Shield;
                    shieldTarget.Shield = Mathf.Min(cap, shieldTarget.Shield + power);
                    int gained = shieldTarget.Shield - previous;
                    if (gained <= 0) { WriteLog(shieldTarget.Name + "'s shield is already at maximum capacity (" + cap + ")."); return false; }
                    if (visuals.TryGetValue(shieldTarget, out var shieldVisual))
                    {
                        SpawnRecoveryNumber(shieldVisual.transform.position + Vector3.up * 1.8f, "+" + gained + " SHIELD", new Color(1f,.78f,.28f));
                        SpawnImpact(shieldVisual.transform.position, new Color(1f,.72f,.24f));
                    }
                    WriteLog(caster.Name + " uses " + skill.DisplayName + " — " + shieldTarget.Name + " gains " + gained + " shield.");
                    return true;
                }
                case SkillEffect.ApplyBurn:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    if (enemyTarget.Alive) { enemyTarget.BurnTurns = Mathf.Max(1, skill.Duration); enemyTarget.BurnDamage = Mathf.Max(1, skill.SecondaryPower); WriteLog(enemyTarget.Name + ": горит, ходов: " + enemyTarget.BurnTurns + "."); }
                    return true;
                case SkillEffect.Freeze:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    if (enemyTarget.Alive) ApplyPlayerControl(enemyTarget, true, Mathf.Max(1, skill.Duration));
                    return true;
                case SkillEffect.Stun:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    if (enemyTarget.Alive) ApplyPlayerControl(enemyTarget, false, Mathf.Max(1, skill.Duration));
                    if (skill.ChainToNextEnemy)
                    {
                        Combatant chained = enemies.Where(x => x.Alive && x != enemyTarget).OrderBy(x => x.Hp).FirstOrDefault();
                        if (chained != null)
                        {
                            int chainPower = Mathf.Max(1, Mathf.RoundToInt(power * Mathf.Clamp01(skill.ChainDamageRatio)));
                            DealDamage(caster, chained, chainPower, "chains " + skill.DisplayName + " into");
                            if (chained.Alive) ApplyPlayerControl(chained, false, Mathf.Max(1, skill.Duration));
                        }
                    }
                    return true;
                case SkillEffect.Cleanse:
                {
                    Combatant cleanseTarget = selected != null && selected.Alive && selected.IsAlly ? selected : caster;
                    bool hadNegativeEffect = cleanseTarget.BurnTurns > 0 ||
                                             cleanseTarget.StunTurns > 0 ||
                                             cleanseTarget.FreezeTurns > 0;
                    if (!hadNegativeEffect)
                    {
                        WriteLog(skill.DisplayName + " has no negative effects to remove from " + cleanseTarget.Name + ".");
                        return false;
                    }

                    cleanseTarget.BurnTurns = 0;
                    cleanseTarget.BurnDamage = 0;
                    cleanseTarget.StunTurns = 0;
                    cleanseTarget.FreezeTurns = 0;
                    if (visuals.TryGetValue(cleanseTarget, out var cleansedVisual))
                        SpawnImpact(cleansedVisual.transform.position, new Color(.25f, 1f, .55f));
                    WriteLog(caster.Name + " uses " + skill.DisplayName + " and cleanses " + cleanseTarget.Name + ".");
                    return true;
                }
                default:
                    Debug.LogError("[GLIKA] Unsupported ScriptableObject skill effect: " + skill.Effect);
                    return false;
            }
        }

        private sealed class BattleAbilityContext : IAbilityExecutionContext
        {
            private readonly BattlePrototype owner;
            public BattleAbilityContext(BattlePrototype battle) { owner=battle; }
            public bool TryReserve(AbilityResource resource, int amount, out object reservation)
            { reservation=null; return resource==AbilityResource.None && amount==0; }
            public void CommitReservation(object reservation) { }
            public void CancelReservation(object reservation) { }
            public bool TryResolveTargets(AbilityTargetRule rule, object casterObject, object selectedObject,
                IList<object> allyObjects, IList<object> enemyObjects, int maxTargets, out IList<object> targets)
            {
                targets=new List<object>();
                var caster=casterObject as Combatant;
                var selected=selectedObject as Combatant;
                if(caster==null || !caster.Alive || maxTargets<1) return false;
                Combatant resolved=null;
                switch(rule)
                {
                    case AbilityTargetRule.EnemySingle:
                        resolved=selected!=null && selected.Alive && !selected.IsAlly ? selected : owner.enemies.FirstOrDefault(x=>x.Alive);
                        break;
                    case AbilityTargetRule.AllyLowestHpRatio:
                        resolved=owner.allies.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                        break;
                    case AbilityTargetRule.SelfOrAlly:
                        resolved=selected!=null && selected.Alive && selected.IsAlly ? selected : caster;
                        break;
                    default: return false;
                }
                if(resolved==null) return false;
                targets.Add(resolved);
                return true;
            }
            public bool TryApply(AbilityEffect effect, object casterObject, object targetObject, float power,
                float secondaryPower, int durationTurns, bool chainToNextTarget, float chainPowerRatio)
            {
                var caster=casterObject as Combatant;
                var target=targetObject as Combatant;
                if(caster==null || target==null || !caster.Alive || !target.Alive) return false;
                return owner.ApplyAbilityEffect(caster,target,effect,power,secondaryPower,durationTurns,chainToNextTarget,chainPowerRatio);
            }
            public void Log(string message) { owner.WriteLog(message); }
        }

        private bool ExecuteCatalogAbility(Combatant caster, Combatant selected)
        {
            if(caster==null || string.IsNullOrEmpty(caster.SkillEffect)) return false;
            string abilityId=(string.IsNullOrEmpty(caster.CreatureId)?caster.Name:caster.CreatureId)+".signature";
            AbilityDefinition definition=AbilityDefinition.FromLegacySignatureSkill(
                abilityId,caster.SkillName,caster.SkillEffect,caster.SkillPower,caster.SkillCooldownTurns,
                caster.SkillTargetRule,caster.SkillDurationTurns,caster.SkillSecondaryPower,
                caster.SkillChainToNextEnemy,caster.SkillChainDamageRatio);
            string error=null;
            if(definition==null || !definition.IsValid(out error))
            {
                WriteLog("ABILITY REJECTED: "+(error ?? "invalid legacy signature mapping"));
                return false;
            }
            if(caster.AbilityState==null) caster.AbilityState=new AbilityRuntimeState(definition.Id);
            var request=new AbilityExecutionRequest
            {
                Definition=definition, Caster=caster, SelectedTarget=selected,
                Allies=allies.Cast<object>().ToList(), Enemies=enemies.Cast<object>().ToList(),
                RuntimeState=caster.AbilityState
            };
            bool success=AbilityExecutor.TryExecute(request,new BattleAbilityContext(this));
            if(success) caster.Cooldown=caster.AbilityState.CooldownRemaining;
            return success;
        }

        private bool ApplyAbilityEffect(Combatant caster, Combatant target, AbilityEffect effect,
            float power, float secondaryPower, int durationTurns, bool chainToNextTarget, float chainPowerRatio)
        {
            if(caster==null || target==null || !caster.Alive || !target.Alive ||
                float.IsNaN(power) || float.IsInfinity(power) || power<0f ||
                float.IsNaN(secondaryPower) || float.IsInfinity(secondaryPower) || secondaryPower<0f)
                return false;

            int duration=Mathf.Max(1,durationTurns);
            switch(effect)
            {
                case AbilityEffect.Heal:
                {
                    if(target.IsAlly != caster.IsAlly || target.Hp>=target.MaxHp) return false;
                    int restored=Mathf.Min(target.MaxHp-target.Hp,Mathf.Max(1,Mathf.RoundToInt(target.MaxHp*power)));
                    target.Hp+=restored;
                    UpdateHealthBar(target);
                    PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, target, restored);
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+restored+" HP",new Color(.3f,1f,.48f));
                        SpawnImpact(visuals[target].transform.position,new Color(.3f,1f,.48f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" restores "+restored+" HP.");
                    return true;
                }
                case AbilityEffect.Shield:
                {
                    if(target.IsAlly != caster.IsAlly) return false;
                    int cap=Mathf.Max(1,target.MaxHp/2), before=target.Shield;
                    target.Shield=Mathf.Min(cap,target.Shield+Mathf.Max(1,Mathf.RoundToInt(target.MaxHp*power)));
                    if(target.Shield==before) return false;
                    int gained=target.Shield-before;
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+gained+" SHIELD",new Color(1f,.78f,.28f));
                        SpawnImpact(visuals[target].transform.position,new Color(1f,.72f,.24f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" gains "+gained+" SHIELD.");
                    return true;
                }
                case AbilityEffect.BuffAttack:
                {
                    if(target.IsAlly != caster.IsAlly) return false;
                    int bonus=Mathf.Max(1,Mathf.RoundToInt(target.Attack*power));
                    if(target.BuffTurns>0) target.Attack=Mathf.Max(1,target.Attack-target.BuffAttackBonus);
                    target.BuffAttackBonus=bonus; target.BuffTurns=duration; target.Attack+=bonus;
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+bonus+" ATK",new Color(.35f,1f,.55f));
                        SpawnImpact(visuals[target].transform.position,new Color(.25f,1f,.45f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" gains +"+bonus+" ATK for "+duration+" turns.");
                    return true;
                }
                case AbilityEffect.Cleanse:
                {
                    if(target.IsAlly != caster.IsAlly) return false;
                    bool hadNegative=target.BurnTurns>0 || target.StunTurns>0 || target.FreezeTurns>0;
                    if(!hadNegative) return false;
                    target.BurnTurns=0; target.BurnDamage=0; target.StunTurns=0; target.FreezeTurns=0;
                    if(visuals.ContainsKey(target)) SpawnImpact(visuals[target].transform.position,new Color(.25f,1f,.55f));
                    WriteLog(caster.Name+" uses "+caster.SkillName+" and cleanses "+target.Name+".");
                    return true;
                }
                case AbilityEffect.Damage:
                case AbilityEffect.ApplyBurn:
                case AbilityEffect.Freeze:
                case AbilityEffect.Stun:
                {
                    if(target.IsAlly == caster.IsAlly) return false;
                    int damage=Mathf.Max(1,Mathf.RoundToInt(caster.Attack*power));
                    DealDamage(caster,target,damage,"uses "+caster.SkillName+" on");
                    if(target.Alive && effect==AbilityEffect.ApplyBurn)
                    {
                        target.BurnTurns=duration;
                        target.BurnDamage=Mathf.Max(1,Mathf.RoundToInt(secondaryPower));
                        WriteLog(target.Name+" is burning for "+duration+" turns ("+target.BurnDamage+" damage per tick).");
                    }
                    else if(target.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(target,true,duration);
                    else if(target.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(target,false,duration);

                    if(chainToNextTarget && (effect==AbilityEffect.Damage || effect==AbilityEffect.Stun || effect==AbilityEffect.Freeze || effect==AbilityEffect.ApplyBurn))
                    {
                        Combatant chained=enemies.Where(x=>x.Alive && x!=target).OrderBy(x=>x.Hp).FirstOrDefault();
                        if(chained!=null)
                        {
                            int chainDamage=Mathf.Max(1,Mathf.RoundToInt(damage*Mathf.Clamp01(chainPowerRatio)));
                            DealDamage(caster,chained,chainDamage,"chains "+caster.SkillName+" into");
                            if(chained.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(chained,false,duration);
                            else if(chained.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(chained,true,duration);
                            else if(chained.Alive && effect==AbilityEffect.ApplyBurn)
                            {
                                chained.BurnTurns=duration;
                                chained.BurnDamage=Mathf.Max(1,Mathf.RoundToInt(secondaryPower));
                                WriteLog(chained.Name+" is burning for "+duration+" turns ("+chained.BurnDamage+" damage per tick).");
                            }
                        }
                    }
                    return true;
                }
                default: return false;
            }
        }

        private bool ApplyCatalogSignatureSkill(Combatant caster, Combatant selected)
        {
            string effect=(caster.SkillEffect ?? "Damage").Trim().ToLowerInvariant();
            string targetRule=(caster.SkillTargetRule ?? "EnemySingle").Trim();
            float scale=Mathf.Max(.05f,caster.SkillPower);
            bool targetRuleSupported =
                (effect=="heal" && targetRule=="AllyLowestHpRatio") ||
                ((effect=="shield" || effect=="buff" || effect=="cleanse") && targetRule=="SelfOrAlly") ||
                ((effect=="damage" || effect=="applyburn" || effect=="freeze" || effect=="stun") && targetRule=="EnemySingle");
            if(!targetRuleSupported)
            {
                WriteLog(caster.SkillName+" — UNSUPPORTED TARGET RULE: "+targetRule);
                return false;
            }
            if(effect=="heal")
            {
                Combatant wounded=allies.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                if(wounded==null){WriteLog(caster.SkillName+" — ALL ALLIES ARE HEALTHY.");return false;}
                int restored=Mathf.Min(wounded.MaxHp-wounded.Hp,Mathf.Max(1,Mathf.RoundToInt(wounded.MaxHp*scale)));
                wounded.Hp+=restored; UpdateHealthBar(wounded);
                PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, wounded, restored);
                if(visuals.ContainsKey(wounded)) SpawnRecoveryNumber(visuals[wounded].transform.position+Vector3.up*1.8f,"+"+restored+" HP",new Color(.3f,1f,.48f));
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+wounded.Name+" restores "+restored+" HP."); return true;
            }
            Combatant allyTarget = targetRule=="SelfOrAlly" && selected!=null && selected.Alive && selected.IsAlly ? selected : caster;
            if(effect=="shield")
            {
                int cap=Mathf.Max(1,allyTarget.MaxHp/2); int before=allyTarget.Shield;
                allyTarget.Shield=Mathf.Min(cap,allyTarget.Shield+Mathf.Max(1,Mathf.RoundToInt(allyTarget.MaxHp*scale)));
                if(allyTarget.Shield==before){WriteLog(caster.SkillName+" — SHIELD IS ALREADY FULL.");return false;}
                int gained=allyTarget.Shield-before;
                if(visuals.ContainsKey(allyTarget))
                {
                    SpawnRecoveryNumber(visuals[allyTarget].transform.position+Vector3.up*1.8f,"+"+gained+" SHIELD",new Color(1f,.78f,.28f));
                    SpawnImpact(visuals[allyTarget].transform.position,new Color(1f,.72f,.24f));
                }
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+allyTarget.Name+" gains "+gained+" SHIELD."); return true;
            }
            if(effect=="buff")
            {
                int duration=Mathf.Max(1,caster.SkillDurationTurns>0?caster.SkillDurationTurns:3);
                int bonus=Mathf.Max(1,Mathf.RoundToInt(allyTarget.Attack*scale));
                if(allyTarget.BuffTurns>0) allyTarget.Attack-=allyTarget.BuffAttackBonus;
                allyTarget.BuffAttackBonus=bonus; allyTarget.BuffTurns=duration; allyTarget.Attack+=bonus;
                if(visuals.ContainsKey(allyTarget))
                {
                    SpawnRecoveryNumber(visuals[allyTarget].transform.position+Vector3.up*1.8f,"+"+bonus+" ATK",new Color(.35f,1f,.55f));
                    SpawnImpact(visuals[allyTarget].transform.position,new Color(.25f,1f,.45f));
                }
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+allyTarget.Name+" gains +"+bonus+" ATK for "+duration+" turns."); return true;
            }
            if(effect=="cleanse")
            {
                bool hadNegative=allyTarget.BurnTurns>0 || allyTarget.StunTurns>0 || allyTarget.FreezeTurns>0;
                if(!hadNegative){WriteLog(caster.SkillName+" — "+allyTarget.Name+" has no negative effects.");return false;}
                allyTarget.BurnTurns=0; allyTarget.BurnDamage=0; allyTarget.StunTurns=0; allyTarget.FreezeTurns=0;
                if(visuals.ContainsKey(allyTarget)) SpawnImpact(visuals[allyTarget].transform.position,new Color(.25f,1f,.55f));
                WriteLog(caster.Name+" uses "+caster.SkillName+" and cleanses "+allyTarget.Name+"."); return true;
            }
            if(effect!="damage" && effect!="applyburn" && effect!="freeze" && effect!="stun")
            { WriteLog(caster.SkillName+" — UNSUPPORTED SKILL EFFECT: "+caster.SkillEffect); return false; }

            Combatant enemyTarget=selected!=null && selected.Alive && !selected.IsAlly ? selected : enemies.FirstOrDefault(x=>x.Alive);
            if(enemyTarget==null) return false;
            int damage=Mathf.Max(1,Mathf.RoundToInt(caster.Attack*scale));
            DealDamage(caster,enemyTarget,damage,"uses "+caster.SkillName+" on");
            if(!enemyTarget.Alive) return true;

            int durationTurns=Mathf.Max(1,caster.SkillDurationTurns);
            if(effect=="applyburn")
            {
                enemyTarget.BurnTurns=durationTurns;
                enemyTarget.BurnDamage=Mathf.Max(1,caster.SkillSecondaryPower);
                WriteLog(enemyTarget.Name+": горит, ходов: "+durationTurns+", урон за ход: "+enemyTarget.BurnDamage+".");
            }
            else if(effect=="freeze")
                ApplyPlayerControl(enemyTarget,true,durationTurns);
            else if(effect=="stun")
            {
                ApplyPlayerControl(enemyTarget,false,durationTurns);
                if(caster.SkillChainToNextEnemy)
                {
                    Combatant chained=enemies.Where(x=>x.Alive && x!=enemyTarget).OrderBy(x=>x.Hp).FirstOrDefault();
                    if(chained!=null)
                    {
                        int chainPower=Mathf.Max(1,Mathf.RoundToInt(damage*Mathf.Clamp01(caster.SkillChainDamageRatio)));
                        DealDamage(caster,chained,chainPower,"chains "+caster.SkillName+" into");
                        if(chained.Alive) ApplyPlayerControl(chained,false,durationTurns);
                    }
                }
            }
            return true;
        }

        [System.Serializable]
        private sealed class PassiveCatalogRoot
        {
            public int schemaVersion;
            public PassiveCatalogCreature[] creatures;
        }

        [System.Serializable]
        private sealed class PassiveCatalogCreature
        {
            public string id;
            public PassiveCatalogEntry[] passives;
        }

        [System.Serializable]
        private sealed class PassiveCatalogEntry
        {
            public string id;
            public string displayName;
            public string description;
            public string trigger;
            public string effect;
            public string targetRule;
            public float power = 1f;
            public int durationTurns;
            public int internalCooldownTurns;
            public float chance = 1f;
            public int maxActivationsPerBattle;
        }

        private sealed class BattlePassiveExecutionContext : IPassiveExecutionContext
        {
            private readonly BattlePrototype owner;
            public BattlePassiveExecutionContext(BattlePrototype battle) { owner = battle; }

            public bool CanTrigger(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)
            {
                var actor = ownerObject as Combatant;
                if (passive == null || actor == null || !actor.Alive || passiveEvent == null)
                    return false;
                return PassiveEventPolicy.IsOwnerRelevant(passiveEvent.Trigger, actor, passiveEvent,
                    candidate => candidate is Combatant unit ? (bool?)unit.IsAlly : null);
            }

            public bool TryApply(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)
            {
                var caster = ownerObject as Combatant;
                if (passive == null || caster == null || !caster.Alive || passiveEvent == null) return false;
                Combatant eventTarget = passiveEvent.Target as Combatant;
                if ((passiveEvent.Trigger == PassiveTrigger.BeforeDamage || passiveEvent.Trigger == PassiveTrigger.AfterDamage) &&
                    ReferenceEquals(caster, passiveEvent.Target))
                    eventTarget = passiveEvent.Source as Combatant;
                var target = owner.ResolvePassiveTarget(passive, caster, eventTarget);
                if (target == null || !target.Alive) return false;

                // Event magnitude is context information; PassiveDefinition.Power owns effect scaling.
                string previousSkillName = caster.SkillName;
                caster.SkillName = passive.DisplayName;
                try
                {
                    float secondaryPower = passive.Effect == AbilityEffect.ApplyBurn
                        ? Mathf.Max(1f, caster.Attack * passive.Power) : 0f;
                    return owner.ApplyAbilityEffect(caster, target, passive.Effect,
                        passive.Power, secondaryPower, passive.DurationTurns, false, 0f);
                }
                finally
                {
                    caster.SkillName = previousSkillName;
                }
            }

            public void Log(string message) { owner.WriteLog(message); }
        }

        private void InitializePassiveRuntime()
        {
            passiveEventBus.Clear();
            passiveStatesByOwner.Clear();
            passiveDeathEventsSent.Clear();
            passiveDispatchInProgress = false;
            drainingPassiveDeaths = false;
            passiveExecutionContext = new BattlePassiveExecutionContext(this);

            var definitionsByCreature = new System.Collections.Generic.Dictionary<string, System.Collections.Generic.List<PassiveDefinition>>(StringComparer.Ordinal);
            TextAsset asset = Resources.Load<TextAsset>("GLIKA_AbilityCatalog.v2");
            if (asset != null)
            {
                PassiveCatalogRoot catalog = JsonUtility.FromJson<PassiveCatalogRoot>(asset.text);
                if (catalog != null && catalog.schemaVersion == 2 && catalog.creatures != null)
                {
                    foreach (var creature in catalog.creatures)
                    {
                        if (creature == null || string.IsNullOrWhiteSpace(creature.id) || creature.passives == null) continue;
                        var definitions = new System.Collections.Generic.List<PassiveDefinition>();
                        foreach (var entry in creature.passives)
                        {
                            if (entry == null) continue;
                            if (!PassiveDefinition.TryCreateFromCatalog(entry.id, entry.displayName, entry.description,
                                entry.trigger, entry.effect, entry.targetRule, entry.power, entry.durationTurns,
                                entry.internalCooldownTurns, entry.chance, entry.maxActivationsPerBattle,
                                out PassiveDefinition definition, out string error))
                            {
                                Debug.LogWarning("[GLIKA] Passive rejected for " + creature.id + ": " + error);
                                continue;
                            }
                            definitions.Add(definition);
                        }
                        if (definitions.Count > 0) definitionsByCreature[creature.id] = definitions;
                    }
                }
                else Debug.LogWarning("[GLIKA] Passive catalog has an unsupported schema or empty creature list.");
            }
            else Debug.LogWarning("[GLIKA] GLIKA_AbilityCatalog.v2 resource is missing; battle passives remain inactive.");

            foreach (Combatant unit in allies.Concat(enemies))
            {
                if (unit == null) continue;
                string creatureId = string.IsNullOrEmpty(unit.CreatureId) ? unit.Name : unit.CreatureId;
                if (!definitionsByCreature.TryGetValue(creatureId, out var definitions)) continue;
                var states = new System.Collections.Generic.List<PassiveRuntimeState>();
                foreach (PassiveDefinition definition in definitions)
                {
                    var state = new PassiveRuntimeState(definition.Id);
                    passiveEventBus.Register(unit, definition, state);
                    states.Add(state);
                }
                if (states.Count > 0) passiveStatesByOwner[unit] = states;
            }

            PublishPassiveEvent(PassiveTrigger.BattleStart, null, null, 1f);
        }

        private Combatant ResolvePassiveTarget(PassiveDefinition passive, Combatant caster, Combatant selected)
        {
            if (passive == null || caster == null) return null;
            var alliesOnSide = caster.IsAlly ? allies : enemies;
            var enemiesOnSide = caster.IsAlly ? enemies : allies;
            return PassiveTargetResolver.Resolve(passive.TargetRule, caster, selected,
                alliesOnSide.Cast<object>(), enemiesOnSide.Cast<object>(),
                candidate => ((Combatant)candidate).Alive,
                candidate => ((Combatant)candidate).Hp,
                candidate => ((Combatant)candidate).MaxHp) as Combatant;
        }

        private void TickPassiveOwner(Combatant owner)
        {
            if (owner == null || !passiveStatesByOwner.TryGetValue(owner, out var states)) return;
            foreach (PassiveRuntimeState state in states) state.TickTurn();
        }

        private int PublishPassiveEvent(PassiveTrigger trigger, Combatant source, Combatant target, float magnitude)
        {
            if (passiveEventBus == null || passiveExecutionContext == null || passiveDispatchInProgress)
                return 0;
            int activated = 0;
            passiveDispatchInProgress = true;
            try
            {
                activated = passiveEventBus.Publish(new PassiveEvent
                {
                    Trigger = trigger, Source = source, Target = target, Magnitude = magnitude
                }, passiveExecutionContext);
            }
            finally
            {
                passiveDispatchInProgress = false;
            }
            if (!drainingPassiveDeaths) DispatchPassiveDeathEvents(source);
            return activated;
        }

        private void DispatchPassiveDeathEvents(Combatant source)
        {
            if (drainingPassiveDeaths || passiveDispatchInProgress || passiveExecutionContext == null) return;
            drainingPassiveDeaths = true;
            try
            {
                int safetyLimit = allies.Count + enemies.Count;
                for (int i = 0; i < safetyLimit; i++)
                {
                    Combatant dead = allies.Concat(enemies)
                        .FirstOrDefault(x => x != null && !x.Alive && !passiveDeathEventsSent.Contains(x));
                    if (dead == null) break;
                    if (!passiveDeathEventsSent.TryMark(dead)) break;
                    passiveDispatchInProgress = true;
                    try
                    {
                        passiveEventBus.Publish(new PassiveEvent
                        {
                            Trigger = dead.IsAlly ? PassiveTrigger.AllyDeath : PassiveTrigger.EnemyDeath,
                            Source = source, Target = dead, Magnitude = 0f
                        }, passiveExecutionContext);
                    }
                    finally
                    {
                        passiveDispatchInProgress = false;
                    }
                }
            }
            finally
            {
                drainingPassiveDeaths = false;
            }
        }

        private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)
        {
            if (target == null || !target.Alive) return;
            if (target.IsBoss && target.BossControlCooldown > 0)
            {
                WriteLog(target.Name + " resists repeated control and keeps its turn.");
                return;
            }
            if (freeze) target.FreezeTurns = Mathf.Max(1, duration);
            else target.StunTurns = Mathf.Max(1, duration);
            if (target.IsBoss) target.BossControlCooldown = 2;
            int appliedDuration = Mathf.Max(1, duration);
            string stateName = freeze ? "frozen" : "stunned";
            WriteLog(target.Name + (freeze ? ": заморозка" : ": оглушение") + ", ходов: " + appliedDuration + ".");
        }

        private float ElementMultiplier(string attackElement, string targetElement)
        {
            // Four-element cycle: FIRE > AIR > EARTH > WATER > FIRE.
            switch (attackElement)
            {
                case "FIRE": return targetElement == "AIR" ? 1.35f : targetElement == "WATER" ? .85f : 1f;
                case "AIR": return targetElement == "EARTH" ? 1.35f : targetElement == "FIRE" ? .85f : 1f;
                case "EARTH": return targetElement == "WATER" ? 1.35f : targetElement == "AIR" ? .85f : 1f;
                case "WATER": return targetElement == "FIRE" ? 1.35f : targetElement == "EARTH" ? .85f : 1f;
                default: return 1f;
            }
        }

        private void DealDamage(Combatant source,Combatant target,int power,string action)
        {
            if (source == null || target == null || !source.Alive || !target.Alive) return;
            PublishPassiveEvent(PassiveTrigger.BeforeAttack, source, target, power);
            if (!source.Alive || !target.Alive) { DispatchPassiveDeathEvents(source); return; }
            PublishPassiveEvent(PassiveTrigger.BeforeDamage, source, target, power);
            if (!source.Alive || !target.Alive) { DispatchPassiveDeathEvents(source); return; }

            int previousHp = target.Hp;
            float multiplier = ElementMultiplier(source.Element, target.Element);
            int adjustedPower = Mathf.Max(1, Mathf.RoundToInt(power * multiplier));
            if (visuals.TryGetValue(source, out var attackerVisual) &&
                visuals.TryGetValue(target, out var defenderVisual))
            {
                StartCoroutine(AnimateStrike(attackerVisual.transform, defenderVisual.transform));
                StartCoroutine(AnimateHitReaction(defenderVisual.transform));
                SpawnImpact(defenderVisual.transform.position, ElementColor(source.Element));
            }
            int damage=Mathf.Max(1,adjustedPower-target.Defense);if(target.Defending)damage=Mathf.Max(1,damage/2);
            int absorbed=Mathf.Min(target.Shield,damage);target.Shield-=absorbed;
            int hpDamage=damage-absorbed;target.Hp=Mathf.Max(0,target.Hp-hpDamage);
            if (visuals.TryGetValue(target, out var damagedVisual))
                SpawnDamageNumber(damagedVisual.transform.position + Vector3.up * 1.8f, hpDamage, absorbed);
            UpdateHealthBar(target);
            PublishPassiveEvent(PassiveTrigger.AfterDamage, source, target, previousHp - target.Hp);
            DispatchPassiveDeathEvents(source);
            PublishPassiveEvent(PassiveTrigger.AfterAttack, source, target, previousHp - target.Hp);
            if(visuals.TryGetValue(target,out var visual)&&!target.Alive)visual.transform.localScale=new Vector3(1,.08f,1);
            string affinity = multiplier > 1f ? " (сильный удар)" : multiplier < 1f ? " (слабый удар)" : "";
            string verb = action == "attacks" ? "атакует" : action == "strikes" ? "бьёт" :
                action == "scorches" ? "опаляет" : action == "overloads" ? "перегружает" :
                action == "chains lightning into" ? "поражает молнией" : "применяет умение на";
            WriteLog(source.Name+" "+verb+" "+target.Name+": "+hpDamage+" урона"+(absorbed>0?" (щит поглотил "+absorbed+").":".")+affinity);
        }
        private Color ElementColor(string element)
        {
            switch (element)
            {
                case "FIRE": return new Color(1f,.22f,.06f);
                case "EARTH": return new Color(1f,.68f,.2f);
                case "WATER": return new Color(.25f,.82f,1f);
                default: return new Color(.92f,.9f,.2f);
            }
        }

        private void SpawnImpact(Vector3 position, Color color)
        {
            StartCoroutine(AnimateImpact(position + Vector3.up * .8f, color));
        }

        private void SpawnRecoveryNumber(Vector3 position, string value, Color color)
        {
            var number = new GameObject("Floating Recovery");
            number.transform.position = position;
            if (Camera.main != null)
                number.transform.rotation = Camera.main.transform.rotation;
            var text = number.AddComponent<TextMesh>();
            GlikaWorldText.ApplyFont(text);
            text.text = GlikaRussianLocalization.Translate(value);
            text.fontSize = 44;
            text.characterSize = .075f;
            text.anchor = TextAnchor.MiddleCenter;
            text.alignment = TextAlignment.Center;
            text.color = color;
            StartCoroutine(AnimateDamageNumber(number.transform, text));
        }

        private void SpawnDamageNumber(Vector3 position, int damage, int absorbed)
        {
            var number = new GameObject("Floating Damage");
            number.transform.position = position;
            if (Camera.main != null)
                number.transform.rotation = Camera.main.transform.rotation;
            var text = number.AddComponent<TextMesh>();
            GlikaWorldText.ApplyFont(text);
            text.text = GlikaRussianLocalization.Translate(absorbed > 0 ? "-" + damage + "  (+" + absorbed + " BLOCK)" : "-" + damage);
            text.fontSize = 48;
            text.characterSize = .075f;
            text.anchor = TextAnchor.MiddleCenter;
            text.alignment = TextAlignment.Center;
            text.color = absorbed > 0 ? new Color(1f,.78f,.28f) : new Color(1f,.34f,.28f);
            StartCoroutine(AnimateDamageNumber(number.transform, text));
        }

        private IEnumerator AnimateDamageNumber(Transform label, TextMesh text)
        {
            Vector3 start = label.position;
            float elapsed = 0f;
            const float duration = .72f;
            while (elapsed < duration && label != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                label.position = start + Vector3.up * (1.15f * t);
                if (text != null)
                {
                    Color color = text.color;
                    color.a = 1f - t;
                    text.color = color;
                }
                yield return null;
            }
            if (label != null) Destroy(label.gameObject);
        }

        private IEnumerator AnimateIdle(Transform model)
        {
            if (model == null) yield break;
            Vector3 basePosition = model.localPosition;
            Vector3 baseScale = model.localScale;
            float phase = UnityEngine.Random.Range(0f, 6.28f);
            while (model != null)
            {
                float wave = Mathf.Sin(Time.time * 2.2f + phase);
                model.localPosition = basePosition + Vector3.up * (wave * .035f);
                float breathe = 1f + Mathf.Sin(Time.time * 1.8f + phase) * .012f;
                yield return null;
            }
        }

        private IEnumerator AnimateBrumBreathing(Transform model)
        {
            if (model == null) yield break;

            Transform chest = model.Find("Chest");
            Transform torso = model.Find("Torso");
            Transform head = model.Find("Head");
            Transform leftShoulder = model.Find("Shoulder_L");
            Transform rightShoulder = model.Find("Shoulder_R");
            if (chest == null || torso == null || head == null) yield break;

            Vector3 chestScale = chest.localScale;
            Vector3 torsoScale = torso.localScale;
            Quaternion headRotation = head.localRotation;
            Vector3 leftShoulderPosition = leftShoulder == null ? Vector3.zero : leftShoulder.localPosition;
            Vector3 rightShoulderPosition = rightShoulder == null ? Vector3.zero : rightShoulder.localPosition;
            float phase = UnityEngine.Random.Range(0f, Mathf.PI * 2f);

            // Slow, restrained breathing: chest expands first, shoulders follow,
            // and the head makes a barely noticeable living micro-adjustment.
            while (model != null)
            {
                float breath = (Mathf.Sin(Time.time * 1.75f + phase) + 1f) * .5f;
                float ease = breath * breath * (3f - 2f * breath);

                chest.localScale = new Vector3(
                    chestScale.x * (1f + ease * .025f),
                    chestScale.y * (1f + ease * .065f),
                    chestScale.z * (1f + ease * .045f));
                torso.localScale = new Vector3(
                    torsoScale.x * (1f + ease * .008f),
                    torsoScale.y * (1f + ease * .012f),
                    torsoScale.z * (1f + ease * .008f));

                if (leftShoulder != null)
                    leftShoulder.localPosition = leftShoulderPosition + Vector3.up * (ease * .018f);
                if (rightShoulder != null)
                    rightShoulder.localPosition = rightShoulderPosition + Vector3.up * (ease * .018f);

                float headSway = Mathf.Sin(Time.time * .62f + phase) * 1.1f;
                head.localRotation = headRotation * Quaternion.Euler(0f, headSway, 0f);
                yield return null;
            }
        }

        private IEnumerator AnimateStrike(Transform attacker, Transform target)
        {
            if (attacker == null || target == null || attacker.parent == null) yield break;
            var attackerRig = attacker.GetComponent<GuardianProceduralAnimator>();
            if (attackerRig != null) attackerRig.TriggerAttack();
            var targetRig = target.GetComponent<GuardianProceduralAnimator>();
            if (targetRig != null) targetRig.TriggerHit();
            Vector3 start = attacker.localPosition;
            Quaternion startRotation = attacker.localRotation;
            Vector3 direction = (target.position - attacker.position).normalized;
            Vector3 destination = attacker.parent.InverseTransformPoint(attacker.position + direction * 1.15f);
            const float forwardTime = .16f;
            float elapsed = 0f;
            while (elapsed < forwardTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / forwardTime);
                float punch = t * t * (3f - 2f * t);
                attacker.localPosition = Vector3.Lerp(start, destination, punch);
                attacker.localRotation = startRotation * Quaternion.Euler(-8f * Mathf.Sin(t * Mathf.PI), 0f, 0f);
                yield return null;
            }
            const float returnTime = .2f;
            elapsed = 0f;
            while (elapsed < returnTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / returnTime);
                attacker.localPosition = Vector3.Lerp(destination, start, t * t * (3f - 2f * t));
                attacker.localRotation = Quaternion.Slerp(attacker.localRotation, startRotation, t);
                yield return null;
            }
            if (attacker != null)
            {
                attacker.localPosition = start;
                attacker.localRotation = startRotation;
            }
        }

        private IEnumerator AnimateHitReaction(Transform target)
        {
            if (target == null) yield break;
            Vector3 original = target.localPosition;
            Quaternion originalRotation = target.localRotation;
            const float duration = .24f;
            float elapsed = 0f;
            while (elapsed < duration && target != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float envelope = 1f - t;
                float shake = Mathf.Sin(elapsed * 82f) * .14f * envelope;
                target.localPosition = original + Vector3.right * shake;
                target.localRotation = originalRotation * Quaternion.Euler(0f, 0f, Mathf.Sin(elapsed * 54f) * 5f * envelope);
                yield return null;
            }
            if (target != null)
            {
                target.localPosition = original;
                target.localRotation = originalRotation;
            }
        }

        private void ShowStageSelection()
        {
            battleStarted = false;
            // Combat actions are shown only inside an active battle.
            if (attackButton != null) attackButton.gameObject.SetActive(false);
            if (autoButton != null) autoButton.gameObject.SetActive(false);
            if (speedButton != null) speedButton.gameObject.SetActive(false);
            if (skillButton != null) skillButton.gameObject.SetActive(false);
            if (defendButton != null) defendButton.gameObject.SetActive(false);
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(true);
            if (startStageButton != null) startStageButton.gameObject.SetActive(true);
            if (shopButton != null) shopButton.gameObject.SetActive(true);
            if (collectionButton != null) collectionButton.gameObject.SetActive(true);
            if (returnAfterBattleButton != null) returnAfterBattleButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            RefreshHud();
            UpdateStageSelectionButtons();
        }

        private void ToggleCollection()
        {
            if (battleStarted) return;
            collectionOpen = !collectionOpen;
            bool showStageControls = !collectionOpen && !shopOpen;
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(showStageControls);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(showStageControls);
            if (startStageButton != null) startStageButton.gameObject.SetActive(showStageControls);
            if (shopButton != null) shopButton.gameObject.SetActive(showStageControls);
            if (collectionButton != null) collectionButton.gameObject.SetActive(showStageControls);
            if (collectionText != null) collectionText.gameObject.SetActive(false);
            if (rosterPanel != null) rosterPanel.SetVisible(collectionOpen);
            if (collectionCloseButton != null) collectionCloseButton.gameObject.SetActive(collectionOpen);
            if (collectionOpen) RefreshCollection();
            RefreshHud();
        }

        private void RefreshCollection()
        {
            if (collectionText == null) return;
            var lines = new List<string> { "GLIKA GUARDIAN CODEX", "YOUR SUMMONED TEAM  //  LEVELS • STATS • EQUIPMENT", "" };
            foreach (var spec in PlayerRoster)
            {
                int level = CampaignProgress.GetCreatureLevel(spec.Name);
                int xp = CampaignProgress.GetCreatureExperience(spec.Name);
                float growth = 1f + (level - 1) * 0.035f;
                var gear = CampaignProgress.GetEquippedEquipment(spec.Name);
                int hp = Mathf.RoundToInt(spec.Hp * growth) + (gear == null ? 0 : gear.Health);
                int attack = Mathf.RoundToInt(spec.Attack * growth) + (gear == null ? 0 : gear.Attack);
                int defense = Mathf.RoundToInt(spec.Defense * growth) + (gear == null ? 0 : gear.Defense);
                int speed = Mathf.Max(1, spec.Speed + (gear == null ? 0 : gear.Speed));
                int into = xp - CampaignProgress.GetExperienceForLevel(level);
                int next = CampaignProgress.GetExperienceForLevel(level + 1) - CampaignProgress.GetExperienceForLevel(level);
                lines.Add(spec.Name + "  //  " + spec.Element + "  //  LV." + level + "  XP " + into + "/" + next);
                lines.Add("HP " + hp + "   ATK " + attack + "   DEF " + defense + "   SPD " + speed + "   GEAR: " + (gear == null ? "EMPTY" : gear.Name));
                lines.Add("");
            }
            lines.Add("ACHIEVEMENTS  //  MATRIX LEGACY");
            foreach (var achievement in AchievementCatalog.All)
                lines.Add((AchievementCatalog.IsUnlocked(achievement.Id) ? "[UNLOCKED] " : "[LOCKED] ") +
                          achievement.Title + " — " + achievement.Description);
            collectionText.text = GlikaRussianLocalization.Translate(string.Join("\n", lines));
        }

        private void ToggleShop()
        {
            if (battleStarted || collectionOpen) return;
            shopOpen = !shopOpen;
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(!shopOpen);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(!shopOpen);
            if (startStageButton != null) startStageButton.gameObject.SetActive(!shopOpen);
            if (shopButton != null) shopButton.gameObject.SetActive(!shopOpen);
            if (collectionButton != null) collectionButton.gameObject.SetActive(!shopOpen);
            foreach (var button in shopItemButtons) button.gameObject.SetActive(shopOpen);
            if (guardianButton != null) guardianButton.gameObject.SetActive(shopOpen);
            if (shopCloseButton != null) shopCloseButton.gameObject.SetActive(shopOpen);
            if (shopOpen) RefreshShopButtons();
            if (collectionOpen) RefreshCollection();
            RefreshHud();
        }

        private void CycleShopGuardian()
        {
            selectedGuardianIndex = (selectedGuardianIndex + 1) % PlayerRoster.Length;
            RefreshShopButtons();
        }

        private void PurchaseOrEquipItem(int index)
        {
            if (index < 0 || index >= EquipmentCatalog.Items.Count) return;
            var item = EquipmentCatalog.Items[index];
            string guardianId = ShopGuardian();
            if (CampaignProgress.GetInventoryQuantity(item.Id) <= 0)
            {
                if (CampaignProgress.PurchaseEquipment(item.Id))
                    WriteLog("PURCHASED " + item.Name + ". EQUIP IT TO " + guardianId + ".");
                else
                    WriteLog("NOT ENOUGH GOLD FOR " + item.Name + ".");
            }
            else if (CampaignProgress.EquipEquipment(guardianId, item.Id))
                WriteLog(item.Name + " EQUIPPED TO " + guardianId + ".");
            else
                WriteLog("COULD NOT EQUIP " + item.Name + ".");
            RefreshShopButtons();
            RefreshHud();
        }

        private string Signed(int value)
        {
            return value > 0 ? "+" + value : value.ToString();
        }

        private void ChangeSelectedStage(int direction)
        {
            if (battleStarted) return;
            int unlocked = CampaignProgress.HighestUnlockedStage;
            selectedStageNumber = Mathf.Clamp(selectedStageNumber + direction, 1, unlocked);
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            BuildArena();
            BuildCamera();
            RefreshHud();
            UpdateStageSelectionButtons();
        }

        private void UpdateStageSelectionButtons()
        {
            int unlocked = CampaignProgress.HighestUnlockedStage;
            if (previousStageButton != null) previousStageButton.interactable = selectedStageNumber > 1;
            if (nextStageButton != null) nextStageButton.interactable = selectedStageNumber < unlocked;
            if (startStageButton != null) startStageButton.interactable = currentStage != null;
        }

        private void BeginSelectedStage()
        {
            if (battleStarted || !CampaignProgress.IsStageUnlocked(selectedStageNumber)) return;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            if (currentStage == null) return;
            CancelInvoke(nameof(EnemyTurn));
            enemyTurnPending = false;
            battleStarted = true;
            shopOpen = false;
            if (shopButton != null) shopButton.gameObject.SetActive(false);
            if (collectionButton != null) collectionButton.gameObject.SetActive(false);
            if (collectionText != null) collectionText.gameObject.SetActive(false);
            if (collectionCloseButton != null) collectionCloseButton.gameObject.SetActive(false);
            foreach (var button in shopItemButtons) button.gameObject.SetActive(false);
            if (guardianButton != null) guardianButton.gameObject.SetActive(false);
            if (shopCloseButton != null) shopCloseButton.gameObject.SetActive(false);
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(false);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(false);
            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, "BeforeFirstBattle", BeginStageCombat))
                return;
            BeginStageCombat();
        }

        private void BeginStageCombat()
        {
            BuildCombatants();
            InitializePassiveRuntime();
            if (pauseButton != null) pauseButton.gameObject.SetActive(true);
            WriteLog("TAP AN ENEMY TO SELECT A TARGET. ATTACK, USE YOUR SIGNATURE SKILL OR DEFEND.");
            WriteLog("ENTERING " + currentStage.Title.ToUpperInvariant() + ".");
            StartRound();
            RefreshHud();
        }

        private void RestartStage()
        {
            CancelInvoke(nameof(EnemyTurn));
            enemyTurnPending = false;
            lastPlayerActionTime = -1f;
            bool wasDefeat = battleOver && enemies.Any(x => x.Alive);
            int nextStageNumber = CampaignProgress.HighestUnlockedStage;
            if (battleOver && currentStage != null)
                nextStageNumber = wasDefeat ? currentStage.StageNumber :
                    Mathf.Min(currentStage.StageNumber + 1, CampaignProgress.HighestUnlockedStage);
            foreach (var visual in visuals.Values)
                if (visual != null) Destroy(visual);
            allies.Clear(); enemies.Clear(); turnQueue.Clear(); visuals.Clear(); healthBars.Clear(); targetMarkers.Clear();
            ClearTargetSelection();
            selectedStageNumber = Mathf.Clamp(nextStageNumber, 1, CampaignCatalog.StageCount);
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            if (currentStage == null) return;
            round = 0; battleOver = false; battleStarted = true; active = null;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, "BeforeFirstBattle", BeginRestartedStage))
                return;
            BeginRestartedStage();
        }

        private void BeginRestartedStage()
        {
            BuildCombatants();
            InitializePassiveRuntime();
            if (pauseButton != null) pauseButton.gameObject.SetActive(true);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            WriteLog("ENTERING " + (currentStage == null ? "CAMPAIGN" : currentStage.Title.ToUpperInvariant()) + ".");
            StartRound();
            RefreshHud();
        }

        private void EndTurn()
        {
            if (active != null) PublishPassiveEvent(PassiveTrigger.TurnEnd, active, active, 1f);
            ClearTargetSelection();
            if (active != null) active.AtbGauge = 0f;
            atbResumeTime = Time.time + .45f;
            turnQueue.Clear();
            AdvanceTurn();
        }
        private void ClearTargetSelection()
        {
            foreach(var marker in targetMarkers.Values)if(marker!=null)marker.SetActive(false);
            selectedTarget=null;
        }
        private void UpdateHealthBar(Combatant unit)
        {
            if(!healthBars.TryGetValue(unit,out var bar))return;
            float ratio=unit.MaxHp<=0?0:Mathf.Clamp01((float)unit.Hp/unit.MaxHp);
            bar.localScale=new Vector3(1.05f*ratio,.075f,.12f);
            bar.localPosition=new Vector3(-.525f*(1-ratio),-.22f,-.9f);
            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                Color healthColor = unit.IsAlly
                    ? (ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f))
                    : (ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f));
                var block = new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", healthColor);
                block.SetColor("_Color", healthColor);
                renderer.SetPropertyBlock(block);
            }
        }
        private string BuildStageInfo()
        {
            if (currentStage == null) return "NO CAMPAIGN STAGE SELECTED";
            string enemiesLine = string.Join("  •  ", currentStage.EnemyIds);
            string bossLine = currentStage.IsBossStage ? "   //   BOSS ENCOUNTER: " + currentStage.BossId.Replace('_', ' ') : "";
            bool rewardAvailable = currentStage.StageNumber > CampaignProgress.HighestCompletedStage;
            string rewardLine = rewardAvailable
                ? "FIRST CLEAR REWARD: " + currentStage.GoldReward + " GOLD  •  " + currentStage.ExperienceReward + " XP"
                : "REPLAY: FIRST-CLEAR REWARD ALREADY CLAIMED";
            return "CHAPTER " + currentStage.Chapter + "  //  STAGE " + currentStage.StageNumber + " — " +
                   currentStage.Title.ToUpperInvariant() + "\n" + enemiesLine + bossLine + "\n" + rewardLine;
        }

        private string SkillName(string guardian)
        {
            if(active!=null && active.Name==guardian && !string.IsNullOrEmpty(active.SkillName)) return active.SkillName;
            if (active != null && active.Name == guardian && active.SignatureSkill != null && !string.IsNullOrEmpty(active.SignatureSkill.DisplayName)) return active.SignatureSkill.DisplayName;
            switch (guardian)
            {
                case "IGNIS": return "INFERNO CLAW";
                case "SHIP": return "VERDANT RENEWAL";
                case "BRUM": return "STONE AEGIS";
                case "FROST": return "GLACIAL LOCK";
                case "VOLT": return "CHAIN LIGHTNING";
                default: return "SKILL";
            }
        }

        private string CombatStatus(Combatant unit)
        {
            if (unit == null) return string.Empty;
            var states = new List<string>();
            if (unit.Shield > 0) states.Add("SHIELD " + unit.Shield);
            if (unit.BurnTurns > 0) states.Add("BURN " + unit.BurnTurns);
            if (unit.FreezeTurns > 0) states.Add("FROZEN " + unit.FreezeTurns);
            if (unit.StunTurns > 0) states.Add("STUN " + unit.StunTurns);
            if (unit.BuffTurns > 0) states.Add("BUFF " + unit.BuffTurns);
            if (unit.Defending) states.Add("GUARD");
            return states.Count == 0 ? "NORMAL" : string.Join("  /  ", states);
        }

        private void RefreshHud()
        {
            if(statusText==null)return;
            string stageLabel = currentStage == null ? "CAMPAIGN" :
                "CHAPTER "+currentStage.Chapter+"  /  STAGE "+currentStage.StageNumber+"  —  "+currentStage.Title.ToUpperInvariant();
            statusText.text=GlikaRussianLocalization.Translate(stageLabel);
            if (stageInfoText != null)
            {
                stageInfoText.gameObject.SetActive(!battleStarted && !shopOpen && !collectionOpen);
                stageInfoText.text = GlikaRussianLocalization.Translate(BuildStageInfo());
            }
            turnText.text=GlikaRussianLocalization.Translate(battleStarted
                ? "ROUND "+round+"   |   "+(active==null?"READY":active.Name+"  SPD "+active.Speed+"  ["+CombatStatus(active)+"]")+
                  (selectedTarget==null?"":"   TARGET: "+selectedTarget.Name+" ["+CombatStatus(selectedTarget)+"]")
                : "LVL "+CampaignProgress.PlayerLevel+"  XP "+CampaignProgress.ExperienceIntoLevel+"/"+CampaignProgress.ExperienceToNextLevel+"  |  GOLD "+CampaignProgress.Current.GoldBalance+"  |  "+CampaignProgress.HighestCompletedStage+"/"+CampaignCatalog.StageCount+" CLEARED");
            if(skillButton!=null)
            {
                var skillLabel=skillButton.GetComponentInChildren<Text>();
                if(skillLabel!=null)
                    skillLabel.text=GlikaRussianLocalization.Translate(active==null?"SKILL":SkillName(active.Name)+(active.Cooldown>0?"  //  CD "+active.Cooldown:""));
            }
            SetButtons(battleStarted && !battleOver && !paused && !enemyTurnPending &&
                       active!=null && active.IsAlly);
            EnsureCombatControlsVisible();
        }
        private void SetButtons(bool enabled)
        {
            bool canAct = enabled && battleStarted && !battleOver && !paused &&
                          !enemyTurnPending && active!=null && active.IsAlly;
            if(attackButton!=null) attackButton.interactable=canAct;
            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0;
            if(ultimateButton!=null){ultimateButton.interactable=canAct&&active.UltimateCooldown==0;var label=ultimateButton.GetComponentInChildren<Text>(true);if(label!=null)label.text=active!=null&&active.UltimateCooldown>0?"МОЩНЫЙ УДАР // "+active.UltimateCooldown:"МОЩНЫЙ УДАР";}
            if(defendButton!=null) defendButton.interactable=canAct;
            if(targetButton!=null)
            {
                targetButton.interactable=canAct && enemies.Any(x=>x.Alive);
                var targetLabel=targetButton.GetComponentInChildren<Text>();
                if(targetLabel!=null)
                    targetLabel.text=selectedTarget!=null && selectedTarget.Alive
                        ? "ЦЕЛЬ: "+GlikaRussianLocalization.Translate(selectedTarget.Name)
                        : "ВЫБРАТЬ ЦЕЛЬ";
            }
        }
        private void WriteLog(string message)
        {
            if(logText==null)return;message=GlikaRussianLocalization.Translate(message);logText.text=message+"\n"+logText.text;
            var lines=logText.text.Split('\n');if(lines.Length>3)logText.text=string.Join("\n",lines.Take(3));
        }
        private static void SetMaterial(GameObject target,Color color)
        {
            var renderer=target.GetComponent<Renderer>();if(renderer==null)return;
            var material=Resources.Load<Material>("GLIKA_RuntimeLit");
            if(material==null)
            {
                Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeLit.mat is missing; renderer disabled to prevent pink materials.");
                renderer.enabled=false;
                return;
            }
            renderer.sharedMaterial=material;
            var block=new MaterialPropertyBlock();
            block.SetColor("_BaseColor",color);
            block.SetColor("_Color",color);
            block.SetColor("_EmissionColor",color.maxColorComponent>.55f?color*.28f:Color.black);
            renderer.SetPropertyBlock(block);
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
            renderer.receiveShadows=true;
        }
    }

    public sealed class TargetClick : MonoBehaviour, IPointerClickHandler
    {
        private BattlePrototype battle;private bool isAlly;private int lane;
        public void Initialize(BattlePrototype controller,bool ally,int index){battle=controller;isAlly=ally;lane=index;}
        public void OnPointerClick(PointerEventData eventData)
        {
            SelectTarget();
        }

        private void OnMouseDown()
        {
            // Keep the legacy raycast as a fallback for desktop/editor play.
            SelectTarget();
        }

        private void SelectTarget()
        {
            if (battle == null) return;
            if (isAlly) battle.SelectAlly(lane);
            else battle.SelectEnemy(lane);
        }
    }
}