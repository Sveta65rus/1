# Phase 1 — foundation

## Scope
- Establish module boundaries.
- Define a single VPN state model.
- Define an engine interface as the only source of connection state and traffic counters.
- Add host-side unit tests.

## Acceptance criteria
- CMake configures on a host machine.
- Core library compiles.
- Unit tests pass.
- No Android toolchain, Gradle task, APK, signing, or deployment is invoked.

## Explicitly not implemented yet
- Qt screens and video-matched layout.
- Android `VpnService`.
- AmneziaWG integration.
- Server catalogue and configuration import.
- Kill Switch, DNS, split tunneling.
