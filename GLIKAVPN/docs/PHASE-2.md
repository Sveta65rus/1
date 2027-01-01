# Phase 2 — Qt application shell

## Included
- Optional Qt 6 Quick application target in CMake.
- C++ AppController exposed to QML.
- Initial dark/neon-green home screen shell.
- Host-side unit tests remain independently buildable.

## Deliberate limitations
- Connect surface is non-interactive.
- No VPN connection is simulated.
- No server selection, RX/TX, speed, or connected state is fabricated.
- No AmneziaWG integration is included yet.
- No Android APK is built.

## Host validation (PowerShell)
```powershell
cmake -S . -B build -DGLIKA_BUILD_QT_APP=OFF -DGLIKA_BUILD_HOST_TESTS=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

Qt application target requires a compatible Qt 6 installation and kit.
