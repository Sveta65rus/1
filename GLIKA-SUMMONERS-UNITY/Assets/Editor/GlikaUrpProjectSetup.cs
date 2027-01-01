#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Glika.Summoners.Editor
{
    /// <summary>
    /// Creates and activates the project's URP asset when the project is opened.
    /// Existing render-pipeline assignments are preserved.
    /// </summary>
    [InitializeOnLoad]
    internal static class GlikaUrpProjectSetup
    {
        private const string SettingsFolder = "Assets/_Project/Rendering";
        private const string PipelinePath = SettingsFolder + "/GLIKA_UniversalRenderPipeline.asset";
        private const string RendererPath = SettingsFolder + "/GLIKA_UniversalRenderer.asset";
        private static bool retryRegistered;

        static GlikaUrpProjectSetup()
        {
            EditorApplication.delayCall += EnsurePipeline;
        }

        private static void EnsurePipeline()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
            {
                if (!retryRegistered)
                {
                    retryRegistered = true;
                    EditorApplication.update += RetryEnsurePipeline;
                }
                return;
            }

            ApplyPipeline();
        }

        internal static void ApplyPipeline()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            if (pipeline == null)
            {
                if (!AssetDatabase.IsValidFolder(SettingsFolder))
                {
                    if (!AssetDatabase.IsValidFolder("Assets/_Project"))
                        AssetDatabase.CreateFolder("Assets", "_Project");
                    AssetDatabase.CreateFolder("Assets/_Project", "Rendering");
                }

                var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);
                if (renderer == null)
                {
                    renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                    renderer.name = "GLIKA Universal Renderer";
                    AssetDatabase.CreateAsset(renderer, RendererPath);
                }

                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                pipeline.name = "GLIKA Universal Render Pipeline";
                AssetDatabase.CreateAsset(pipeline, PipelinePath);
                EditorUtility.SetDirty(renderer);
                EditorUtility.SetDirty(pipeline);
                AssetDatabase.SaveAssets();
                AssetDatabase.Refresh();
                Debug.Log("[GLIKA] Created the project's Universal Render Pipeline assets.");
            }

            bool changed = false;
            if (GraphicsSettings.defaultRenderPipeline != pipeline)
            {
                GraphicsSettings.defaultRenderPipeline = pipeline;
                changed = true;
            }

            int previousQuality = QualitySettings.GetQualityLevel();
            for (int i = 0; i < QualitySettings.names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                if (QualitySettings.renderPipeline != pipeline)
                {
                    QualitySettings.renderPipeline = pipeline;
                    changed = true;
                }
            }
            QualitySettings.SetQualityLevel(previousQuality, false);

            if (changed)
            {
                EditorUtility.SetDirty(pipeline);
                AssetDatabase.SaveAssets();
                Debug.Log("[GLIKA] Activated URP for Graphics and all Quality levels.");
            }

            PlayerSettings.productName = "GLIKA: SUMMONERS";
            PlayerSettings.companyName = "GLIKA";
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.glika.summoners");
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
        }

        private static void RetryEnsurePipeline()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
                return;

            EditorApplication.update -= RetryEnsurePipeline;
            retryRegistered = false;
            EnsurePipeline();
        }
    }
}
#endif
