using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>Hit and skill effects: soft glows, flashes, slashes and sparks instead of solid shapes.</summary>
    public sealed partial class BattlePrototype
    {
        private static Sprite markerGlowSprite;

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
            var white = Color.Lerp(color, Color.white, .75f);
            GlikaFx.Play("glow", centre, centre, color, size * .4f, size * 1.5f, .45f, delay, order: 48);
            GlikaFx.Play("burst", centre, centre, color, size * .5f, size * 1.25f, .3f, delay, Random.Range(0f, 360f), 90f);
            GlikaFx.Play("burst", centre, centre, white, size * .25f, size * .6f, .2f, delay, Random.Range(0f, 360f), order: 52);
            GlikaFx.Play("ring", centre, centre, new Color(white.r, white.g, white.b, .7f), size * .2f, size * 1.6f, .38f, delay);
            for (int i = 0; i < 12; i++)
            {
                var way = Around(Random.Range(.6f, 1f) * size * .8f);
                GlikaFx.Play("spark", centre, centre + way + Vector3.down * .3f, i % 3 == 0 ? Color.white : color,
                    Random.Range(.4f, .75f), .1f, Random.Range(.35f, .6f), delay, order: 53);
            }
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
            go.transform.localScale = new Vector3(1.6f, 1.6f, 1f);
            var view = go.AddComponent<SpriteRenderer>();
            view.sprite = markerGlowSprite;
            var material = Resources.Load<Material>("GLIKA_Sprite");
            if (material != null) view.sharedMaterial = material;
            view.color = ally ? new Color(.35f, .75f, 1f) : new Color(.3f, 1f, .7f);
            view.sortingOrder = -10;
        }

        private IEnumerator AnimateImpact(Vector3 position, Color color)
        {
            var centre = Front(position, .5f);   // SpawnImpact already lifts the position by 0.8
            float angle = Random.Range(-60f, 60f);
            GlikaFx.Play("slash", centre, centre, color, 1.8f, 2.9f, .26f, 0f, angle, -160f, 54);
            GlikaFx.Play("slash", centre, centre, Color.white, 1.4f, 2.4f, .2f, 0f, angle, -160f, 55);
            Burst(centre, color, 2.3f, .06f);
            yield break;
        }

        private IEnumerator AnimateIgnisFlame(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var start = Front(attacker.position);
            var end = Front(target.position);
            var orange = new Color(1f, .45f, .08f);
            for (int i = 0; i < 14; i++)
            {
                float delay = i * .022f;
                var jitter = Around(Random.Range(0f, .35f));
                GlikaFx.Play("flame", start + jitter, end + jitter * .4f, i % 3 == 0 ? new Color(1f, .85f, .25f) : orange,
                    .5f, 1.4f, .34f, delay, Random.Range(-20f, 20f));
            }
            Burst(end, orange, 2.6f, .42f);
            for (int i = 0; i < 12; i++)
            {
                var low = end + new Vector3(Random.Range(-.9f, .9f), Random.Range(-1f, -.3f), 0f);
                GlikaFx.Play("flame", low, low + Vector3.up * Random.Range(1.2f, 2f), orange, 1.1f, .4f, .65f, .45f + i * .02f);
            }
        }

        private IEnumerator AnimateFrostLock(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var end = Front(target.position);
            var ice = new Color(.5f, .85f, 1f);
            GlikaFx.Play("glow", end, end, ice, 1f, 3.4f, 1.1f, .1f, order: 47);
            for (int i = 0; i < 12; i++)
            {
                float turn = i * 30f;
                var away = Quaternion.Euler(0f, 0f, turn) * Vector3.up;
                var camera = Camera.main;
                if (camera != null) away = camera.transform.TransformDirection(away);
                // each shard points at the target while flying in
                GlikaFx.Play("shard", end + away * 2.6f, end + away * .55f, i % 2 == 0 ? Color.white : ice,
                    1.1f, .95f, .42f, i * .015f, turn);
            }
            Burst(end, ice, 2.2f, .45f);
            for (int i = 0; i < 7; i++)
            {
                var foot = end + new Vector3((i - 3) * .32f, -1.1f, 0f);
                GlikaFx.Play("shard", foot + Vector3.down * .5f, foot, ice, .5f, 1.2f, .8f, .5f, (3 - i) * 9f);
            }
        }

        private IEnumerator AnimateVoltChain(Transform attacker, Transform firstTarget)
        {
            if (attacker == null || firstTarget == null) yield break;
            var violet = new Color(.72f, .45f, 1f);
            var visited = new List<Transform> { firstTarget };
            var enemySide = (firstTarget.position - attacker.position).normalized;
            Transform from = attacker, to = firstTarget;
            for (int hop = 0; hop < 3 && to != null; hop++)
            {
                Bolt(Front(from.position), Front(to.position), violet, hop * .14f);
                Burst(Front(to.position), violet, 1.8f, hop * .14f + .05f);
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
            for (int i = 0; i < 3; i++)
            {
                // flicker: three short strikes, mirrored every other time
                GlikaFx.Play("bolt", middle, middle, i == 1 ? Color.white : color, .42f, .2f, .14f,
                    delay + i * .08f, i % 2 == 0 ? angle : angle + 180f, order: 55, width: length);
                GlikaFx.Play("bolt", middle, middle, color, .7f, .35f, .16f, delay + i * .08f, angle + 180f, width: length);
            }
        }

        private IEnumerator AnimateShipRenewal(Transform caster)
        {
            if (caster == null) yield break;
            var green = new Color(.35f, 1f, .45f);
            var centre = Front(caster.position);
            GlikaFx.Play("glow", centre, centre, green, 1.2f, 3.6f, 1.2f, order: 47);
            GlikaFx.Play("ring", centre, centre, green, .5f, 4f, .7f);
            for (int i = 0; i < 16; i++)
            {
                var low = centre + new Vector3(Random.Range(-1.2f, 1.2f), Random.Range(-1.2f, .2f), 0f);
                GlikaFx.Play(i % 3 == 0 ? "spark" : "leaf", low, low + Vector3.up * Random.Range(1.4f, 2.4f),
                    i % 3 == 0 ? Color.white : green, .55f, .2f, Random.Range(.7f, 1.1f), i * .03f,
                    Random.Range(0f, 360f), Random.Range(-220f, 220f));
            }
        }

        private IEnumerator AnimateBrumAegis(Transform caster)
        {
            if (caster == null) yield break;
            var gold = new Color(1f, .78f, .25f);
            var centre = Front(caster.position);
            GlikaFx.Play("shield", centre, centre, new Color(gold.r, gold.g, gold.b, .9f), 1.2f, 3.1f, 1.2f);
            GlikaFx.Play("shield", centre, centre, Color.white, 2.2f, 3.4f, .4f, .1f);
            GlikaFx.Play("glow", centre, centre, gold, 1.5f, 3.6f, 1.1f, order: 47);
            for (int i = 0; i < 9; i++)
            {
                var low = centre + new Vector3(Random.Range(-1.3f, 1.3f), Random.Range(-1.4f, -.9f), 0f);
                GlikaFx.Play("shard", low, low + Vector3.up * Random.Range(.6f, 1.4f), gold, .6f, .25f, .8f, i * .03f);
            }
        }
    }
}
