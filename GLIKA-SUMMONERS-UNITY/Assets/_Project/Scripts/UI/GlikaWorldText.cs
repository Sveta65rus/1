using UnityEngine;

namespace Glika.Summoners
{
    public static class GlikaWorldText
    {
        public static void ApplyFont(TextMesh text)
        {
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.font = font;
            text.GetComponent<MeshRenderer>().sharedMaterial = font.material;
        }
    }
}
