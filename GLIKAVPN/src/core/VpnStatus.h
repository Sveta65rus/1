#pragma once

namespace glika::core {

enum class VpnState {
    Disconnected,
    Connecting,
    Connected,
    Disconnecting,
    Error
};

const char* toString(VpnState state) noexcept;
bool isConnected(VpnState state) noexcept;

} // namespace glika::core
