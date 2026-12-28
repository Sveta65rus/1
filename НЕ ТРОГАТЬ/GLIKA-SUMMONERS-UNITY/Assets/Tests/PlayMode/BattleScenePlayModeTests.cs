using System.Collections;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Glika.Summoners.Tests
{
    public sealed class BattleScenePlayModeTests
    {
        [UnityTest]
        public IEnumerator BattleScene_LoadsAndBootstrapsWithoutRuntimeErrors()
        {
            var runtimeErrors = new List<string>();
            Application.LogCallback capture = (condition, stackTrace, type) =>
            {
                if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                    runtimeErrors.Add(type + ": " + condition + "\n" + stackTrace);
            };

            Application.logMessageReceived += capture;
            try
            {
                AsyncOperation load = SceneManager.LoadSceneAsync("Battle", LoadSceneMode.Single);
                Assert.That(load, Is.Not.Null, "Battle scene must be included in Build Settings.");

                while (!load.isDone)
                    yield return null;

                // Allow Start/Awake and the first UI construction frame to complete.
                yield return null;
                yield return null;

                Scene scene = SceneManager.GetActiveScene();
                Assert.That(scene.IsValid(), Is.True, "Battle scene must be valid.");
                Assert.That(scene.name, Is.EqualTo("Battle"), "Battle scene must be active.");

                MonoBehaviour[] sceneBehaviours = Resources.FindObjectsOfTypeAll<MonoBehaviour>()
                    .Where(component => component != null && component.gameObject.scene == scene)
                    .ToArray();

                Assert.That(
                    sceneBehaviours.Any(component => component.GetType().Name == "BattlePrototype"),
                    Is.True,
                    "Battle scene must bootstrap the BattlePrototype controller.");

                Assert.That(
                    sceneBehaviours.Any(component => component.GetComponent<Camera>() != null) ||
                    Object.FindObjectsByType<Camera>(FindObjectsSortMode.None).Any(camera => camera.gameObject.scene == scene),
                    Is.True,
                    "Battle scene must create a camera.");

                Assert.That(runtimeErrors, Is.Empty,
                    "Battle scene emitted runtime errors:\n" + string.Join("\n---\n", runtimeErrors));
            }
            finally
            {
                Application.logMessageReceived -= capture;
            }
        }
    }
}
