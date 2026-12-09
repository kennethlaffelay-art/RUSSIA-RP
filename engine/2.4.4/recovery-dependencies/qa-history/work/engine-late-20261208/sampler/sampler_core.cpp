#include "sampler_core.h"

namespace rrp_sampler {
namespace {
constexpr Enum Texture2D = 0x0de1, MinFilter = 0x2801;
constexpr Enum Version = 0x1f02, Extensions = 0x1f03;
constexpr Enum MaxAniso = 0x84ff, TextureAniso = 0x84fe;
constexpr Enum Binding2D = 0x8069, SamplerBinding = 0x8919;
bool begins(const unsigned char* s, const char* prefix) {
    while (*prefix) if (*s++ != static_cast<unsigned char>(*prefix++)) return false;
    return true;
}
int esMajor(const unsigned char* s) {
    if (!s || !begins(s, "OpenGL ES ")) return 0;
    s += 10;
    // ES-CM/CL1 is deliberately unsupported. Versions 2..9 are unambiguous.
    if (*s < '2' || *s > '9' || s[1] != '.') return 0;
    const int major = *s - '0';
    s += 2;
    // ES "3.0", ANGLE "3.0.0 (...)" and bounded numeric patch suffixes.
    for (unsigned int component = 0; component != 4; ++component) {
        unsigned int digits = 0;
        while (*s >= '0' && *s <= '9' && digits < 8) { ++s; ++digits; }
        if (!digits) return 0;
        if (*s == 0 || *s == ' ') return major;
        if (*s != '.') return 0;
        ++s;
    }
    return 0;
}
bool extension(const unsigned char* s) {
    if (!s) return false;
    unsigned int length = 0;
    while (length < 65536 && s[length]) ++length;
    if (length == 65536) return false;
    constexpr char wanted[] = "GL_EXT_texture_filter_anisotropic";
    while (*s) {
        while (*s == ' ') ++s;
        unsigned int i = 0;
        while (wanted[i] && s[i] && s[i] != ' ' && s[i] == static_cast<unsigned char>(wanted[i])) ++i;
        if (!wanted[i] && (!s[i] || s[i] == ' ')) return true;
        while (*s && *s != ' ') ++s;
    }
    return false;
}
bool finitePositiveLimit(float value) {
    // Comparisons reject NaN and infinity without CRT or fast-math assumptions.
    return value >= 2.0f && value <= 3.402823466e38f;
}
}
Result applyForNativeMip(const Api& api, Enum target, Enum pname, Int parameter) {
    Result r{Reason::MissingOriginal, 0.0f, 0, 0, 0.0f};
    if (!api.originalParameteri) return r;
    api.originalParameteri(target, pname, parameter);
    r.reason = Reason::Ineligible;
    if (target != Texture2D || pname != MinFilter || parameter < 0x2700 || parameter > 0x2703) return r;
    r.reason = Reason::MissingApi;
    if (!api.parameterf || !api.getString || !api.getFloatv || !api.getIntegerv || !api.getCurrentContext || !api.getTexParameterfv) return r;
    r.reason = Reason::NoContext;
    if (!api.getCurrentContext()) return r;
    r.reason = Reason::InvalidVersion;
    r.esMajor = esMajor(api.getString(Version));
    if (!r.esMajor) return r;
    r.reason = Reason::MissingExtension;
    if (!extension(api.getString(Extensions))) return r;
    float limit = 0.0f;
    api.getFloatv(MaxAniso, &limit);
    r.reason = Reason::InvalidLimit;
    if (!finitePositiveLimit(limit)) return r;
    api.getIntegerv(Binding2D, &r.boundTexture);
    r.reason = Reason::NoTexture;
    if (r.boundTexture == 0) return r;
    if (r.esMajor >= 3) {
        Int sampler = 0;
        api.getIntegerv(SamplerBinding, &sampler);
        r.reason = Reason::BoundSampler;
        if (sampler != 0) return r;
    }
    r.requestedAnisotropy = limit < 4.0f ? limit : 4.0f;
    api.getTexParameterfv(Texture2D, TextureAniso, &r.previousAnisotropy);
    r.reason = Reason::InvalidExisting;
    if (!(r.previousAnisotropy >= 1.0f && r.previousAnisotropy <= 3.402823466e38f)) return r;
    r.reason = Reason::AlreadySufficient;
    if (r.previousAnisotropy >= r.requestedAnisotropy) return r;
    api.parameterf(Texture2D, TextureAniso, r.requestedAnisotropy);
    r.reason = Reason::Applied;
    return r;
}
}
