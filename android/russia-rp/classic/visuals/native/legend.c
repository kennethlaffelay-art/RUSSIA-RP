#include <dlfcn.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>

/* The packaged game exports these three fields on both supported Android ABIs.
 * Its own map renderer supplies the visible legend sprite IDs. Coordinates, zoom,
 * visibility and blip lifetime stay under the engine's control. */
JNIEXPORT jlong JNICALL Java_com_russiarp_map_ClassicOverlay_visibleSprites(JNIEnv *env, jclass cls) {
    static void *game;
    static const uint16_t *count, *sprites;
    static const uint32_t *opacity_bits;
    if (!game) {
        game = dlopen("libGame.so", RTLD_NOW | RTLD_NOLOAD);
        if (!game) return -1;
        opacity_bits = dlsym(game, "mapModeOpacity");
        count = dlsym(game, "_ZN6CRadar16MapLegendCounterE");
        sprites = dlsym(game, "_ZN6CRadar13MapLegendListE");
    }
    if (!count || !sprites || !opacity_bits) return -1;
    uint32_t bits = __atomic_load_n(opacity_bits, __ATOMIC_RELAXED);
    float opacity;
    memcpy(&opacity, &bits, sizeof opacity);
    if (!(opacity >= .96f && opacity <= 1.f)) return -1;
    unsigned n = __atomic_load_n(count, __ATOMIC_RELAXED);
    if (n > 250) return -1;
    uint64_t mask = 0;
    for (unsigned i = 0; i < n; ++i) {
        uint16_t sprite = __atomic_load_n(sprites + i, __ATOMIC_RELAXED);
        if (sprite > 1 && sprite < 64) mask |= UINT64_C(1) << sprite;
    }
    return (jlong)mask;
}
