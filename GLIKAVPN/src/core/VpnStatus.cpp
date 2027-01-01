#include "VpnStatus.h"

namespace glika::core {

const char* toString(VpnState state) noexcept {
    switch (state) {
    case VpnState::Disconnected:  return "disconnected";
    case VpnState::Connecting:    return "connecting";
    case VpnState::Connected:     return "connected";
    case VpnState::Disconnecting: return "disconnecting";
    case VpnState::Error:         return "error";
    }
    return "unknown";
}

bool isConnected(VpnState state) noexcept {
    return state == VpnState::Connected;
}

} // namespace glika::core
