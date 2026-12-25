#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Glika.Summoners.Editor
{
    /// <summary>Ensures the Battle scene has a persistent camera for Game view preview.</summary>
    [InitializeOnLoad]
    internal static class GlikaBattleSceneCameraSetup
    {
        private const string BattleSceneSuffix = "/Assets/_Project/Scenes/Battle.unity";

        static GlikaBattleSceneCameraSetup()
        {
            EditorSceneManager.sceneOpened += OnSceneOpened;
            EditorApplication.delayCall += EnsureActiveBattleSceneCamera;
        }

        private static void OnSceneOpened(Scene scene, OpenSceneMode mode)
        {
            EnsureCamera(scene);
        }

        private static void EnsureActiveBattleSceneCamera()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling)
                return;
            EnsureCamera(SceneManager.GetActiveScene());
        }

        private static void EnsureCamera(Scene scene)
        {
            if (!scene.IsValid() || !scene.isLoaded ||
                !scene.path.Replace('\\', '/').EndsWith(BattleSceneSuffix))
                return;

            foreach (var root in scene.GetRootGameObjects())
                if (root.GetComponentInChildren<Camera>(true) != null)
                    return;

            var cameraObject = new GameObject("Main Camera");
            SceneManager.MoveGameObjectToScene(cameraObject, scene);
            cameraObject.tag = "MainCamera";
            var camera = cameraObject.AddComponent<Camera>();
            camera.transform.position = new Vector3(0f, 10.5f, -13.5f);
            camera.transform.rotation = Quaternion.Euler(36f, 0f, 0f);
            camera.fieldOfView = 48f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.012f, .022f, .028f);
            cameraObject.AddComponent<AudioListener>();

            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            Debug.Log("[GLIKA] Added and saved a Main Camera in the Battle scene.");
        }
    }
}
#endif
