using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>
    /// Builds readable, lightweight 2.5D guardian silhouettes from primitives.
    /// These are temporary in-engine models; production meshes and animation can replace them later.
    /// </summary>
    public static class GuardianVisualFactory
    {
        public static GameObject Create(string id, Color accent, bool enemy, Transform parent, bool boss = false)
        {
            var root = new GameObject(id + (enemy ? "_Enemy" : "_Ally"));
            root.transform.SetParent(parent, false);
            var dark = new Color(accent.r * .42f, accent.g * .42f, accent.b * .48f);
            var light = Color.Lerp(accent, Color.white, .42f);

            Part(root.transform, PrimitiveType.Sphere, "Torso", new Vector3(0, .48f, 0), new Vector3(.82f, .72f, .58f), accent);
            Part(root.transform, PrimitiveType.Sphere, "Chest", new Vector3(0, .45f, -.34f), new Vector3(.5f, .48f, .2f), light);
            Part(root.transform, PrimitiveType.Sphere, "Head", new Vector3(0, 1.02f, -.12f), new Vector3(.58f, .55f, .52f), accent);
            Part(root.transform, PrimitiveType.Sphere, "Muzzle", new Vector3(0, .88f, -.55f), new Vector3(.3f, .2f, .18f), light);
            Part(root.transform, PrimitiveType.Sphere, "Nose", new Vector3(0, .94f, -.69f), new Vector3(.12f, .08f, .07f), dark);

            // Ears and eyes give each unit a recognisable creature face at mobile scale.
            float ear = id == "BRUM" ? .19f : .14f;
            Part(root.transform, PrimitiveType.Sphere, "Ear_L", new Vector3(-.34f, 1.43f, -.08f), new Vector3(ear, id == "BRUM" ? .19f : .28f, .13f), dark);
            Part(root.transform, PrimitiveType.Sphere, "Ear_R", new Vector3(.34f, 1.43f, -.08f), new Vector3(ear, id == "BRUM" ? .19f : .28f, .13f), dark);
            Part(root.transform, PrimitiveType.Sphere, "Eye_L", new Vector3(-.2f, 1.1f, -.55f), new Vector3(.075f, .09f, .045f), Color.white);
            Part(root.transform, PrimitiveType.Sphere, "Eye_R", new Vector3(.2f, 1.1f, -.55f), new Vector3(.075f, .09f, .045f), Color.white);
            Part(root.transform, PrimitiveType.Sphere, "Pupil_L", new Vector3(-.2f, 1.1f, -.592f), new Vector3(.035f, .055f, .025f), Color.black);
            Part(root.transform, PrimitiveType.Sphere, "Pupil_R", new Vector3(.2f, 1.1f, -.592f), new Vector3(.035f, .055f, .025f), Color.black);

            for (int i = 0; i < 4; i++)
            {
                float x = i < 2 ? -.29f : .29f;
                float z = i % 2 == 0 ? -.22f : .28f;
                Part(root.transform, PrimitiveType.Capsule, "Leg_" + i, new Vector3(x, .12f, z), new Vector3(.19f, .34f, .19f), dark);
            }

            // Signature silhouette accents.
            if (id == "IGNIS")
            {
                Part(root.transform, PrimitiveType.Sphere, "Mane", new Vector3(0, 1.0f, .12f), new Vector3(.78f, .7f, .42f), dark);
                for (int i = 0; i < 5; i++)
                    Part(root.transform, PrimitiveType.Cylinder, "FlameCrest_" + i, new Vector3((i - 2) * .19f, 1.63f + (i % 2) * .08f, .05f), new Vector3(.16f, .35f, .16f), light);
            }
            else if (id == "SHIP")
            {
                Part(root.transform, PrimitiveType.Sphere, "Leaf_Crown_L", new Vector3(-.28f, 1.68f, .02f), new Vector3(.16f, .34f, .08f), light, new Vector3(0, 0, -28));
                Part(root.transform, PrimitiveType.Sphere, "Leaf_Crown_R", new Vector3(.28f, 1.68f, .02f), new Vector3(.16f, .34f, .08f), light, new Vector3(0, 0, 28));
                Part(root.transform, PrimitiveType.Sphere, "TailBud", new Vector3(0, .68f, .55f), new Vector3(.25f, .24f, .32f), light);
            }
            else if (id == "BRUM")
            {
                Part(root.transform, PrimitiveType.Sphere, "Shoulder_L", new Vector3(-.55f, .72f, .05f), new Vector3(.32f, .42f, .34f), dark);
                Part(root.transform, PrimitiveType.Sphere, "Shoulder_R", new Vector3(.55f, .72f, .05f), new Vector3(.32f, .42f, .34f), dark);
            }
            else if (id == "FROST")
            {
                Part(root.transform, PrimitiveType.Cylinder, "IceHorn_L", new Vector3(-.25f, 1.62f, .02f), new Vector3(.12f, .42f, .12f), light, new Vector3(0, 0, -18));
                Part(root.transform, PrimitiveType.Cylinder, "IceHorn_R", new Vector3(.25f, 1.62f, .02f), new Vector3(.12f, .42f, .12f), light, new Vector3(0, 0, 18));
            }
            else if (id == "VOLT")
            {
                Part(root.transform, PrimitiveType.Cylinder, "BoltEar_L", new Vector3(-.3f, 1.68f, .02f), new Vector3(.12f, .42f, .12f), light, new Vector3(0, 0, -24));
                Part(root.transform, PrimitiveType.Cylinder, "BoltEar_R", new Vector3(.3f, 1.68f, .02f), new Vector3(.12f, .42f, .12f), light, new Vector3(0, 0, 24));
            }

            if (boss)
            {
                Color bossMetal = new Color(.16f,.12f,.2f);
                Part(root.transform, PrimitiveType.Sphere, "BossShoulder_L", new Vector3(-.66f,.78f,.02f), new Vector3(.32f,.48f,.38f), bossMetal);
                Part(root.transform, PrimitiveType.Sphere, "BossShoulder_R", new Vector3(.66f,.78f,.02f), new Vector3(.32f,.48f,.38f), bossMetal);
                Part(root.transform, PrimitiveType.Cylinder, "BossCrown_L", new Vector3(-.3f,1.82f,.02f), new Vector3(.14f,.48f,.14f), accent, new Vector3(0,0,-22));
                Part(root.transform, PrimitiveType.Cylinder, "BossCrown_C", new Vector3(0,1.96f,.02f), new Vector3(.16f,.58f,.16f), light);
                Part(root.transform, PrimitiveType.Cylinder, "BossCrown_R", new Vector3(.3f,1.82f,.02f), new Vector3(.14f,.48f,.14f), accent, new Vector3(0,0,22));
                Part(root.transform, PrimitiveType.Sphere, "BossCore", new Vector3(0,.55f,-.67f), new Vector3(.28f,.28f,.14f), light);
            }

            // Elemental eyes and a brighter chest core improve readability at phone scale.
            Color eyeGlow = id == "IGNIS" ? new Color(1f,.32f,.08f) :
                id == "SHIP" ? new Color(.22f,1f,.42f) :
                id == "BRUM" ? new Color(1f,.72f,.28f) :
                id == "FROST" ? new Color(.28f,.88f,1f) : new Color(1f,.92f,.18f);
            Part(root.transform, PrimitiveType.Sphere, "EyeGlow_L", new Vector3(-.2f, 1.1f, -.625f), new Vector3(.025f,.035f,.018f), eyeGlow);
            Part(root.transform, PrimitiveType.Sphere, "EyeGlow_R", new Vector3(.2f, 1.1f, -.625f), new Vector3(.025f,.035f,.018f), eyeGlow);
            Part(root.transform, PrimitiveType.Sphere, "ElementCore", new Vector3(0, .55f, -.54f), new Vector3(.2f, .2f, .12f), light);

            // Distinct body silhouettes and rear ornaments for every guardian.
            if (id == "IGNIS")
            {
                Part(root.transform, PrimitiveType.Sphere, "FlameTail_Base", new Vector3(0,.62f,.62f), new Vector3(.22f,.2f,.34f), dark);
                Part(root.transform, PrimitiveType.Sphere, "FlameTail_Mid", new Vector3(0,.88f,.88f), new Vector3(.18f,.3f,.2f), accent);
                Part(root.transform, PrimitiveType.Sphere, "FlameTail_Tip", new Vector3(0,1.15f,1.02f), new Vector3(.11f,.22f,.12f), light);
                Part(root.transform, PrimitiveType.Sphere, "FlameShoulder_L", new Vector3(-.48f,.94f,.02f), new Vector3(.24f,.32f,.28f), light);
                Part(root.transform, PrimitiveType.Sphere, "FlameShoulder_R", new Vector3(.48f,.94f,.02f), new Vector3(.24f,.32f,.28f), light);
            }
            else if (id == "SHIP")
            {
                Part(root.transform, PrimitiveType.Cylinder, "VineTail", new Vector3(0,.48f,.78f), new Vector3(.09f,.48f,.09f), dark, new Vector3(70,0,0));
                Part(root.transform, PrimitiveType.Sphere, "TailLeaf_L", new Vector3(-.18f,.75f,1.02f), new Vector3(.2f,.09f,.32f), light, new Vector3(0,0,-35));
                Part(root.transform, PrimitiveType.Sphere, "TailLeaf_R", new Vector3(.18f,.75f,1.02f), new Vector3(.2f,.09f,.32f), accent, new Vector3(0,0,35));
                Part(root.transform, PrimitiveType.Sphere, "ShoulderLeaf_L", new Vector3(-.48f,.88f,.02f), new Vector3(.22f,.1f,.34f), light, new Vector3(0,0,-35));
                Part(root.transform, PrimitiveType.Sphere, "ShoulderLeaf_R", new Vector3(.48f,.88f,.02f), new Vector3(.22f,.1f,.34f), light, new Vector3(0,0,35));
            }
            else if (id == "BRUM")
            {
                Part(root.transform, PrimitiveType.Cube, "StoneArmor_L", new Vector3(-.43f,.78f,-.12f), new Vector3(.28f,.28f,.22f), light);
                Part(root.transform, PrimitiveType.Cube, "StoneArmor_R", new Vector3(.43f,.78f,-.12f), new Vector3(.28f,.28f,.22f), light);
                Part(root.transform, PrimitiveType.Sphere, "StoneTail", new Vector3(0,.52f,.78f), new Vector3(.32f,.3f,.32f), dark);
                Part(root.transform, PrimitiveType.Cube, "ForeheadPlate", new Vector3(0,1.36f,-.27f), new Vector3(.42f,.16f,.12f), light);
            }
            else if (id == "FROST")
            {
                Part(root.transform, PrimitiveType.Sphere, "FrostMane_L", new Vector3(-.48f,.96f,.02f), new Vector3(.22f,.32f,.25f), light);
                Part(root.transform, PrimitiveType.Sphere, "FrostMane_R", new Vector3(.48f,.96f,.02f), new Vector3(.22f,.32f,.25f), light);
                Part(root.transform, PrimitiveType.Cylinder, "IceSpine_1", new Vector3(0,.98f,.48f), new Vector3(.09f,.34f,.09f), light, new Vector3(35,0,0));
                Part(root.transform, PrimitiveType.Cylinder, "IceSpine_2", new Vector3(0,.98f,.76f), new Vector3(.07f,.27f,.07f), accent, new Vector3(35,0,0));
            }
            else if (id == "VOLT")
            {
                Part(root.transform, PrimitiveType.Cylinder, "LightningFin_L", new Vector3(-.48f,.82f,.02f), new Vector3(.12f,.4f,.12f), light, new Vector3(0,0,-55));
                Part(root.transform, PrimitiveType.Cylinder, "LightningFin_R", new Vector3(.48f,.82f,.02f), new Vector3(.12f,.4f,.12f), light, new Vector3(0,0,55));
                Part(root.transform, PrimitiveType.Sphere, "EnergyTail_Base", new Vector3(0,.56f,.68f), new Vector3(.16f,.16f,.3f), dark);
                Part(root.transform, PrimitiveType.Cylinder, "EnergyTail_Tip", new Vector3(0,.84f,.92f), new Vector3(.1f,.3f,.1f), light, new Vector3(55,0,0));
            }
            if (enemy) root.transform.localRotation = Quaternion.Euler(0, 180, 0);
            return root;
        }

        private static GameObject Part(Transform parent, PrimitiveType type, string name, Vector3 position,
            Vector3 scale, Color color, Vector3? rotation = null)
        {
            var part = GameObject.CreatePrimitive(type);
            part.name = name;
            part.transform.SetParent(parent, false);
            part.transform.localPosition = position;
            part.transform.localScale = scale;
            if (rotation.HasValue) part.transform.localRotation = Quaternion.Euler(rotation.Value);
            var collider = part.GetComponent<Collider>();
            if (collider != null) Object.Destroy(collider);
            var renderer = part.GetComponent<Renderer>();
            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard") ?? Shader.Find("Unlit/Color");
            if (renderer != null && shader != null)
            {
                var material = new Material(shader);
                material.color = color;
                if (material.HasProperty("_Metallic"))
                    material.SetFloat("_Metallic", name.Contains("Armor") || name.Contains("Crown") ? .38f : .12f);
                if (material.HasProperty("_Smoothness"))
                    material.SetFloat("_Smoothness", name.Contains("Crystal") || name.Contains("Core") || name.Contains("Glow") ? .82f : .48f);
                bool emissive = name.Contains("Glow") || name.Contains("Core") ||
                    name.Contains("Crystal") || name.Contains("Flame") || name.Contains("Bolt") ||
                    name.Contains("Spine") || name.Contains("Beacon") || name.Contains("Rune");
                if (emissive && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor", color * (name.Contains("Glow") || name.Contains("Core") ? 1.35f : .42f));
                }
                renderer.material = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows = true;
            }
            return part;
        }
    }
}