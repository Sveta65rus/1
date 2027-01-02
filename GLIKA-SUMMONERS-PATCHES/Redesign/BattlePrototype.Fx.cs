using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>Hit and skill effects: elemental glows, flashes, slashes and sparks.</summary>
    public sealed partial class BattlePrototype
    {
        private static Sprite markerGlowSprite;
        private static readonly Color FxWhite = new Color(1f, 1f, 1f, .95f);

        private static Color Core(Color color)
        {
            return Color.Lerp(color.a > 0f ? color : Color.white, Color.white, .42f);
        }

        private static Color Soft(Color color, float alpha = .82f)
        {
            var tint = color.a > 0f ? color : new Color(.78f, .78f, .78f, 1f);
            return new Color(tint.r, tint.g, tint.b, alpha);
        }

        // the middle of a fighter's picture, pulled towards the camera so that the effect is drawn over it
        private static Vector3 Front(Vector3 position, float height = 1.3f)
        {
            var point = position + Vector3.up * height;
            var camera = Camera.main;
            if (camera != null) point += (camera.transform.position - point).normalized * 1.4f;
            return point;
        }

        private static Vector3 Around(float radius)
        {
            var camera = Camera.main;
            float angle = Random.Range(0f, Mathf.PI * 2f);
            var right = camera != null ? camera.transform.right : Vector3.right;
            var up = camera != null ? camera.transform.up : Vector3.up;
            return (right * Mathf.Cos(angle) + up * Mathf.Sin(angle)) * radius;
        }

        private static void Burst(Vector3 centre, Color color, float size, float delay)
        {
            var core = Core(color);
            var soft = Soft(color);
            GlikaFx.Play("glow", centre, centre, core, size * .55f, size * 2.1f, .5f, delay, order: 48);
            GlikaFx.Play("burst", centre, centre, soft, size * .7f, size * 1.7f, .34f, delay, Random.Range(0f, 360f), 90f);
            GlikaFx.Play("burst", centre, centre, FxWhite, size * .35f, size * .9f, .22f, delay, Random.Range(0f, 360f), order: 52);
            GlikaFx.Play("ring", centre, centre, Soft(color, .85f), size * .25f, size * 2.2f, .42f, delay);
            for (int i = 0; i < 18; i++)
            {
                var way = Around(Random.Range(.7f, 1.15f) * size);
                GlikaFx.Play("spark", centre, centre + way + Vector3.down * .3f, i % 2 == 0 ? core : soft,
                    Random.Range(.5f, .95f), .12f, Random.Range(.4f, .7f), delay, order: 53);
            }
        }

        private IEnumerator ShakeCamera(float duration, float strength)
        {
            var camera = Camera.main;
            if (camera == null) yield break;
            Vector3 origin = camera.transform.position;
            float elapsed = 0f;
            while (elapsed < duration && camera != null)
            {
                elapsed += Time.deltaTime;
                float fade = 1f - Mathf.Clamp01(elapsed / duration);
                camera.transform.position = origin + (Vector3)(Random.insideUnitCircle * strength * fade);
                yield return null;
            }
            if (camera != null) camera.transform.position = origin;
        }

        // a soft ring lying on the floor under the chosen fighter
        private static void MarkerGlow(Transform marker, bool ally)
        {
            if (markerGlowSprite == null)
            {
                var texture = Resources.Load<Texture2D>("Fx/ring");
                if (texture == null) return;
                markerGlowSprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height),
                    new Vector2(.5f, .5f), texture.width);
            }
            var go = new GameObject("Glow");
            go.transform.SetParent(marker, false);
            go.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            go.transform.localScale = new Vector3(1.9f, 1.9f, 1f);
            var view = go.AddComponent<SpriteRenderer>();
            view.sprite = markerGlowSprite;
            var material = Resources.Load<Material>("GLIKA_Sprite");
            if (material != null) view.sharedMaterial = material;
            view.color = ally ? new Color(.25f, 1f, .48f, .85f) : new Color(1f, .42f, .32f, .9f);
            view.sortingOrder = -10;
        }

        private IEnumerator AnimateImpact(Vector3 position, Color color)
        {
            var centre = Front(position, .5f);   // SpawnImpact already lifts the position by 0.8
            float angle = Random.Range(-60f, 60f);
            var core = Core(color);
            GlikaFx.Play("glow", centre, centre, core, 1.4f, 3.6f, .28f, order: 56);
            GlikaFx.Play("slash", centre, centre, core, 2.4f, 3.8f, .28f, 0f, angle, -180f, 54);
            GlikaFx.Play("slash", centre, centre, Soft(color), 1.8f, 3.1f, .22f, 0f, angle + 18f, -160f, 55);
            GlikaFx.Play("slash", centre + Around(.25f), centre + Around(.55f), Soft(color, .7f), 1.2f, 2.2f, .2f, .02f, angle - 24f, 90f, 53);
            Burst(centre, color, 3.1f, .05f);
            StartCoroutine(ShakeCamera(.2f, .16f));
            yield break;
        }

        private IEnumerator AnimateIgnisFlame(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var start = Front(attacker.position);
            var end = Front(target.position);
            var fire = new Color(1f, .38f, .08f, 1f);
            for (int i = 0; i < 18; i++)
            {
                float delay = i * .02f;
                var jitter = Around(Random.Range(0f, .4f));
                GlikaFx.Play("flame", start + jitter, end + jitter * .4f, i % 3 == 0 ? Core(fire) : fire,
                    .65f, 1.7f, .36f, delay, Random.Range(-20f, 20f));
            }
            Burst(end, fire, 3.2f, .4f);
            StartCoroutine(ShakeCamera(.22f, .14f));
            for (int i = 0; i < 14; i++)
            {
                var low = end + new Vector3(Random.Range(-.9f, .9f), Random.Range(-1f, -.3f), 0f);
                GlikaFx.Play("flame", low, low + Vector3.up * Random.Range(1.2f, 2.2f), fire, 1.2f, .45f, .7f, .44f + i * .02f);
            }
        }

        private IEnumerator AnimateFrostLock(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var end = Front(target.position);
            var ice = new Color(.35f, .86f, 1f, 1f);
            GlikaFx.Play("glow", end, end, Core(ice), 1.2f, 4f, 1.1f, .1f, order: 47);
            for (int i = 0; i < 14; i++)
            {
                float turn = i * 26f;
                var away = Quaternion.Euler(0f, 0f, turn) * Vector3.up;
                var camera = Camera.main;
                if (camera != null) away = camera.transform.TransformDirection(away);
                GlikaFx.Play("shard", end + away * 2.8f, end + away * .55f, i % 2 == 0 ? Core(ice) : ice,
                    1.25f, 1.05f, .44f, i * .014f, turn);
            }
            Burst(end, ice, 2.8f, .44f);
            StartCoroutine(ShakeCamera(.2f, .12f));
            for (int i = 0; i < 8; i++)
            {
                var foot = end + new Vector3((i - 3.5f) * .32f, -1.1f, 0f);
                GlikaFx.Play("shard", foot + Vector3.down * .5f, foot, ice, .55f, 1.3f, .85f, .5f, (3 - i) * 9f);
            }
        }

        private IEnumerator AnimateVoltChain(Transform attacker, Transform firstTarget)
        {
            if (attacker == null || firstTarget == null) yield break;
            var visited = new List<Transform> { firstTarget };
            var enemySide = (firstTarget.position - attacker.position).normalized;
            Transform from = attacker, to = firstTarget;
            var spark = new Color(1f, .92f, .22f, 1f);
            for (int hop = 0; hop < 3 && to != null; hop++)
            {
                Bolt(Front(from.position), Front(to.position), spark, hop * .14f);
                Burst(Front(to.position), spark, 2.3f, hop * .14f + .05f);
                from = to; to = null;
                float nearest = float.MaxValue;
                foreach (var entry in visuals)
                {
                    if (entry.Value == null) continue;
                    var candidate = entry.Value.transform;
                    if (candidate == attacker || visited.Contains(candidate)) continue;
                    if (Vector3.Dot(candidate.position - attacker.position, enemySide) <= .15f) continue;
                    float distance = (candidate.position - from.position).sqrMagnitude;
                    if (distance < nearest) { nearest = distance; to = candidate; }
                }
                if (to != null) visited.Add(to);
            }
            StartCoroutine(ShakeCamera(.18f, .13f));
        }

        private static void Bolt(Vector3 a, Vector3 b, Color color, float delay)
        {
            var camera = Camera.main;
            float angle = 0f;
            if (camera != null)
            {
                Vector3 p = camera.WorldToScreenPoint(a), q = camera.WorldToScreenPoint(b);
                angle = Mathf.Atan2(q.y - p.y, q.x - p.x) * Mathf.Rad2Deg;
            }
            var middle = (a + b) * .5f;
            float length = Vector3.Distance(a, b);
            for (int i = 0; i < 4; i++)
            {
                GlikaFx.Play("bolt", middle, middle, i % 2 == 0 ? Core(color) : color, .55f, .28f, .15f,
                    delay + i * .07f, i % 2 == 0 ? angle : angle + 180f, order: 55, width: length);
                GlikaFx.Play("bolt", middle, middle, Soft(color, .7f), .85f, .4f, .17f, delay + i * .07f, angle + 180f, width: length);
            }
        }

        private IEnumerator AnimateShipRenewal(Transform caster)
        {
            if (caster == null) yield break;
            var centre = Front(caster.position);
            var leaf = new Color(.22f, 1f, .46f, 1f);
            GlikaFx.Play("glow", centre, centre, Core(leaf), 1.4f, 4.2f, 1.2f, order: 47);
            GlikaFx.Play("ring", centre, centre, leaf, .6f, 4.6f, .75f);
            for (int i = 0; i < 20; i++)
            {
                var low = centre + new Vector3(Random.Range(-1.2f, 1.2f), Random.Range(-1.2f, .2f), 0f);
                GlikaFx.Play(i % 3 == 0 ? "spark" : "leaf", low, low + Vector3.up * Random.Range(1.4f, 2.6f),
                    i % 3 == 0 ? Core(leaf) : leaf, .65f, .22f, Random.Range(.75f, 1.15f), i * .028f,
                    Random.Range(0f, 360f), Random.Range(-220f, 220f));
            }
        }

        private IEnumerator AnimateBrumAegis(Transform caster)
        {
            if (caster == null) yield break;
            var centre = Front(caster.position);
            var stone = new Color(1f, .74f, .28f, 1f);
            GlikaFx.Play("shield", centre, centre, Core(stone), 1.4f, 3.6f, 1.25f);
            GlikaFx.Play("shield", centre, centre, stone, 2.4f, 3.9f, .45f, .1f);
            GlikaFx.Play("glow", centre, centre, Soft(stone), 1.7f, 4.1f, 1.15f, order: 47);
            for (int i = 0; i < 12; i++)
            {
                var low = centre + new Vector3(Random.Range(-1.3f, 1.3f), Random.Range(-1.4f, -.9f), 0f);
                GlikaFx.Play("shard", low, low + Vector3.up * Random.Range(.6f, 1.5f), stone, .7f, .28f, .85f, i * .028f);
            }
        }
    }
}
