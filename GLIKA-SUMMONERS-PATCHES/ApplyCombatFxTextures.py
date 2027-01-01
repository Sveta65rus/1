#!/usr/bin/env python3
"""Wire the existing FxArt textures into combat feedback in the disposable Unity copy."""
import shutil
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
BATTLE = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"


def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"CombatFx: expected one anchor for {label}, found {count}")
    return source.replace(old, new, 1)


if not BATTLE.is_file():
    raise SystemExit(f"CombatFx: missing runtime file: {BATTLE}")

FX = Path("GLIKA-SUMMONERS-PATCHES/FxArt")
required_textures = {"burst.png", "bolt.png", "glow.png", "leaf.png", "ring.png", "shield.png", "slash.png", "spark.png"}
missing = sorted(name for name in required_textures if not (FX / name).is_file())
if missing:
    raise SystemExit("CombatFx: missing required textures: " + ", ".join(missing))

# Resources.Load<Texture2D>("FxArt/<name>") requires these files inside the Unity Resources tree.
UNITY_FX = ROOT / "Assets/_Project/Resources/FxArt"
UNITY_FX.mkdir(parents=True, exist_ok=True)
for filename in sorted(required_textures):
    shutil.copyfile(FX / filename, UNITY_FX / filename)

text = BATTLE.read_text(encoding="utf-8")

# Use imported transparent PNG textures as billboard sprites. No runtime shader creation,
# no material allocation, and no collider/physics objects are needed.
helper_anchor = "        private void SpawnImpact(Vector3 position, Color color)\n"
helper = r'''        private void SpawnTextureFx(Vector3 position, string textureName, Color tint, float size, float duration, int sortingOrder = 20)
        {
            var texture = Resources.Load<Texture2D>("FxArt/" + textureName);
            if (texture == null)
            {
                Debug.LogWarning("[GLIKA] Missing combat FX texture: FxArt/" + textureName);
                return;
            }
            var go = new GameObject("GLIKA FX " + textureName);
            go.transform.position = position;
            if (Camera.main != null)
                go.transform.rotation = Camera.main.transform.rotation;
            var spriteRenderer = go.AddComponent<SpriteRenderer>();
            spriteRenderer.sprite = GetCombatFxSprite(texture);
            var spriteMaterial = Resources.Load<Material>("GLIKA_Sprite");
            if (spriteMaterial != null) spriteRenderer.sharedMaterial = spriteMaterial;
            spriteRenderer.sortingOrder = sortingOrder;
            spriteRenderer.color = new Color(tint.r, tint.g, tint.b, 0f);
            go.transform.localScale = Vector3.one * size;
            StartCoroutine(AnimateTextureFx(go.transform, spriteRenderer, duration, tint, size));
        }

        private static readonly Dictionary<Texture2D, Sprite> CombatFxSprites = new Dictionary<Texture2D, Sprite>();

        private static Sprite GetCombatFxSprite(Texture2D texture)
        {
            if (texture == null) return null;
            if (CombatFxSprites.TryGetValue(texture, out var cached) && cached != null) return cached;
            var sprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height),
                new Vector2(.5f, .5f), 256f);
            CombatFxSprites[texture] = sprite;
            return sprite;
        }

        private IEnumerator AnimateTextureFx(Transform fx, SpriteRenderer renderer, float duration, Color tint, float baseSize)
        {
            float elapsed = 0f;
            float safeDuration = Mathf.Max(.08f, duration);
            float rotation = UnityEngine.Random.Range(-85f, 85f);
            while (elapsed < safeDuration && fx != null && renderer != null)
            {
                elapsed += Time.unscaledDeltaTime;
                float t = Mathf.Clamp01(elapsed / safeDuration);
                float fadeIn = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(t / .16f));
                float fadeOut = 1f - Mathf.SmoothStep(.58f, 1f, t);
                float alpha = Mathf.Clamp01(fadeIn * fadeOut);
                renderer.color = new Color(tint.r, tint.g, tint.b, alpha);
                float expansion = Mathf.Lerp(.72f, 1.18f, t);
                float pulse = 1f + Mathf.Sin(t * Mathf.PI * 3f) * .055f;
                fx.localScale = Vector3.one * (baseSize * expansion * pulse);
                fx.Rotate(0f, 0f, rotation * Time.unscaledDeltaTime, Space.Self);
                yield return null;
            }
            if (renderer != null) renderer.color = new Color(tint.r, tint.g, tint.b, 0f);
            if (fx != null) Destroy(fx.gameObject);
        }

        private void SpawnHealingFx(Vector3 position)
        {
            SpawnTextureFx(position + Vector3.up * .72f, "glow", new Color(.32f, 1f, .55f), 1.9f, .62f, 24);
            SpawnTextureFx(position + Vector3.up * .78f, "leaf", new Color(.58f, 1f, .62f), 1.25f, .72f, 25);
        }

        private void SpawnShieldFx(Vector3 position)
        {
            SpawnTextureFx(position + Vector3.up * .78f, "shield", new Color(.35f, .78f, 1f), 1.85f, .72f, 24);
            SpawnTextureFx(position + Vector3.up * .82f, "ring", new Color(.48f, .86f, 1f), 2.15f, .58f, 23);
        }

        private void SpawnDamageFx(Vector3 position, Color color, bool shieldAbsorbed, bool elementalAdvantage)
        {
            SpawnTextureFx(position + Vector3.up * .82f, "burst", color, 1.55f, .34f, 25);
            SpawnTextureFx(position + Vector3.up * .82f, "slash", Color.Lerp(color, Color.white, .35f), 1.25f, .28f, 26);
            if (shieldAbsorbed)
                SpawnTextureFx(position + Vector3.up * .82f, "shield", new Color(.4f, .78f, 1f), 1.55f, .48f, 27);
            // The current combat rules have elemental advantage, but no separate critical-hit
            // roll. Give advantageous hits a brighter accent without inventing crit damage.
            if (elementalAdvantage)
            {
                SpawnTextureFx(position + Vector3.up * .84f, "spark", Color.white, 1.35f, .24f, 28);
                SpawnTextureFx(position + Vector3.up * .86f, "bolt", new Color(1f, .9f, .48f), 1.1f, .22f, 29);
            }
        }

'''
if helper_anchor not in text:
    raise SystemExit("CombatFx: SpawnImpact anchor not found")
