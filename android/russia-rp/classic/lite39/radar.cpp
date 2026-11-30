// Draw the Classic radar surround in the same render target as the radar mask.
#include <android/log.h>
#include <cmath>
#include <cstdint>
#include <dlfcn.h>
#include <jni.h>

extern "C" {
int shadowhook_init(int, bool);
int shadowhook_get_mode();
void *shadowhook_hook_sym_name(const char *, const char *, void *, void **);
void *shadowhook_get_prev_func(void *);
void shadowhook_pop_stack(void *);
}

namespace {
struct Point { float x, y; };
using Project = void (*)(Point &, const Point &);
using DrawSprite = void (*)(void *, float, float, float, float, const uint32_t &);
using Render = void (*)();

struct RadarApi {
    Project project;
    DrawSprite draw;
    void **sprite;
    const unsigned char *menu;

    static RadarApi load() {
        void *game = dlopen("libGame.so", RTLD_NOW | RTLD_NOLOAD);
        void *client = dlopen("libmultiplayer.so", RTLD_NOW | RTLD_NOLOAD);
        if (!game || !client) return {};
        return {
            reinterpret_cast<Project>(dlsym(game, "_ZN6CRadar32TransformRadarPointToScreenSpaceER9CVector2DRKS0_")),
            reinterpret_cast<DrawSprite>(dlsym(game, "_ZN9CSprite2d4DrawEffffRK5CRGBA")),
            static_cast<void **>(dlsym(client, "_ZN11CustomRadar4pTexE")),
            static_cast<const unsigned char *>(dlsym(game, "gMobileMenu"))
        };
    }

    bool drawHudBacking() const {
        // This is the map-mode flag read by Classic's projection on these two ABIs.
        constexpr int mapMode = sizeof(void *) == 8 ? 0x8c : 0x6c;
        if (!project || !draw || !sprite || !menu || menu[mapMode]) return false;
        if (!*sprite) return true;

        // BrHud gives the map 90% of the surround's diameter. Project its corners
        // around the radar origin, using the engine's current widget on every frame.
        constexpr float outer = 1.0f / 0.9f;
        Point topLeft{}, bottomRight{};
        project(topLeft, {-outer, outer});
        project(bottomRight, {outer, -outer});
        float width = bottomRight.x - topLeft.x;
        float height = bottomRight.y - topLeft.y;
        if (std::isfinite(width) && std::isfinite(height) && width > 0 && height > 0) {
            constexpr uint32_t white = 0xffffffff;
            draw(*sprite, topLeft.x, topLeft.y, width, height, white);
            static bool reported = false;
            if (!reported) {
                reported = true;
                __android_log_print(ANDROID_LOG_INFO, "MoscowRadar",
                    "Native radar surround at %.1f,%.1f size %.1fx%.1f",
                    topLeft.x, topLeft.y, width, height);
            }
        }
        return true;
    }
};

void *previousRender;
bool sharedMode;

void renderRadarBacking() {
    static const RadarApi api = RadarApi::load();
    if (!api.drawHudBacking()) {
        auto original = reinterpret_cast<Render>(sharedMode
            ? shadowhook_get_prev_func(reinterpret_cast<void *>(renderRadarBacking))
            : previousRender);
        original();
    }
    if (sharedMode) shadowhook_pop_stack(__builtin_return_address(0));
}
}

extern "C" JNIEXPORT jint JNICALL JNI_OnLoad(JavaVM *, void *) {
    if (shadowhook_init(1, false) == 0) {
        sharedMode = shadowhook_get_mode() == 0;
        if (shadowhook_hook_sym_name("libmultiplayer.so", "_ZN11CustomRadar6RenderEv",
                reinterpret_cast<void *>(renderRadarBacking), &previousRender))
            return JNI_VERSION_1_6;
    }
    __android_log_print(ANDROID_LOG_ERROR, "MoscowRadar", "Could not install the radar surround");
    return JNI_VERSION_1_6;
}
