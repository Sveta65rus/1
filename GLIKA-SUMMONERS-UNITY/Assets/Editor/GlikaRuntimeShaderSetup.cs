#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;

namespace Glika.Summoners.Editor
{
    [InitializeOnLoad]
    internal static class GlikaRuntimeShaderSetup
    {
        private const string Folder = "Assets/Resources";

        static GlikaRuntimeShaderSetup()
        {
            EditorApplication.delayCall += TryEnsureAssets;
        }

        private static void TryEnsureAssets()
        {
            try { EnsureAssets(); }
            catch (System.Exception exception)
            {
                Debug.LogError("[GLIKA] Runtime material setup failed: " + exception);
            }
        }

        // Synchronous entry point used by the build method; no delayCall race.
        public static void EnsureAssets()
        {
            if (!AssetDatabase.IsValidFolder(Folder))
                AssetDatabase.CreateFolder("Assets", "Resources");

            EnsureMaterial("GLIKA_RuntimeLit", "Universal Render Pipeline/Lit", true);
            EnsureMaterial("GLIKA_RuntimeUnlit", "Universal Render Pipeline/Unlit", false);
            EnsureMaterial("GLIKA_Sprite", "Sprites/Default", false);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            var graphicsAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (graphicsAssets == null || graphicsAssets.Length == 0)
                throw new BuildFailedException("[GLIKA] Could not load ProjectSettings/GraphicsSettings.asset.");
            var graphicsObject = new SerializedObject(graphicsAssets[0]);
            var included = graphicsObject.FindProperty("m_AlwaysIncludedShaders");
            if (included == null || !included.isArray)
                throw new BuildFailedException("[GLIKA] m_AlwaysIncludedShaders is unavailable in GraphicsSettings.asset.");
            foreach (string shaderName in new[] { "Universal Render Pipeline/Lit", "Universal Render Pipeline/Unlit" })
            {
                var shader = Shader.Find(shaderName);
                if (shader == null) throw new BuildFailedException("[GLIKA] Required shader is unavailable: " + shaderName);
                bool present = false;
                for (int i = 0; i < included.arraySize; i++)
                    if (included.GetArrayElementAtIndex(i).objectReferenceValue == shader) { present = true; break; }
                if (!present)
                {
                    included.InsertArrayElementAtIndex(included.arraySize);
                    included.GetArrayElementAtIndex(included.arraySize - 1).objectReferenceValue = shader;
                }
            }
            graphicsObject.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        private static void EnsureMaterial(string name, string shaderName, bool emission)
        {
            string path = Folder + "/" + name + ".mat";
            var shader = Shader.Find(shaderName);
            if (shader == null)
                throw new BuildFailedException("[GLIKA] Required URP shader not found: " + shaderName +
                    ". Verify URP package installation and render pipeline configuration.");

            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
                EditorUtility.SetDirty(material);
            }

            material.name = name;
            if (emission)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", Color.white);
                material.SetFloat("_Metallic", .2f);
                material.SetFloat("_Smoothness", .6f);
            }
            EditorUtility.SetDirty(material);
            Debug.Log("[GLIKA] Verified runtime material " + path + " -> " + shaderName);
        }
    }
}
#endif