if "private void SpawnTextureFx(" not in text:
    text = text.replace(helper_anchor, helper + helper_anchor, 1)

# Existing general impact feedback becomes a short two-layer textured hit flash.
text = replace_once(text,
'''        private void SpawnImpact(Vector3 position, Color color)
        {
            StartCoroutine(AnimateImpact(position + Vector3.up * .8f, color));
        }
''',
'''        private void SpawnImpact(Vector3 position, Color color)
        {
            SpawnTextureFx(position + Vector3.up * .8f, "glow", color, 1.35f, .34f, 20);
            SpawnTextureFx(position + Vector3.up * .82f, "ring", color, 1.7f, .42f, 21);
        }
''', "textured generic impact")

# Healing and shield effects are distinct and use the matching supplied textures.
text = replace_once(text,
'''                        SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + restored + " HP", new Color(.3f,1f,.48f));
                        SpawnImpact(visual.transform.position, new Color(.2f,1f,.48f));
''',
'''                        SpawnRecoveryNumber(visual.transform.position + Vector3.up * 1.8f, "+" + restored + " HP", new Color(.3f,1f,.48f));
                        SpawnHealingFx(visual.transform.position);
''', "healing effect")

text = replace_once(text,
'''                        SpawnRecoveryNumber(shieldVisual.transform.position + Vector3.up * 1.8f, "+" + gained + " SHIELD", new Color(1f,.78f,.28f));
                        SpawnImpact(shieldVisual.transform.position, new Color(1f,.72f,.24f));
''',
'''                        SpawnRecoveryNumber(shieldVisual.transform.position + Vector3.up * 1.8f, "+" + gained + " SHIELD", new Color(1f,.78f,.28f));
                        SpawnShieldFx(shieldVisual.transform.position);
''', "shield grant effect")

# Damage gets a layered hit, plus a visible shield response when any damage is absorbed.
damage_anchor = '''            int hpDamage=damage-absorbed;target.Hp=Mathf.Max(0,target.Hp-hpDamage);
            if (visuals.TryGetValue(target, out var damagedVisual))
                SpawnDamageNumber(damagedVisual.transform.position + Vector3.up * 1.8f, hpDamage, absorbed);
'''
damage_new = '''            int hpDamage=damage-absorbed;target.Hp=Mathf.Max(0,target.Hp-hpDamage);
            if (visuals.TryGetValue(target, out var damagedVisual))
            {
                SpawnDamageNumber(damagedVisual.transform.position + Vector3.up * 1.8f, hpDamage, absorbed);
                SpawnDamageFx(damagedVisual.transform.position, ElementColor(source.Element), absorbed > 0, multiplier > 1f);
            }
'''
damage_count = text.count(damage_anchor)
if damage_count < 1:
    raise SystemExit("CombatFx: damage effect anchor not found")
text = text.replace(damage_anchor, damage_new)
print(f"CombatFx: wired {damage_count} damage-resolution path(s).")

BATTLE.write_text(text, encoding="utf-8")
print("Installed texture-driven impact, damage, healing, shield and elemental-advantage FX.")
print("NOTE: no independent critical-hit mechanic exists in the current BattlePrototype; critical-only FX is not falsely triggered.")
