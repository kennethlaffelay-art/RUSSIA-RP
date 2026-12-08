#pragma once
#include <cstdint>

// Private, versioned bridge ABI. No Game hook is installed by these functions.
// Session lookup is CPU-only. BeforeHUD requires that exact session's current
// EGL owner, the actual default framebuffer and a full drawable viewport.
extern "C" __attribute__((visibility("default")))
std::uint64_t RRP_Renderer_WorldBoundarySession_v1() noexcept;
extern "C" __attribute__((visibility("default")))
bool RRP_Renderer_BeforeHUD_v1(std::uint64_t session,std::uint64_t ticket) noexcept;
