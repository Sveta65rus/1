#!/usr/bin/env python3
"""Replace primitive guardian construction with procedural low-poly mesh rigs in disposable Unity copy."""
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
FACTORY = ROOT / "Assets/_Project/Scripts/Battle/GuardianVisualFactory.cs"
BATTLE = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
RIG = ROOT / "Assets/_Project/Scripts/Battle/GuardianProceduralAnimator.cs"

factory = r'''using UnityEngine;
using UnityEngine.Rendering;

namespace Glika.Summoners
{
    /// <summary>Procedural low-poly creature mesh rig. No primitive GameObjects or collider meshes.</summary>
    public static class GuardianVisualFactory
    {
        private static Mesh bodyMesh, hornMesh, crystalMesh;
        private static Material sharedMaterial;
        private static readonly MaterialPropertyBlock PropertyBlock = new MaterialPropertyBlock();

        public static GameObject Create(string id, Color accent, bool enemy, Transform parent, bool boss = false)
        {
            EnsureMeshes();
            var root = new GameObject(id + (enemy ? "_Enemy" : "_Ally"));
            root.transform.SetParent(parent, false);
            var dark = Color.Lerp(accent, new Color(.018f,.025f,.045f), .62f);
            var light = Color.Lerp(accent, Color.white, .48f);
            var metal = Color.Lerp(dark, new Color(.42f,.58f,.68f), .42f);

            Part(root.transform, "Torso", bodyMesh, new Vector3(0,.52f,0), new Vector3(.77f,.68f,.57f), accent, 0);
            Part(root.transform, "Chest", bodyMesh, new Vector3(0,.52f,-.31f), new Vector3(.47f,.43f,.22f), light, 1);
            Part(root.transform, "Head", bodyMesh, new Vector3(0,1.08f,-.12f), new Vector3(.53f,.49f,.49f), accent, 0);
            Part(root.transform, "Muzzle", bodyMesh, new Vector3(0,.91f,-.53f), new Vector3(.29f,.18f,.17f), light, 1);
            Part(root.transform, "Nose", crystalMesh, new Vector3(0,.97f,-.67f), new Vector3(.10f,.07f,.06f), dark, 2);

            float ear = id == "BRUM" ? .18f : .13f;
            Part(root.transform, "Ear_L", id == "FROST" || id == "VOLT" ? hornMesh : crystalMesh,
                new Vector3(-.34f,1.43f,-.08f), new Vector3(ear,.26f,.12f), dark, 2, new Vector3(0,0,-18));
            Part(root.transform, "Ear_R", id == "FROST" || id == "VOLT" ? hornMesh : crystalMesh,
                new Vector3(.34f,1.43f,-.08f), new Vector3(ear,.26f,.12f), dark, 2, new Vector3(0,0,18));

            Part(root.transform, "Eye_L", crystalMesh, new Vector3(-.19f,1.12f,-.55f), new Vector3(.075f,.09f,.045f), Color.white, 2);
            Part(root.transform, "Eye_R", crystalMesh, new Vector3(.19f,1.12f,-.55f), new Vector3(.075f,.09f,.045f), Color.white, 2);
            Color glow = ElementGlow(id);
            Part(root.transform, "Pupil_L", crystalMesh, new Vector3(-.19f,1.12f,-.592f), new Vector3(.035f,.055f,.022f), glow, 2, Vector3.zero, true);
            Part(root.transform, "Pupil_R", crystalMesh, new Vector3(.19f,1.12f,-.592f), new Vector3(.035f,.055f,.022f), glow, 2, Vector3.zero, true);
            Part(root.transform, "ElementCore", crystalMesh, new Vector3(0,.56f,-.53f), new Vector3(.18f,.18f,.12f), glow, 2, Vector3.zero, true);

            // Hierarchical limb pivots allow independent locomotion and strike motion.
            Limb(root.transform,"Arm_L",new Vector3(-.48f,.78f,0),new Vector3(.17f,.36f,.18f),dark);
            Limb(root.transform,"Arm_R",new Vector3(.48f,.78f,0),new Vector3(.17f,.36f,.18f),dark);
            Limb(root.transform,"Leg_0",new Vector3(-.28f,.22f,-.20f),new Vector3(.16f,.31f,.17f),dark);
            Limb(root.transform,"Leg_1",new Vector3(.28f,.22f,-.20f),new Vector3(.16f,.31f,.17f),dark);
            Limb(root.transform,"Leg_2",new Vector3(-.28f,.22f,.25f),new Vector3(.16f,.31f,.17f),dark);
            Limb(root.transform,"Leg_3",new Vector3(.28f,.22f,.25f),new Vector3(.16f,.31f,.17f),dark);

            // Every guardian receives a different crest, tail and shoulder silhouette.
            if (id == "IGNIS")
            {
                Part(root.transform,"Mane",bodyMesh,new Vector3(0,1.0f,.10f),new Vector3(.73f,.57f,.36f),dark,0);
                for(int i=0;i<5;i++) Part(root.transform,"FlameCrest_"+i,hornMesh,new Vector3((i-2)*.17f,1.57f+(i%2)*.08f,.04f),new Vector3(.15f,.34f,.15f),light,2,new Vector3(0,0,(i-2)*-9),true);
                Tail(root.transform,new Vector3(0,.66f,.58f),light,accent);
            }
            else if(id=="SHIP")
            {
                Part(root.transform,"Leaf_Crown_L",crystalMesh,new Vector3(-.27f,1.62f,.02f),new Vector3(.14f,.34f,.07f),light,2,new Vector3(0,0,-28));
                Part(root.transform,"Leaf_Crown_R",crystalMesh,new Vector3(.27f,1.62f,.02f),new Vector3(.14f,.34f,.07f),light,2,new Vector3(0,0,28));
                Tail(root.transform,new Vector3(0,.63f,.60f),light,accent);
            }
            else if(id=="BRUM")
            {
                Part(root.transform,"Shoulder_L",bodyMesh,new Vector3(-.55f,.75f,.02f),new Vector3(.31f,.40f,.31f),metal,0);
                Part(root.transform,"Shoulder_R",bodyMesh,new Vector3(.55f,.75f,.02f),new Vector3(.31f,.40f,.31f),metal,0);
                Part(root.transform,"StoneArmor_L",crystalMesh,new Vector3(-.43f,.82f,-.15f),new Vector3(.25f,.25f,.18f),light,2);
                Part(root.transform,"StoneArmor_R",crystalMesh,new Vector3(.43f,.82f,-.15f),new Vector3(.25f,.25f,.18f),light,2);
                Part(root.transform,"ForeheadPlate",crystalMesh,new Vector3(0,1.36f,-.25f),new Vector3(.40f,.13f,.10f),metal,2);
                Tail(root.transform,new Vector3(0,.48f,.62f),dark,metal);
            }
            else if(id=="FROST")
            {
                Part(root.transform,"IceHorn_L",hornMesh,new Vector3(-.24f,1.58f,.02f),new Vector3(.12f,.42f,.12f),light,2,new Vector3(0,0,-17),true);
                Part(root.transform,"IceHorn_R",hornMesh,new Vector3(.24f,1.58f,.02f),new Vector3(.12f,.42f,.12f),light,2,new Vector3(0,0,17),true);
                Part(root.transform,"IceSpine_1",hornMesh,new Vector3(0,.98f,.42f),new Vector3(.09f,.30f,.09f),light,2,new Vector3(35,0,0),true);
                Part(root.transform,"IceSpine_2",hornMesh,new Vector3(0,.94f,.68f),new Vector3(.07f,.23f,.07f),accent,2,new Vector3(35,0,0),true);
            }
            else if(id=="VOLT")
            {
                Part(root.transform,"BoltEar_L",hornMesh,new Vector3(-.30f,1.62f,.02f),new Vector3(.11f,.40f,.11f),light,2,new Vector3(0,0,-24),true);
                Part(root.transform,"BoltEar_R",hornMesh,new Vector3(.30f,1.62f,.02f),new Vector3(.11f,.40f,.11f),light,2,new Vector3(0,0,24),true);
                Tail(root.transform,new Vector3(0,.60f,.62f),dark,light);
                Part(root.transform,"LightningFin_L",hornMesh,new Vector3(-.48f,.82f,.02f),new Vector3(.10f,.35f,.10f),light,2,new Vector3(0,0,-50),true);
                Part(root.transform,"LightningFin_R",hornMesh,new Vector3(.48f,.82f,.02f),new Vector3(.10f,.35f,.10f),light,2,new Vector3(0,0,50),true);
            }

            if (boss)
            {
                Part(root.transform,"BossShoulder_L",bodyMesh,new Vector3(-.66f,.80f,.02f),new Vector3(.34f,.46f,.36f),metal,0);
                Part(root.transform,"BossShoulder_R",bodyMesh,new Vector3(.66f,.80f,.02f),new Vector3(.34f,.46f,.36f),metal,0);
                Part(root.transform,"BossCrown_L",hornMesh,new Vector3(-.30f,1.78f,.02f),new Vector3(.14f,.44f,.14f),accent,2,new Vector3(0,0,-22),true);
                Part(root.transform,"BossCrown_C",hornMesh,new Vector3(0,1.90f,.02f),new Vector3(.16f,.53f,.16f),light,2,Vector3.zero,true);
                Part(root.transform,"BossCrown_R",hornMesh,new Vector3(.30f,1.78f,.02f),new Vector3(.14f,.44f,.14f),accent,2,new Vector3(0,0,22),true);
                Part(root.transform,"BossCore",crystalMesh,new Vector3(0,.55f,-.67f),new Vector3(.27f,.27f,.14f),glow,2,Vector3.zero,true);
            }
            // Face opposing teams toward one another across the battlefield.
            root.transform.localScale = Vector3.one * (boss ? 1.72f : 1.52f);
            // Creature faces along local -Z; the ally line is near the camera (-Z),
            // while enemies face back toward the allies (+Z).
            root.transform.localRotation = Quaternion.Euler(0, enemy ? 180f : 0f, 0f);
            root.AddComponent<GuardianProceduralAnimator>().Initialize(id);
            return root;
        }

        private static void Limb(Transform root,string name,Vector3 position,Vector3 scale,Color color)
        {
            var pivot=new GameObject(name).transform;
            pivot.SetParent(root,false); pivot.localPosition=position;
            Part(pivot,"Mesh",bodyMesh,new Vector3(0,-.16f,0),scale,color,0);
            Part(pivot,"Joint",crystalMesh,new Vector3(0,-.31f,0),scale*.55f,Color.Lerp(color,Color.white,.12f),2);
        }

        private static void Tail(Transform root,Vector3 position,Color a,Color b)
        {
            var pivot=new GameObject("Tail_Rig").transform;
            pivot.SetParent(root,false); pivot.localPosition=position;
            Part(pivot,"Tail_Base",bodyMesh,new Vector3(0,0,.12f),new Vector3(.20f,.19f,.28f),a,0);
            Part(pivot,"Tail_Tip",hornMesh,new Vector3(0,.12f,.38f),new Vector3(.15f,.27f,.15f),b,2,new Vector3(35,0,0),true);
        }

        private static GameObject Part(Transform parent,string name,Mesh mesh,Vector3 position,Vector3 scale,Color color,int materialType,Vector3 rotation=default(Vector3),bool emissive=false)
        {
            var go=new GameObject(name);
            go.transform.SetParent(parent,false); go.transform.localPosition=position;
            go.transform.localScale=scale; go.transform.localRotation=Quaternion.Euler(rotation);
            var filter=go.AddComponent<MeshFilter>(); filter.sharedMesh=mesh;
            var renderer=go.AddComponent<MeshRenderer>();
            if(sharedMaterial==null) sharedMaterial=Resources.Load<Material>("GLIKA_RuntimeLit");
            if(sharedMaterial==null)
                Debug.LogError("[GLIKA] GLIKA_RuntimeLit is missing. Run the GLIKA Android material preflight.");
            else renderer.sharedMaterial=sharedMaterial;
            PropertyBlock.Clear();
            PropertyBlock.SetColor("_BaseColor",color);
            PropertyBlock.SetColor("_Color",color);
            PropertyBlock.SetFloat("_Metallic",materialType==2?.28f:.10f);
            PropertyBlock.SetFloat("_Smoothness",materialType==2?.72f:.40f);
            if(emissive) PropertyBlock.SetColor("_EmissionColor",color*1.25f);
            renderer.SetPropertyBlock(PropertyBlock);
            renderer.shadowCastingMode=ShadowCastingMode.On; renderer.receiveShadows=true;
            return go;
        }

        private static Color ElementGlow(string id)
        {
            switch(id)
            {
                case "IGNIS": return new Color(1f,.30f,.055f);
                case "SHIP": return new Color(.20f,1f,.40f);
                case "BRUM": return new Color(1f,.68f,.22f);
                case "FROST": return new Color(.25f,.84f,1f);
                case "VOLT": return new Color(1f,.90f,.12f);
                default: return new Color(.48f,.78f,1f);
            }
        }

        private static void EnsureMeshes()
        {
            if(bodyMesh!=null) return;
            bodyMesh=BuildEllipsoid(12,8);
            crystalMesh=BuildEllipsoid(6,4);
            hornMesh=BuildCone(8);
        }

        private static Mesh BuildEllipsoid(int longitude,int latitude)
        {
            var vertices=new Vector3[(latitude+1)*(longitude+1)];
            var normals=new Vector3[vertices.Length];
            var uv=new Vector2[vertices.Length];
            int k=0;
            for(int y=0;y<=latitude;y++)
            {
                float v=y/(float)latitude, phi=Mathf.PI*v;
                for(int x=0;x<=longitude;x++)
                {
                    float u=x/(float)longitude, theta=2*Mathf.PI*u;
                    var n=new Vector3(Mathf.Sin(phi)*Mathf.Cos(theta),Mathf.Cos(phi),Mathf.Sin(phi)*Mathf.Sin(theta));
                    vertices[k]=n*.5f; normals[k]=n; uv[k]=new Vector2(u,v); k++;
                }
            }
            var triangles=new int[latitude*longitude*6]; k=0;
            for(int y=0;y<latitude;y++) for(int x=0;x<longitude;x++)
            {
                int a=y*(longitude+1)+x,b=a+longitude+1;
                triangles[k++]=a;triangles[k++]=a+1;triangles[k++]=b;
                triangles[k++]=a+1;triangles[k++]=b+1;triangles[k++]=b;
            }
            var mesh=new Mesh{name="GLIKA_LowPoly_Ellipsoid"};
            mesh.vertices=vertices;
            // Explicitly assign the outward vertex normals. Lit URP materials need these;
            // relying on uninitialized/default normals makes procedural guardians appear dark or absent.
            mesh.normals=normals;
            mesh.uv=uv;
            mesh.triangles=triangles;
            mesh.RecalculateBounds();
            if (mesh.normals == null || mesh.normals.Length != mesh.vertexCount)
                Debug.LogError("[GLIKA] Procedural ellipsoid has invalid normals: " + mesh.name);
            return mesh;
        }

        private static Mesh BuildCone(int segments)
        {
            var vertices=new Vector3[segments+2]; vertices[0]=new Vector3(0,.5f,0); vertices[1]=new Vector3(0,-.5f,0);
            for(int i=0;i<segments;i++)
            { float a=2*Mathf.PI*i/segments; vertices[i+2]=new Vector3(Mathf.Cos(a)*.5f,-.5f,Mathf.Sin(a)*.5f); }
            var triangles=new int[segments*6];int t=0;
            for(int i=0;i<segments;i++)
            { int a=i+2,b=(i+1)%segments+2; triangles[t++]=0;triangles[t++]=b;triangles[t++]=a;triangles[t++]=1;triangles[t++]=a;triangles[t++]=b; }
            var mesh=new Mesh{name="GLIKA_LowPoly_Crystal"};
            mesh.vertices=vertices;mesh.triangles=triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
            return mesh;
        }
    }
}'''

