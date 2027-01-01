using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    /// <summary>One soft glowing sprite that flies, grows, spins and fades, always facing the camera.</summary>
    public sealed class GlikaFx : MonoBehaviour
    {
        private static readonly Dictionary<string, Sprite> sprites = new Dictionary<string, Sprite>();
        private SpriteRenderer view;
        private Vector3 from, to;
        private Color color;
        private float sizeFrom, sizeTo, life, delay, angle, spin, age, width;

        public static GlikaFx Play(string art, Vector3 from, Vector3 to, Color color, float sizeFrom, float sizeTo,
            float life, float delay = 0f, float angle = 0f, float spin = 0f, int order = 50, float width = 0f)
        {
            var sprite = Load(art);
            if (sprite == null) return null;
            var go = new GameObject("GLIKA Fx " + art);
            var fx = go.AddComponent<GlikaFx>();
            fx.view = go.AddComponent<SpriteRenderer>();
            fx.view.sprite = sprite;
            var material = Resources.Load<Material>("GLIKA_Sprite");
            if (material != null) fx.view.sharedMaterial = material;
            fx.view.sortingOrder = order;
            fx.view.enabled = false;
            fx.from = from; fx.to = to; fx.color = color; fx.sizeFrom = sizeFrom; fx.sizeTo = sizeTo;
            fx.life = life; fx.delay = delay; fx.angle = angle; fx.spin = spin; fx.width = width;
            go.transform.position = from;
            return fx;
        }

        private static Sprite Load(string art)
        {
            if (sprites.TryGetValue(art, out var cached) && cached != null) return cached;
            var texture = Resources.Load<Texture2D>("Fx/" + art);
            if (texture == null) return null;
            var sprite = Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height), new Vector2(.5f, .5f), texture.width);
            sprites[art] = sprite;
            return sprite;
        }

        private void LateUpdate()
        {
            if (delay > 0f) { delay -= Time.deltaTime; return; }
            age += Time.deltaTime;
            float t = Mathf.Clamp01(age / life);
            float eased = 1f - (1f - t) * (1f - t);
            view.enabled = true;
            transform.position = Vector3.Lerp(from, to, eased);
            float size = Mathf.Lerp(sizeFrom, sizeTo, eased);
            // a bolt keeps its own length and only changes thickness (the picture is four times as wide as tall)
            transform.localScale = width > 0f ? new Vector3(width, size * 4f, 1f) : Vector3.one * size;
            var camera = Camera.main;
            if (camera != null) transform.rotation = camera.transform.rotation * Quaternion.Euler(0f, 0f, angle + spin * age);
            var tint = color;
            tint.a *= Mathf.Clamp01(t / .08f) * Mathf.Clamp01((1f - t) / .38f);
            view.color = tint;
            if (t >= 1f) Destroy(gameObject);
        }
    }
}
