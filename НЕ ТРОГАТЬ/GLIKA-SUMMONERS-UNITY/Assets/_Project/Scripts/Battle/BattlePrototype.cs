using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    public sealed class BattlePrototype : MonoBehaviour
    {
        private readonly List<Combatant> allies = new List<Combatant>();
        private readonly List<Combatant> enemies = new List<Combatant>();
        private readonly List<Combatant> turnQueue = new List<Combatant>();
        private readonly Dictionary<Combatant, GameObject> visuals = new Dictionary<Combatant, GameObject>();
        private readonly Dictionary<Combatant, Transform> healthBars = new Dictionary<Combatant, Transform>();
        private readonly Dictionary<Combatant, GameObject> targetMarkers = new Dictionary<Combatant, GameObject>();
        private Text statusText, turnText, logText;
        private Button attackButton, skillButton, defendButton, continueButton;
        private Button previousStageButton, nextStageButton, startStageButton, shopButton, shopCloseButton, guardianButton;
        private Button collectionButton, collectionCloseButton;
        private Button pauseButton, resumeButton, returnToCampaignButton;
        private GameObject pausePanel;
        private RectTransform safeAreaRoot;
        private Rect lastSafeArea = new Rect(-1f, -1f, -1f, -1f);
        private Transform arenaRoot;
        private bool paused;
        private Text collectionText, stageInfoText, combatActionHint;
        private readonly List<Button> shopItemButtons = new List<Button>();
        private bool shopOpen, collectionOpen;
        private int selectedGuardianIndex;
        private int selectedStageNumber = 1;
        private bool battleStarted;
        private Combatant active, selectedTarget;
        private int round;
        private int battleTurnIndex;
        private bool battleOver;
        private bool enemyTurnPending;
        private float lastPlayerActionTime = -1f;
        private CampaignStageDefinition currentStage;

        private static readonly CreatureSpec[] PlayerRoster =
        {
            new CreatureSpec("IGNIS", "FIRE", 125, 24, 13, 18, new Color(1f,.30f,.12f)),
            new CreatureSpec("SHIP", "NATURE", 145, 13, 17, 15, new Color(.25f,.82f,.38f)),
            new CreatureSpec("BRUM", "EARTH", 175, 17, 23, 8, new Color(.66f,.48f,.28f)),
            new CreatureSpec("FROST", "ICE", 120, 19, 12, 17, new Color(.32f,.78f,1f)),
            new CreatureSpec("VOLT", "ELECTRIC", 112, 21, 11, 23, new Color(1f,.86f,.22f))
        };
        private static readonly CreatureSpec[] EnemyRoster =
        {
            new CreatureSpec("CINDER", "FIRE", 112, 17, 11, 15, new Color(.75f,.22f,.16f)),
            new CreatureSpec("MOSS", "NATURE", 132, 13, 15, 12, new Color(.19f,.52f,.25f)),
            new CreatureSpec("BASALT", "EARTH", 158, 16, 19, 7, new Color(.42f,.35f,.30f)),
            new CreatureSpec("GLACIER", "ICE", 116, 18, 11, 14, new Color(.23f,.55f,.78f)),
            new CreatureSpec("SPARK", "ELECTRIC", 108, 19, 10, 20, new Color(.78f,.68f,.18f))
        };

        private sealed class CreatureSpec
        {
            public readonly string Id, Name, Element;
            public readonly int Hp, Attack, Defense, Speed;
            public readonly Color Color;
            public readonly CreatureDefinition Definition;
            public CreatureSpec(string name, string element, int hp, int attack, int defense, int speed, Color color, CreatureDefinition definition = null, string id = null)
            { Id=string.IsNullOrEmpty(id) ? name : id; Name=name; Element=element; Hp=hp; Attack=attack; Defense=defense; Speed=speed; Color=color; Definition=definition; }
        }
        private sealed class Combatant
        {
            public string CreatureId, Name, Element;
            public SkillDefinition SignatureSkill;
            public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns, BuffTurns, BuffAttackBonus, BuffAppliedAtTurn;
            public bool IsAlly, IsBoss, Defending, BossAbilityPrimed, BossPhaseTwo;
            public int Lane;
            public bool Alive => Hp > 0;
        }

        private void Update()
        {
            if (safeAreaRoot != null && Screen.safeArea != lastSafeArea)
                ApplySafeArea();
            EnsureCombatControlsVisible();
        }

        // Keep the action row visible throughout an active encounter, including
        // after pause/resume and campaign-to-battle UI transitions.
        private void EnsureCombatControlsVisible()
        {
            bool inBattle = battleStarted && !battleOver;
            if (attackButton != null && attackButton.gameObject.activeSelf != inBattle)
                attackButton.gameObject.SetActive(inBattle);
            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)
                skillButton.gameObject.SetActive(inBattle);
            if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)
                defendButton.gameObject.SetActive(inBattle);

            if (combatActionHint != null)
            {
                combatActionHint.gameObject.SetActive(inBattle);
                if (inBattle)
                {
                    bool playerTurn = !paused && !enemyTurnPending && active != null && active.IsAlly;
                    combatActionHint.text = playerTurn
                        ? (selectedTarget == null ? "ВАШ ХОД — ВЫБЕРИТЕ ПРОТИВНИКА И ДЕЙСТВИЕ" : "ЦЕЛЬ ВЫБРАНА — ВЫБЕРИТЕ ДЕЙСТВИЕ")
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
            BuildArena(); BuildCamera(); BuildHud();
            WriteLog("CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.");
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
            foreach (var visual in visuals.Values)
                if (visual != null) Destroy(visual);
            allies.Clear(); enemies.Clear(); turnQueue.Clear();
            visuals.Clear(); healthBars.Clear(); targetMarkers.Clear();
            ClearTargetSelection();
            selectedStageNumber = currentStage == null ? CampaignProgress.HighestUnlockedStage : currentStage.StageNumber;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            battleStarted = false; battleOver = false; round = 0; active = null;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            SetButtons(false);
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
                FindObjectsOfType<GameObject>().Select(x => x.GetInstanceID()));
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
                allyPad.transform.position=new Vector3(-4.5f,-.08f,z);
                allyPad.transform.localScale=new Vector3(1.05f,.035f,1.05f);
                SetMaterial(allyPad,runeColor);
                Destroy(allyPad.GetComponent<Collider>());
                var enemyPad=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                enemyPad.name="Corruption Rune";
                enemyPad.transform.position=new Vector3(4.5f,-.075f,z);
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

            var root = new GameObject("Campaign Arena");
            arenaRoot = root.transform;
            foreach (var sceneObject in FindObjectsOfType<GameObject>())
            {
                if (!existingObjects.Contains(sceneObject.GetInstanceID()) && sceneObject != root)
                    sceneObject.transform.SetParent(arenaRoot, true);
            }
        }

        private void BuildCombatants()
        {
            battleTurnIndex = 0;
            var definitions = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures");
            var byId = new Dictionary<string, CreatureDefinition>(StringComparer.Ordinal);
            foreach (var definition in definitions)
            {
                if (definition == null || string.IsNullOrEmpty(definition.CreatureId)) continue;
                if (byId.ContainsKey(definition.CreatureId))
                {
                    Debug.LogError("[GLIKA] Duplicate CreatureDefinition ID: " + definition.CreatureId);
                    continue;
                }
                byId.Add(definition.CreatureId, definition);
            }

            bool completeStarterDefinitions = PlayerRoster.All(x => byId.ContainsKey(x.Name));
            if (completeStarterDefinitions)
            {
                for (int i = 0; i < PlayerRoster.Length; i++)
                {
                    var definition = byId[PlayerRoster[i].Name];
                    var spec = new CreatureSpec(
                        definition.DisplayName,
                        definition.Element.ToString().ToUpperInvariant(),
                        definition.MaxHealth,
                        definition.Attack,
                        definition.Defense,
                        definition.Speed,
                        definition.AccentColor,
                        definition,
                        definition.CreatureId);
                    allies.Add(CreateCombatant(spec, true, i));
                }
            }
            else
            {
                Debug.LogWarning("[GLIKA] Starter CreatureDefinition assets are incomplete. Using the legacy starter roster as a safe fallback.");
                for (int i = 0; i < PlayerRoster.Length; i++)
                    allies.Add(CreateCombatant(PlayerRoster[i], true, i));
            }

            string[] enemyIds = currentStage != null ? currentStage.EnemyIds : new[] { "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK" };
            for (int i = 0; i < enemyIds.Length; i++)
            {
                var enemySpec = EnemyRoster.FirstOrDefault(x => x.Name == enemyIds[i]);
                if (enemySpec != null)
                    enemies.Add(CreateCombatant(enemySpec, false, i));
            }
        }

        private Combatant CreateCombatant(CreatureSpec spec,bool ally,int lane)
        {
            bool isBoss = !ally && currentStage != null && currentStage.IsBossStage &&
                          lane == currentStage.EnemyIds.Length - 1;
            string displayName = isBoss ? currentStage.BossId : spec.Name;
            float stageSteps = currentStage == null ? 0f : Mathf.Max(0, currentStage.StageNumber - 1);
            // A gentle early curve becomes more demanding in later chapters.
            float stageScale = !ally && currentStage != null
                ? 1f + stageSteps * 0.04f + stageSteps * stageSteps * 0.0008f
                : 1f;
            int creatureLevel = ally ? CampaignProgress.GetCreatureLevel(spec.Id) : 1;
            float growth = ally ? 1f + (creatureLevel - 1) * 0.035f : 1f;
            EquipmentDefinition equipment = ally ? CampaignProgress.GetEquippedEquipment(spec.Id) : null;
            int maxHp = Mathf.RoundToInt(spec.Hp * growth * stageScale * (isBoss ? 2.3f : 1f)) + (equipment == null ? 0 : equipment.Health);
            string combatElement = isBoss ? BossElement(currentStage.BossId) : spec.Element;
            var unit=new Combatant{CreatureId=spec.Id,Name=displayName,Element=combatElement,MaxHp=maxHp,Hp=maxHp,
                Attack=Mathf.RoundToInt(spec.Attack * growth * stageScale * (isBoss ? 1.45f : 1f)) + (equipment == null ? 0 : equipment.Attack),
                Defense=Mathf.RoundToInt(spec.Defense * growth * stageScale * (isBoss ? 1.25f : 1f)) + (equipment == null ? 0 : equipment.Defense),
                Speed=Mathf.Max(1, spec.Speed + (equipment == null ? 0 : equipment.Speed)),SignatureSkill=ally && spec.Definition != null ? spec.Definition.SignatureSkill : null,IsAlly=ally,IsBoss=isBoss,Lane=lane};
            if (ally)
                unit.Hp = Mathf.Clamp(Mathf.RoundToInt(maxHp * CampaignProgress.GetCreatureHealthPermille(spec.Id) / 1000f), 1, maxHp);
            var root=new GameObject(displayName);
            if (isBoss) root.transform.localScale = Vector3.one * 1.35f;
            root.transform.position=new Vector3(ally?-4.5f:4.5f,.05f,(lane-2)*1.5f);
            string visualId = ally ? spec.Id : isBoss ? BossVisualId(currentStage.BossId) : EnemyVisualId(spec.Name);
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
            label.transform.localPosition=new Vector3(0,2.0f,0);
            if (Camera.main != null)
                label.transform.rotation=Quaternion.LookRotation(Camera.main.transform.position-label.transform.position);
            var text=label.AddComponent<TextMesh>();
            text.text=ally ? displayName+"  Lv."+creatureLevel : displayName;text.fontSize=isBoss?52:44;text.characterSize=.065f;
            text.anchor=TextAnchor.MiddleCenter;text.alignment=TextAlignment.Center;text.color=Color.white;
            var bar=GameObject.CreatePrimitive(PrimitiveType.Cube);
            bar.name="HealthBar";bar.transform.SetParent(root.transform,false);
            bar.transform.localPosition=new Vector3(0,-.05f,-.2f);bar.transform.localScale=new Vector3(1.05f,.075f,.12f);
            SetMaterial(bar,new Color(.12f,.9f,.38f));Destroy(bar.GetComponent<Collider>());
            healthBars[unit]=bar.transform;visuals[unit]=root;
            {
                var marker=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name=ally ? "Ally Target Marker" : "Enemy Target Marker";
                marker.transform.SetParent(root.transform,false);
                marker.transform.localPosition=new Vector3(0,-.015f,0);
                marker.transform.localScale=new Vector3(1.45f,.018f,1.15f);
                SetMaterial(marker,ally ? new Color(.22f,.72f,1f) : new Color(.12f,1f,.72f));
                Destroy(marker.GetComponent<Collider>());
                marker.SetActive(false);
                targetMarkers[unit]=marker;
            }
            return unit;
        }

        private string BossElement(string bossId)
        {
            switch (bossId)
            {
                case "CINDER_ALPHA": return "FIRE";
                case "MOSSHEART_COLOSSUS": return "NATURE";
                default: return "ELECTRIC";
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
            switch (bossId)
            {
                case "CINDER_ALPHA": return "IGNIS";
                case "MOSSHEART_COLOSSUS": return "SHIP";
                default: return "VOLT";
            }
        }

        private string EnemyVisualId(string name)
        {
            switch(name){case "CINDER":return "IGNIS";case "MOSS":return "SHIP";case "BASALT":return "BRUM";case "GLACIER":return "FROST";default:return "VOLT";}
        }

        private void BuildCamera()
        {
            var go=Camera.main!=null?Camera.main.gameObject:new GameObject("Main Camera");
            go.tag="MainCamera";
            var camera=go.GetComponent<Camera>()??go.AddComponent<Camera>();
            camera.transform.position=new Vector3(0,12.5f,-15.5f);
            camera.transform.rotation=Quaternion.Euler(38,0,0);
            camera.fieldOfView=46;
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
            scaler.referenceResolution=new Vector2(1920,1080);go.AddComponent<GraphicRaycaster>();
            var safeAreaObject = new GameObject("Safe Area");
            safeAreaObject.transform.SetParent(canvas.transform, false);
            safeAreaRoot = safeAreaObject.AddComponent<RectTransform>();
            ApplySafeArea();
            var es=new GameObject("EventSystem");es.AddComponent<UnityEngine.EventSystems.EventSystem>();
            es.AddComponent<UnityEngine.EventSystems.StandaloneInputModule>();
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
            logText=MakeText(safeAreaRoot,"",new Vector2(0,0),new Vector2(0,0),new Vector2(38,34),18,TextAnchor.LowerLeft,new Color(.75f,.92f,.82f));
            logText.rectTransform.sizeDelta = new Vector2(620,220);
            combatActionHint = MakeText(safeAreaRoot,"",new Vector2(.5f,.235f),new Vector2(.5f,.235f),Vector2.zero,24,TextAnchor.MiddleCenter,new Color(.55f,1f,.72f));
            combatActionHint.rectTransform.sizeDelta = new Vector2(1120,58);
            MakeButton(safeAreaRoot,"АТАКА",new Vector2(.35f,.115f),new Vector2(280,88),()=>PlayerAction("attack"),out attackButton);
            MakeButton(safeAreaRoot,"УМЕНИЕ",new Vector2(.50f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);
            MakeButton(safeAreaRoot,"ЗАЩИТА",new Vector2(.65f,.115f),new Vector2(280,88),()=>PlayerAction("defend"),out defendButton);
            MakeButton(safeAreaRoot,"NEXT STAGE",new Vector2(.80f,.20f),new Vector2(250,64),RestartStage,out continueButton);
            continueButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"<",new Vector2(.39f,.84f),new Vector2(90,64),()=>ChangeSelectedStage(-1),out previousStageButton);
            MakeButton(safeAreaRoot,">",new Vector2(.61f,.84f),new Vector2(90,64),()=>ChangeSelectedStage(1),out nextStageButton);
            MakeButton(safeAreaRoot,"START BATTLE",new Vector2(.50f,.73f),new Vector2(280,72),BeginSelectedStage,out startStageButton);
            MakeButton(safeAreaRoot,"EQUIPMENT SHOP",new Vector2(.50f,.61f),new Vector2(280,64),ToggleShop,out shopButton);
            MakeButton(safeAreaRoot,"GUARDIAN CODEX",new Vector2(.50f,.49f),new Vector2(280,64),ToggleCollection,out collectionButton);
            collectionText=MakeText(safeAreaRoot,"",new Vector2(.50f,.50f),new Vector2(.50f,.50f),Vector2.zero,25,TextAnchor.MiddleCenter,new Color(.72f,1f,.82f));
            collectionText.rectTransform.sizeDelta=new Vector2(1120,650);
            collectionText.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"CLOSE CODEX",new Vector2(.50f,.17f),new Vector2(260,58),ToggleCollection,out collectionCloseButton);
            collectionCloseButton.gameObject.SetActive(false);
            for (int i=0;i<EquipmentCatalog.Items.Count;i++)
            {
                int itemIndex=i;
                Button itemButton;
                MakeButton(safeAreaRoot,"",new Vector2(.50f,.66f-i*.09f),new Vector2(540,64),
                    ()=>PurchaseOrEquipItem(itemIndex),out itemButton);
                itemButton.gameObject.SetActive(false);
                shopItemButtons.Add(itemButton);
            }
            MakeButton(safeAreaRoot,"GUARDIAN: IGNIS",new Vector2(.50f,.09f),new Vector2(300,58),CycleShopGuardian,out guardianButton);
            guardianButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"CLOSE SHOP",new Vector2(.50f,.18f),new Vector2(240,54),ToggleShop,out shopCloseButton);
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
            text.text=value;text.fontSize=size;text.alignment=alignment;text.color=color;return text;
        }

        private void MakeButton(Transform parent,string caption,Vector2 anchor,Vector2 size,Action action,out Button button)
        {
            var go=new GameObject(caption);go.transform.SetParent(parent,false);
            var rect=go.AddComponent<RectTransform>();rect.anchorMin=anchor;rect.anchorMax=anchor;
            rect.pivot=new Vector2(.5f,.5f);rect.anchoredPosition=Vector2.zero;rect.sizeDelta=size;
            var image=go.AddComponent<Image>();image.color=new Color(.025f,.15f,.105f,.97f);
            button=go.AddComponent<Button>();button.targetGraphic=image;button.onClick.AddListener(()=>action());
            var label=new GameObject("Label");label.transform.SetParent(go.transform,false);
            var lr=label.AddComponent<RectTransform>();lr.anchorMin=Vector2.zero;lr.anchorMax=Vector2.one;lr.offsetMin=Vector2.zero;lr.offsetMax=Vector2.zero;
            var text=label.AddComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.text=caption;text.fontSize=22;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.5f,1,.72f);
        }

        private void StartRound()
        {
            turnQueue.Clear();turnQueue.AddRange(allies.Concat(enemies).Where(x=>x.Alive).OrderByDescending(x=>x.Speed));
            foreach(var unit in turnQueue)unit.Defending=false;
            round++;AdvanceTurn();
        }
        private void AdvanceTurn()
        {
            if(battleOver)return;
            if(!allies.Any(x=>x.Alive)||!enemies.Any(x=>x.Alive))
            {
                bool defeated = enemies.Any(x=>x.Alive);
                battleOver=true;
                if (defeated)
                {
                    statusText.text="DEFEAT";
                    if (continueButton != null)
                    {
                        continueButton.GetComponentInChildren<Text>().text="RETRY";
                        continueButton.gameObject.SetActive(true);
                    }
                }
                else
                {
                    int previousPlayerLevel = CampaignProgress.PlayerLevel;
                    var previousGuardianLevels = allies.ToDictionary(x => x.CreatureId,
                        x => CampaignProgress.GetCreatureLevel(x.CreatureId));
                    bool firstClear = currentStage != null &&
                                      currentStage.StageNumber > CampaignProgress.HighestCompletedStage;
                    string[] partyIds = allies.Select(x => x.CreatureId).ToArray();
                    int[] partyHp = allies.Select(x => x.Hp).ToArray();
                    int[] partyMaxHp = allies.Select(x => x.MaxHp).ToArray();
                    bool saved = currentStage != null && CampaignProgress.RecordVictory(
                        currentStage.StageNumber, currentStage.GoldReward, currentStage.ExperienceReward,
                        partyIds, partyHp, partyMaxHp);
                    statusText.text=saved?"VICTORY  //  "+currentStage.Title.ToUpperInvariant():"VICTORY";
                    if (saved)
                    {
                        if (firstClear)
                            WriteLog("FIRST CLEAR — "+currentStage.GoldReward+" GOLD, "+currentStage.ExperienceReward+" XP. LEVEL "+CampaignProgress.PlayerLevel+".");
                        else
                            WriteLog("REPLAY CLEAR — FIRST-CLEAR REWARDS ALREADY CLAIMED.");

                        if (CampaignProgress.PlayerLevel > previousPlayerLevel)
                            WriteLog("SUMMONER LEVEL UP!  LV."+CampaignProgress.PlayerLevel+".");
                        foreach (var guardian in allies)
                        {
                            int newLevel = CampaignProgress.GetCreatureLevel(guardian.CreatureId);
                            if (newLevel > previousGuardianLevels[guardian.CreatureId])
                                WriteLog(guardian.Name+" LEVEL UP!  LV."+newLevel+".");
                        }
                    }
                    else
                        WriteLog("PROGRESS SAVE FAILED — stage rewards were not committed.");
                    if (continueButton != null)
                    {
                        continueButton.GetComponentInChildren<Text>().text = !saved ? "REPLAY STAGE" :
                            currentStage != null && currentStage.StageNumber == CampaignCatalog.StageCount ? "REPLAY FINAL" : "NEXT STAGE";
                        continueButton.gameObject.SetActive(true);
                    }
                }
                turnText.text="BATTLE COMPLETE";
                if (pauseButton != null) pauseButton.gameObject.SetActive(false);
                SetButtons(false);return;
            }
            while(turnQueue.Count>0&&!turnQueue[0].Alive)turnQueue.RemoveAt(0);
            if(turnQueue.Count==0){StartRound();return;}
            active=turnQueue[0];ClearTargetSelection();
            if(active.Cooldown>0)active.Cooldown--;
            if(active.EnemySkillCooldown>0)active.EnemySkillCooldown--;
            if(active.BossControlCooldown>0)active.BossControlCooldown--;
            if(active.BurnTurns>0)
            {
                active.Hp=Mathf.Max(0,active.Hp-active.BurnDamage);active.BurnTurns--;
                UpdateHealthBar(active);WriteLog(active.Name+" suffers "+active.BurnDamage+" burn damage.");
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
            if(selectedTarget!=null)
            {
                if(targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);
                RefreshHud();
                WriteLog("Ally selected: "+selectedTarget.Name+".");
            }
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
            else if (bossTurn && round > 0 && round % 3 == 2)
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
            if(action!="attack"&&action!="skill"&&action!="defend")return;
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
            if (action == "attack" && (target == null || target.IsAlly))
                target = enemies.FirstOrDefault(x => x.Alive);
            if(action=="defend"){active.Defending=true;WriteLog(active.Name+" braces behind an energy guard.");}
            else if(action=="attack"&&target!=null)DealDamage(active,target,active.Attack,"attacks");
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
            Combatant enemyTarget = selected != null && selected.Alive && !selected.IsAlly
                ? selected
                : enemies.FirstOrDefault(x => x.Alive);

            switch (skill.Effect)
            {
                case SkillEffect.Damage:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    return true;

                case SkillEffect.HealLowestAlly:
                {
                    Combatant wounded = allies.Where(x => x.Alive && x.Hp < x.MaxHp)
                        .OrderBy(x => (float)x.Hp / x.MaxHp).FirstOrDefault();
                    if (wounded == null)
                    {
                        WriteLog(skill.DisplayName + " is unnecessary — all living allies are at full health.");
                        return false;
                    }
                    int restored = Mathf.Min(power, wounded.MaxHp - wounded.Hp);
                    wounded.Hp += restored;
                    UpdateHealthBar(wounded);
                    if (visuals.TryGetValue(wounded, out var visual))
                    {
                        SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f,
                            "+" + restored + " HP", new Color(.3f,1f,.48f));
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
                    if (gained <= 0)
                    {
                        WriteLog(shieldTarget.Name + "'s shield is already at maximum capacity (" + cap + ").");
                        return false;
                    }
                    if (visuals.TryGetValue(shieldTarget, out var shieldVisual))
                    {
                        SpawnRecoveryNumber(shieldVisual.transform.position + Vector3.up * 1.8f,
                            "+" + gained + " SHIELD", new Color(1f,.78f,.28f));
                        SpawnImpact(shieldVisual.transform.position, new Color(1f,.72f,.24f));
                    }
                    WriteLog(caster.Name + " uses " + skill.DisplayName + " — " + shieldTarget.Name + " gains " + gained + " shield.");
                    return true;
                }

                case SkillEffect.Buff:
                {
                    Combatant buffTarget = selected != null && selected.Alive && selected.IsAlly ? selected : caster;
                    int bonus = Mathf.Max(1, power);
                    if (buffTarget.BuffTurns > 0)
                        buffTarget.Attack = Mathf.Max(1, buffTarget.Attack - buffTarget.BuffAttackBonus);
                    buffTarget.BuffAttackBonus = bonus;
                    buffTarget.BuffTurns = Mathf.Max(1, skill.Duration);
                    buffTarget.BuffAppliedAtTurn = battleTurnIndex;
                    buffTarget.Attack += bonus;
                    WriteLog(caster.Name + " uses " + skill.DisplayName + " — " + buffTarget.Name + " gains +" + bonus + " ATK for " + buffTarget.BuffTurns + " turns.");
                    return true;
                }

                case SkillEffect.ApplyBurn:
                    if (enemyTarget == null) return false;
                    DealDamage(caster, enemyTarget, power, "uses " + skill.DisplayName + " on");
                    if (enemyTarget.Alive)
                    {
                        enemyTarget.BurnTurns = Mathf.Max(1, skill.Duration);
                        enemyTarget.BurnDamage = Mathf.Max(1, skill.SecondaryPower);
                        WriteLog(enemyTarget.Name + " is burning for " + enemyTarget.BurnTurns + " turns.");
                    }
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
                        Combatant chained = enemies.Where(x => x.Alive && x != enemyTarget)
                            .OrderBy(x => x.Hp).FirstOrDefault();
                        if (chained != null)
                        {
                            int chainPower = Mathf.Max(1, Mathf.RoundToInt(power * Mathf.Clamp01(skill.ChainDamageRatio)));
                            DealDamage(caster, chained, chainPower, "chains " + skill.DisplayName + " into");
                            if (chained.Alive) ApplyPlayerControl(chained, false, Mathf.Max(1, skill.Duration));
                        }
                    }
                    return true;

                default:
                    Debug.LogError("[GLIKA] Unsupported ScriptableObject skill effect: " + skill.Effect);
                    return false;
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
            int appliedDuration = Mathf.Max(1, duration);
            if (freeze) target.FreezeTurns = appliedDuration;
            else target.StunTurns = appliedDuration;
            if (target.IsBoss) target.BossControlCooldown = 2;
            string durationLabel = appliedDuration == 1 ? " turn." : " turns.";
            WriteLog(target.Name + (freeze ? " is frozen for " : " is stunned for ") +
                appliedDuration + durationLabel);
        }

        private float ElementMultiplier(string attackElement, string targetElement)
        {
            // Five-element cycle: FIRE > NATURE > EARTH > ELECTRIC > ICE > FIRE.
            switch (attackElement)
            {
                case "FIRE": return targetElement == "NATURE" ? 1.35f : targetElement == "ICE" ? 1.15f : targetElement == "FIRE" ? .85f : 1f;
                case "NATURE": return targetElement == "EARTH" ? 1.35f : targetElement == "FIRE" ? .85f : 1f;
                case "EARTH": return targetElement == "ELECTRIC" ? 1.35f : targetElement == "NATURE" ? .85f : 1f;
                case "ELECTRIC": return targetElement == "ICE" ? 1.35f : targetElement == "EARTH" ? .85f : 1f;
                case "ICE": return targetElement == "FIRE" ? 1.35f : targetElement == "ELECTRIC" ? .85f : 1f;
                default: return 1f;
            }
        }

        private void DealDamage(Combatant source,Combatant target,int power,string action)
        {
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
            if(visuals.TryGetValue(target,out var visual)&&!target.Alive)visual.transform.localScale=new Vector3(1,.08f,1);
            string affinity = multiplier > 1f ? "  //  ELEMENTAL ADVANTAGE!" : multiplier < 1f ? "  //  RESISTED" : "";
            WriteLog(source.Name+" "+action+" "+target.Name+" for "+hpDamage+" damage"+(absorbed>0?" ("+absorbed+" shield absorbed).":"." )+affinity);
        }
        private Color ElementColor(string element)
        {
            switch (element)
            {
                case "FIRE": return new Color(1f,.22f,.06f);
                case "NATURE": return new Color(.18f,1f,.38f);
                case "EARTH": return new Color(1f,.68f,.2f);
                case "ICE": return new Color(.25f,.82f,1f);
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
                number.transform.rotation = Quaternion.LookRotation(Camera.main.transform.position - number.transform.position);
            var text = number.AddComponent<TextMesh>();
            text.text = value;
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
                number.transform.rotation = Quaternion.LookRotation(Camera.main.transform.position - number.transform.position);
            var text = number.AddComponent<TextMesh>();
            text.text = absorbed > 0 ? "-" + damage + "  (+" + absorbed + " BLOCK)" : "-" + damage;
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
                model.localScale = new Vector3(baseScale.x * breathe, baseScale.y * (2f - breathe), baseScale.z * breathe);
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
            Vector3 start = attacker.localPosition;
            Vector3 direction = (target.position - attacker.position).normalized;
            Vector3 destination = attacker.parent.InverseTransformPoint(attacker.position + direction * .9f);
            const float forwardTime = .12f;
            float elapsed = 0f;
            while (elapsed < forwardTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                attacker.localPosition = Vector3.Lerp(start, destination, Mathf.Clamp01(elapsed / forwardTime));
                yield return null;
            }
            const float returnTime = .16f;
            elapsed = 0f;
            while (elapsed < returnTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                attacker.localPosition = Vector3.Lerp(destination, start, Mathf.Clamp01(elapsed / returnTime));
                yield return null;
            }
            if (attacker != null) attacker.localPosition = start;
        }

        private IEnumerator AnimateHitReaction(Transform target)
        {
            if (target == null) yield break;
            Vector3 original = target.localPosition;
            const float duration = .18f;
            float elapsed = 0f;
            while (elapsed < duration && target != null)
            {
                elapsed += Time.deltaTime;
                float shake = Mathf.Sin(elapsed * 95f) * .10f * (1f - elapsed / duration);
                target.localPosition = original + Vector3.right * shake;
                yield return null;
            }
            if (target != null) target.localPosition = original;
        }

        private IEnumerator AnimateImpact(Vector3 position, Color color)
        {
            var effect = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            effect.name = "Elemental Impact";
            effect.transform.position = position;
            effect.transform.localScale = Vector3.one * .18f;
            var collider = effect.GetComponent<Collider>();
            if (collider != null) Destroy(collider);
            var renderer = effect.GetComponent<Renderer>();
            var shader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color") ?? Shader.Find("Standard");
            if (shader != null)
            {
                renderer.material = new Material(shader);
                renderer.material.color = color;
            }
            const float duration = .32f;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float pulse = Mathf.Lerp(.18f, 1.35f, t);
                effect.transform.localScale = Vector3.one * pulse;
                yield return null;
            }
            if (effect != null) Destroy(effect);
        }

        private void ShowStageSelection()
        {
            battleStarted = false;
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(true);
            if (startStageButton != null) startStageButton.gameObject.SetActive(true);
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
            if (collectionText != null) collectionText.gameObject.SetActive(collectionOpen);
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
                int level = CampaignProgress.GetCreatureLevel(spec.Id);
                int xp = CampaignProgress.GetCreatureExperience(spec.Id);
                float growth = 1f + (level - 1) * 0.035f;
                var gear = CampaignProgress.GetEquippedEquipment(spec.Id);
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
            collectionText.text = string.Join("\n", lines);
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
            string guardianId = PlayerRoster[selectedGuardianIndex].Name;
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

        private void RefreshShopButtons()
        {
            string guardianId = PlayerRoster[selectedGuardianIndex].Name;
            if (guardianButton != null)
                guardianButton.GetComponentInChildren<Text>().text = "GUARDIAN: " + guardianId + "  (CHANGE)";
            for (int i=0;i<shopItemButtons.Count && i<EquipmentCatalog.Items.Count;i++)
            {
                var item = EquipmentCatalog.Items[i];
                bool owned = CampaignProgress.GetInventoryQuantity(item.Id) > 0;
                var equipped = CampaignProgress.GetEquippedEquipment(guardianId);
                bool isEquipped = equipped != null && equipped.Id == item.Id;
                var otherOwner = Array.Find(CampaignProgress.Current.EquippedItems,
                    x => x != null && x.ItemId == item.Id && x.CreatureId != guardianId);
                bool usedElsewhere = otherOwner != null;
                var label = shopItemButtons[i].GetComponentInChildren<Text>();
                string actionLabel = isEquipped ? item.Name + "  //  EQUIPPED" :
                    usedElsewhere ? item.Name + "  //  IN USE: " + otherOwner.CreatureId :
                    owned ? "EQUIP " + item.Name + "  //  OWNED" :
                    "BUY " + item.Name + "  //  " + item.Cost + " GOLD";
                label.text = actionLabel + "\n" + item.Description + "  |  HP " + Signed(item.Health) +
                    "  ATK " + Signed(item.Attack) + "  DEF " + Signed(item.Defense) + "  SPD " + Signed(item.Speed);
                label.fontSize = 16;
                shopItemButtons[i].interactable = !isEquipped && !usedElsewhere;
            }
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
            BuildCombatants();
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
            // Capture the outcome before clearing combatant collections.
            // Clearing enemies first made a defeat look like a victory and skipped the retry.
            bool wasDefeat = battleOver && enemies.Any(x => x.Alive);
            int nextStageNumber = CampaignProgress.HighestUnlockedStage;
            if (battleOver && currentStage != null)
            {
                nextStageNumber = wasDefeat
                    ? currentStage.StageNumber
                    : Mathf.Min(currentStage.StageNumber + 1, CampaignProgress.HighestUnlockedStage);
            }

            foreach (var visual in visuals.Values)
                if (visual != null) Destroy(visual);
            allies.Clear(); enemies.Clear(); turnQueue.Clear(); visuals.Clear(); healthBars.Clear(); targetMarkers.Clear();
            ClearTargetSelection();
            selectedStageNumber = Mathf.Clamp(nextStageNumber, 1, CampaignCatalog.StageCount);
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            round = 0; battleOver = false; battleStarted = true; active = null;
            BuildCombatants();
            if (pauseButton != null) pauseButton.gameObject.SetActive(true);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            WriteLog("ENTERING "+(currentStage == null ? "CAMPAIGN" : currentStage.Title.ToUpperInvariant())+".");
            StartRound();
            RefreshHud();
        }

        private void EndTurn()
        {
            if (active != null && active.BuffTurns > 0 && battleTurnIndex > active.BuffAppliedAtTurn)
            {
                active.BuffTurns--;
                if (active.BuffTurns == 0)
                {
                    active.Attack = Mathf.Max(1, active.Attack - active.BuffAttackBonus);
                    active.BuffAttackBonus = 0;
                    WriteLog(active.Name + "'s attack buff has expired.");
                }
            }
            battleTurnIndex++;
            ClearTargetSelection();
            if (turnQueue.Count > 0) turnQueue.RemoveAt(0);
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
            bar.localPosition=new Vector3(-.525f*(1-ratio),-.05f,-.2f);
            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                if(unit.IsAlly)
                    renderer.material.color=ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f);
                else
                    renderer.material.color=ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f);
            }
        }
        private string BuildStageInfo()
        {
            if (currentStage == null) return "NO CAMPAIGN STAGE SELECTED";
            string enemiesLine = string.Join("  •  ", currentStage.EnemyIds);
            string bossLine = currentStage.IsBossStage ? "   //   BOSS ENCOUNTER: " + currentStage.BossId : "";
            bool rewardAvailable = currentStage.StageNumber > CampaignProgress.HighestCompletedStage;
            string rewardLine = rewardAvailable
                ? "FIRST CLEAR REWARD: " + currentStage.GoldReward + " GOLD  •  " + currentStage.ExperienceReward + " XP"
                : "REPLAY: FIRST-CLEAR REWARD ALREADY CLAIMED";
            return "CHAPTER " + currentStage.Chapter + "  //  STAGE " + currentStage.StageNumber + " — " +
                   currentStage.Title.ToUpperInvariant() + "\n" + enemiesLine + bossLine + "\n" + rewardLine;
        }

        private string SkillName(string guardian)
        {
            if (active != null && active.Name == guardian &&
                active.SignatureSkill != null && !string.IsNullOrEmpty(active.SignatureSkill.DisplayName))
                return active.SignatureSkill.DisplayName;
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
            statusText.text="GLIKA  //  SUMMONERS     "+stageLabel;
            if (stageInfoText != null)
            {
                stageInfoText.gameObject.SetActive(!battleStarted && !shopOpen && !collectionOpen);
                stageInfoText.text = BuildStageInfo();
            }
            turnText.text=battleStarted
                ? "ROUND "+round+"   |   "+(active==null?"READY":active.Name+"  SPD "+active.Speed+"  ["+CombatStatus(active)+"]")+
                  (selectedTarget==null?"":"   TARGET: "+selectedTarget.Name+" ["+CombatStatus(selectedTarget)+"]")
                : "LVL "+CampaignProgress.PlayerLevel+"  XP "+CampaignProgress.ExperienceIntoLevel+"/"+CampaignProgress.ExperienceToNextLevel+"  |  GOLD "+CampaignProgress.Current.GoldBalance+"  |  "+CampaignProgress.HighestCompletedStage+"/"+CampaignCatalog.StageCount+" CLEARED";
            if(skillButton!=null)
            {
                var skillLabel=skillButton.GetComponentInChildren<Text>();
                if(skillLabel!=null)
                    skillLabel.text=active==null?"SKILL":SkillName(active.Name)+(active.Cooldown>0?"  //  CD "+active.Cooldown:"");
            }
            SetButtons(battleStarted && !battleOver && !paused && !enemyTurnPending &&
                       active!=null && active.IsAlly);
            EnsureCombatControlsVisible();
        }
        private void SetButtons(bool enabled)
        {
            bool canAct = enabled && battleStarted && !battleOver && !paused &&
                          !enemyTurnPending && active!=null && active.IsAlly;
            if(attackButton!=null)
            {
                attackButton.interactable=canAct;
                var label=attackButton.GetComponentInChildren<Text>();
                if(label!=null)label.text="АТАКА";
            }
            if(skillButton!=null)
            {
                skillButton.interactable=canAct&&active!=null&&active.Cooldown==0;
                var label=skillButton.GetComponentInChildren<Text>();
                if(label!=null)label.text=active==null?"УМЕНИЕ":GlikaRussianLocalization.Translate(
                    SkillName(active.Name)+(active.Cooldown>0?"  //  ПЕРЕЗАРЯДКА "+active.Cooldown:""));
            }
            if(defendButton!=null)
            {
                defendButton.interactable=canAct;
                var label=defendButton.GetComponentInChildren<Text>();
                if(label!=null)label.text="ЗАЩИТА";
            }
        }
        private void WriteLog(string message)
        {
            if(logText==null)return;logText.text=message+"\n"+logText.text;
            var lines=logText.text.Split('\n');if(lines.Length>5)logText.text=string.Join("\n",lines.Take(5));
        }
        private static void SetMaterial(GameObject target,Color color)
        {
            var renderer=target.GetComponent<Renderer>();if(renderer==null)return;
            var shader=Shader.Find("Universal Render Pipeline/Lit")??Shader.Find("Standard")??Shader.Find("Unlit/Color");
            if(shader!=null)
            {
                var material=new Material(shader);
                material.color=color;
                if(material.HasProperty("_Metallic")) material.SetFloat("_Metallic",.22f);
                if(material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness",.68f);
                if(color.maxColorComponent>.55f && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor",color*.28f);
                }
                renderer.material=material;
                renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows=true;
            }
        }
    }

    public sealed class TargetClick : MonoBehaviour
    {
        private BattlePrototype battle;private bool isAlly;private int lane;
        public void Initialize(BattlePrototype controller,bool ally,int index){battle=controller;isAlly=ally;lane=index;}
        private void OnMouseDown(){if(battle==null)return;if(isAlly)battle.SelectAlly(lane);else battle.SelectEnemy(lane);}
    }
}