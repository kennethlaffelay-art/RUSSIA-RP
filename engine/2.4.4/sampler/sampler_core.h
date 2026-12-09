#pragma once

// No GL headers, allocation, global state, callbacks beyond this explicit table,
// or cache of context/GLuint identities. Android GL/EGL ABI uses ordinary C calls.
namespace rrp_sampler {
using Enum = unsigned int;
using Int = int;
struct Api {
    void (*originalParameteri)(Enum, Enum, Int);
    void (*parameterf)(Enum, Enum, float);
    const unsigned char* (*getString)(Enum);
    void (*getFloatv)(Enum, float*);
    void (*getIntegerv)(Enum, Int*);
    void* (*getCurrentContext)();
    void (*getTexParameterfv)(Enum, Enum, float*);
};
enum class Reason : unsigned int {
    Applied = 0, MissingOriginal, Ineligible, MissingApi, NoContext,
    InvalidVersion, MissingExtension, InvalidLimit, NoTexture, BoundSampler,
    InvalidExisting, AlreadySufficient
};
struct Result {
    Reason reason;
    float requestedAnisotropy;
    Int boundTexture;
    Int esMajor;
    float previousAnisotropy;
};
// Caller MUST establish the exact native rqTextureMip GL call site first.
// Always forwards original once when present. No glGetError or GL state binds.
// The changed per-texture state persists; later nonmip filters do not reset it.
Result applyForNativeMip(const Api&, Enum target, Enum pname, Int parameter);
}
