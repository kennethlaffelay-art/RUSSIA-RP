// Keep the verified 2.2 stock-resolution module byte-identical in its own file.
#define Java_com_russiarp_scene_ShadowBridge_install rrp_legacy_shadow_install
#define Java_com_russiarp_scene_ShadowBridge_getStatsJSON rrp_legacy_shadow_stats
#define Java_com_russiarp_scene_ShadowBridge_disable rrp_legacy_shadow_disable
#include "legacy/scene_shadow_bridge.cpp"
#undef Java_com_russiarp_scene_ShadowBridge_install
#undef Java_com_russiarp_scene_ShadowBridge_getStatsJSON
#undef Java_com_russiarp_scene_ShadowBridge_disable
#include "../materials/material_bridge.h"
#include "../shadows/shadow_filter.h"
#include "../sampler-bridge/sampler_bridge.h"

namespace {
std::atomic<bool> combinedEnabled{};
}
extern "C" JNIEXPORT jboolean JNICALL Java_com_russiarp_scene_ShadowBridge_install(JNIEnv* env,jclass clazz) {
    bool highResolution=false,materials=false,softShadows=false,sampler=false;
    try {highResolution=rrp_legacy_shadow_install(env,clazz)==JNI_TRUE;}catch(...) {}
    try {materials=rrp::materials::install();}catch(...) {}
    try {softShadows=rrp::shadowv2::install();}catch(...) {}
    try {sampler=rrp_sampler_bridge::install();}catch(...) {}
    combinedEnabled.store(highResolution||materials||softShadows||sampler,std::memory_order_release);
    return combinedEnabled.load(std::memory_order_acquire)?JNI_TRUE:JNI_FALSE;
}
extern "C" JNIEXPORT jstring JNICALL Java_com_russiarp_scene_ShadowBridge_getStatsJSON(JNIEnv* env,jclass) {
    try {
        const auto text=std::string("{\"schema\":2,\"enabled\":")+(combinedEnabled?"true":"false")+
            ",\"stockResolution\":"+rrp::shadow::stats()+
            ",\"materials\":"+rrp::materials::statsJSON()+
            ",\"softShadows\":"+rrp::shadowv2::stats()+
            ",\"softShadowInstallation\":"+rrp::shadowv2::installationStats()+
            ",\"nativeSampler\":"+rrp_sampler_bridge::installationStats()+
            ",\"physicalGameFrameVerified\":false}";
        return env->NewStringUTF(text.c_str());
    }catch(...) {return env->NewStringUTF("{\"schema\":2,\"enabled\":false,\"reason\":\"diagnostics-unavailable\",\"physicalGameFrameVerified\":false}");}
}
extern "C" JNIEXPORT void JNICALL Java_com_russiarp_scene_ShadowBridge_disable(JNIEnv* env,jclass clazz) {
    combinedEnabled.store(false,std::memory_order_release);
    try {rrp_sampler_bridge::disable();}catch(...) {}
    try {rrp::shadowv2::disable();}catch(...) {}
    try {rrp::materials::disable();}catch(...) {}
    try {rrp_legacy_shadow_disable(env,clazz);}catch(...) {}
}
