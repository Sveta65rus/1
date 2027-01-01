#pragma once

#include <cstdint>
#include <string>

#include "core/VpnStatus.h"

namespace glika::vpn {

// Platform/VPN implementation will be injected behind this interface.
// The UI must never fabricate a connected state or traffic counters.
struct TrafficStats {
    std::uint64_t receivedBytes{0};
    std::uint64_t sentBytes{0};
};

class IVpnEngine {
public:
    virtual ~IVpnEngine() = default;
    virtual glika::core::VpnState state() const noexcept = 0;
    virtual TrafficStats trafficStats() const noexcept = 0;
    virtual bool connect(const std::string& profileId) = 0;
    virtual void disconnect() = 0;
};

} // namespace glika::vpn
