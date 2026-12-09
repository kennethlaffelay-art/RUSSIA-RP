#pragma once
#include <string>

namespace rrp_sampler_bridge {
// No library load, native queue work, new thread, wait, bind or code patch.
// Call after the pinned Game/MP and system EGL/GLES libraries are loaded.
// Unsupported/foreign ownership is a normal fail-soft install refusal.
bool install();
// Stops new anisotropy writes. Existing per-texture state is not reset.
// The permanently resident forwarding wrapper is intentionally not removed.
void disable() noexcept;
std::string installationStats();
}
