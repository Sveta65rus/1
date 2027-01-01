#include "core/VpnStatus.h"

#include <cassert>
#include <cstring>

int main() {
    using glika::core::VpnState;
    using glika::core::isConnected;
    using glika::core::toString;

    assert(!isConnected(VpnState::Disconnected));
    assert(!isConnected(VpnState::Connecting));
    assert(isConnected(VpnState::Connected));
    assert(!isConnected(VpnState::Disconnecting));
    assert(!isConnected(VpnState::Error));

    assert(std::strcmp(toString(VpnState::Disconnected), "disconnected") == 0);
    assert(std::strcmp(toString(VpnState::Connected), "connected") == 0);
    return 0;
}
