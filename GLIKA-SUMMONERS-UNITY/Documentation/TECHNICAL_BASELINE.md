# Technical baseline

- Engine target: Unity 6.3.0f1.
- Render pipeline package: Universal Render Pipeline 17.3.0 (dependency configured; active pipeline asset setup remains to be validated in Editor).
- Target platform: Android.
- Orientation: landscape.
- Architecture direction: combat rules separated from scene presentation; creature and skill definitions are ScriptableObjects.
- Initial mode: offline single-player.

GitLab CI currently performs repository/static validation only. It does not provide Unity Editor compilation or Play Mode execution. The exact package lock and active render pipeline configuration must be confirmed after opening the project in the selected Unity Editor. Avoid committing generated Library, Temp, Obj or build output.