rig = r'''using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>Lightweight procedural creature rig for idle, locomotion, attack, hit, cast and summon.</summary>
    public sealed class GuardianProceduralAnimator : MonoBehaviour
    {
        private Transform head, armL, armR, leg0, leg1, leg2, leg3, tail, art;
        private SpriteRenderer artView;
        private string creatureId;
        private float phase, attack, hit, cast, summon;
        private Vector3 summonStartScale;
        private Quaternion baseRotation;
        private bool summoned;

        public void Initialize(string id)
        {
            creatureId=id;
            baseRotation=transform.localRotation;
            head=transform.Find("Head"); armL=transform.Find("Arm_L"); armR=transform.Find("Arm_R");
            leg0=transform.Find("Leg_0"); leg1=transform.Find("Leg_1");
            leg2=transform.Find("Leg_2"); leg3=transform.Find("Leg_3");
            tail=transform.Find("Tail_Rig");
            art=transform.Find("Art");
            artView=art!=null?art.GetComponent<SpriteRenderer>():null;
            phase=Random.Range(0f,Mathf.PI*2f);
            summonStartScale=transform.localScale;
            transform.localScale=summonStartScale*.02f;
            summon=1f; summoned=true;
        }

        public void TriggerAttack(){ attack=1f; }
        public void TriggerHit(){ hit=1f; }
        public void TriggerCast(){ cast=1f; }
        public void TriggerSummon(){ summon=1f; summoned=true; }

        private void Update()
        {
            float t=Time.time*2.15f+phase;
            float walk=Mathf.Clamp01(attack*1.8f+cast*.4f);
            float gait=Mathf.Sin(t)*(.10f+walk*.90f);
            if(head!=null) head.localRotation=Quaternion.Euler(Mathf.Sin(t*.48f)*2.5f,Mathf.Sin(t*.35f)*4f,Mathf.Sin(t*.7f)*1.5f);
            Rotate(armL,new Vector3(-gait*38f,0,-8f));
            Rotate(armR,new Vector3(gait*38f,0,8f));
            Rotate(leg0,new Vector3(gait*32f,0,0)); Rotate(leg3,new Vector3(gait*32f,0,0));
            Rotate(leg1,new Vector3(-gait*32f,0,0)); Rotate(leg2,new Vector3(-gait*32f,0,0));
            if(tail!=null) tail.localRotation=Quaternion.Euler(Mathf.Sin(t*.7f)*8f,Mathf.Sin(t*.5f)*9f,Mathf.Sin(t)*5f);
            if(art!=null)
            {
                float bob=Mathf.Sin(t)*(.028f+walk*.02f);
                float lean=attack*.11f+cast*.04f;
                art.localPosition=new Vector3(lean,.62f+bob+cast*.05f,0f);
                float squash=1f+Mathf.Sin(t)*.018f-hit*.10f+attack*.05f;
                art.localScale=new Vector3(1f/Mathf.Max(.82f,squash),squash,1f);
                if(artView!=null)
                    artView.color=hit>0f?Color.Lerp(Color.white,new Color(1f,.55f,.42f),hit):Color.white;
            }
            if(attack>0f) attack=Mathf.MoveTowards(attack,0f,Time.deltaTime*2.8f);
            if(hit>0f)
            {
                hit=Mathf.MoveTowards(hit,0f,Time.deltaTime*5f);
                transform.localRotation=baseRotation*Quaternion.Euler(0,0,Mathf.Sin(Time.time*85f)*hit*9f);
            }
            else transform.localRotation=Quaternion.Slerp(transform.localRotation,baseRotation,Time.deltaTime*8f);
            if(cast>0f) cast=Mathf.MoveTowards(cast,0f,Time.deltaTime*1.7f);
            if(summoned)
            {
                summon=Mathf.MoveTowards(summon,0f,Time.deltaTime*2.2f);
                float p=1f-summon;
                float eased=1f-Mathf.Pow(1f-p,3f);
                transform.localScale=Vector3.Lerp(Vector3.one*.02f,summonStartScale,eased);
                if(summon<=0f){summoned=false;transform.localScale=summonStartScale;}
            }
            else if(transform.localScale==Vector3.zero) transform.localScale=summonStartScale;
        }

        private static void Rotate(Transform target,Vector3 euler)
        { if(target!=null) target.localRotation=Quaternion.Euler(euler); }
    }
}'''

if not FACTORY.exists() or not BATTLE.exists():
    raise SystemExit("Required Unity scripts are missing from disposable workspace; no files changed.")
FACTORY.write_text(factory,encoding="utf-8")
RIG.write_text(rig,encoding="utf-8")
battle=BATTLE.read_text(encoding="utf-8")
needle = "            Vector3 start = attacker.localPosition;"
injected = """            var attackerRig = attacker.GetComponent<GuardianProceduralAnimator>();
            if (attackerRig != null) attackerRig.TriggerAttack();
            var targetRig = target.GetComponent<GuardianProceduralAnimator>();
            if (targetRig != null) targetRig.TriggerHit();
"""
if battle.count(needle) != 1:
    raise SystemExit("Expected one AnimateStrike start-position line; refusing ambiguous rig hookup.")
battle = battle.replace(needle, injected + needle, 1)
BATTLE.write_text(battle,encoding="utf-8")
print("Installed low-poly mesh creature factory, articulated procedural rig, and battle attack/hit animation hooks.")
