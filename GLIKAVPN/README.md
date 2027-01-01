# GLIKAVPN

Clean-room Android VPN client foundation.

## Current phase
Phase 1 — repository skeleton and architecture boundaries.

No APK build is part of this phase. The tests in this phase are host-side C++ unit tests only.

## Planned modules
- `src/core`: application state and domain types
- `src/vpn`: VPN engine adapter boundary (no platform implementation yet)
- `src/ui`: Qt UI layer (added after core contracts are tested)
- `resources`: approved GLIKAVPN artwork and backgrounds
- `tests`: host-side automated tests
- `docs`: architecture and acceptance criteria

## Build host-side tests
```sh
cmake -S . -B build -DGLIKA_BUILD_TESTS=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

This does not create an Android APK.
