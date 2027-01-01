using UnityEngine;

namespace Glika.Summoners
{
    [DisallowMultipleComponent]
    public sealed class GlikaNameplateBillboard : MonoBehaviour
    {
        private void LateUpdate()
        {
            var camera = Camera.main;
            if (camera == null) return;
            transform.rotation = camera.transform.rotation;
        }
    }
}
