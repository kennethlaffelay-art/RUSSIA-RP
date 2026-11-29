#include <jni.h>
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <pthread.h>
typedef struct { float x,y,z; } Vec3;
typedef int (*Screen)(const Vec3*,Vec3*,float*,float*,_Bool,_Bool);

static Screen screenWorld;
static const unsigned char *traces;
static const int *area,*dimensions;
static const float *opacity;
static pthread_once_t initialized=PTHREAD_ONCE_INIT;
static void resolve_symbols(void) {
    void *g=dlopen("libGame.so",RTLD_NOW|RTLD_NOLOAD);
    if (!g) return;
    screenWorld=dlsym(g,"_ZN7CSprite15CalcScreenCoorsERK5RwV3dPS0_PfS4_bb");
    area=dlsym(g,"_ZN5CGame8currAreaE");
    opacity=dlsym(g,"mapModeOpacity");
    const char *rs=dlsym(g,"RsGlobal");
    if (!screenWorld || !area || !opacity || !rs) return;
    dimensions=(const int*)(rs+sizeof(void*));
    traces=dlsym(g,"_ZN6CRadar13ms_RadarTraceE");
}
static int load_api(void) {
    pthread_once(&initialized,resolve_symbols);
    return traces!=0;
}

// Only active coordinate blips may contribute a projected world annotation.
static int active_point(int slot, Vec3 *position) {
    const int stride=sizeof(void*)==8?48:40, off=sizeof(void*)==8?40:36;
    const unsigned char *entry=traces+slot*stride;
    unsigned int flags=__atomic_load_n(entry+off+1,__ATOMIC_ACQUIRE);
    int sprite=__atomic_load_n(entry+off,__ATOMIC_RELAXED);
    if(!(flags&2) || sprite<2 || sprite>63)return 0;
    unsigned char type=entry[off+2]>>2 & 15;
    if(type!=4 && type!=5)return 0;
    memcpy(position,entry+8,sizeof(*position));
    if(!isfinite(position->x)||!isfinite(position->y)||!isfinite(position->z))return 0;
    return (__atomic_load_n(entry+off+1,__ATOMIC_ACQUIRE)&2) &&
           __atomic_load_n(entry+off,__ATOMIC_RELAXED)==sprite ? sprite:0;
}
JNIEXPORT jint JNICALL Java_com_russiarp_map_PlacesView_positions(JNIEnv *e,jclass cl,jfloatArray output) {
    if (!load_api() || *area!=0 || *opacity>=.96f || (*e)->GetArrayLength(e,output)<250*4) return 0;
    int w=dimensions[0],h=dimensions[1],placed=0;
    if(w<64 || h<64)return 0;
    float out[250*4];
    for(int i=0;i<250;i++) {
        Vec3 p,screen;float scalex,scaley;
        int sprite=active_point(i,&p);
        if(sprite!=55 && sprite!=17)continue;
        p.z+=.55f;
        if(!screenWorld(&p,&screen,&scalex,&scaley,1,1) || screen.z<.8f || screen.z>18.f)continue;
        if(!(screen.x>=0 && screen.x<=w && screen.y>=0 && screen.y<=h))continue;
        out[4*placed]=screen.x/w;out[4*placed+1]=screen.y/h;
        out[4*placed+2]=screen.z;out[4*placed+3]=-sprite;placed++;
    }
    (*e)->SetFloatArrayRegion(e,output,0,placed*4,out);
    return placed;
}

int near_shop_entrance(float x, float y, float z) {
    if (!load_api() || *area != 0) return 0;
    for (int i=0; i<250; i++) {
        Vec3 p;
        int sprite=active_point(i,&p);
        if (sprite!=50 && sprite!=45 && sprite!=6) continue;
        float dx=x-p.x, dy=y-p.y;
        if (dx*dx+dy*dy<=64.f && fabsf(z-p.z)<=4.f) return 1;
    }
    return 0;
}
