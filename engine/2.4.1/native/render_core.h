#pragma once

#include <cstdint>
#include <string>

namespace rrprender {
// Every new EGL context generation needs a new, positive Java session token.
void onContextCreated(std::int64_t token);
bool processFrame(std::int64_t token);
// May be called off the GL thread. Cleanup occurs on the owning current context.
void requestShutdown(std::int64_t token);
std::string getStatsJSON(std::int64_t token);
}
