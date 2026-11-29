#include <jni.h>
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
typedef struct { float x,y,z; } Vec3;
typedef int (*Screen)(const Vec3*,Vec3*,float*,float*,_Bool,_Bool);

static Screen screenWorld;
static const unsigned char *traces;
static const int *area,*dimensions;
static const float *opacity;
static int load_api(void) {
    if (traces) return 1;
    void *g=dlopen("libGame.so",RTLD_NOW|RTLD_NOLOAD);
    if (!g) return 0;
    screenWorld=dlsym(g,"_ZN7CSprite15CalcScreenCoorsERK5RwV3dPS0_PfS4_bb");
    area=dlsym(g,"_ZN5CGame8currAreaE");
    opacity=dlsym(g,"mapModeOpacity");
    const char *rs=dlsym(g,"RsGlobal");
    if (!screenWorld || !area || !opacity || !rs) return 0;
    dimensions=(const int*)(rs+sizeof(void*));
    traces=dlsym(g,"_ZN6CRadar13ms_RadarTraceE");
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
        if(sprite!=55 && sprite!=50 && sprite!=17)continue;
        p.z+=.55f;
        if(!screenWorld(&p,&screen,&scalex,&scaley,1,1) || screen.z<.8f || screen.z>18.f)continue;
        if(!(screen.x>=0 && screen.x<=w && screen.y>=0 && screen.y<=h))continue;
        out[4*placed]=screen.x/w;out[4*placed+1]=screen.y/h;
        out[4*placed+2]=screen.z;out[4*placed+3]=-sprite;placed++;
    }
    (*e)->SetFloatArrayRegion(e,output,0,placed*4,out);
    return placed;
}
// Player position and current streamed objects are in the same world coordinate
// system as the collision-derived tiles. One shared snapshot drives both views.
JNIEXPORT jint JNICALL Java_com_russiarp_map_RoadRadar_readWorld(JNIEnv *e,jclass cl,jfloatArray result) {
    static Vec3 (*player)(int);
    static const unsigned char *focus,*players;
    static const unsigned char *gpsEnabled;
    if (!load_api() || *area!=0 || (*e)->GetArrayLength(e,result)<4+250*3) return -1;
    if (!player || !focus || !players) {
        void *g=dlopen("libGame.so",RTLD_NOW|RTLD_NOLOAD);
        player=dlsym(g,"_Z15FindPlayerCoorsi");focus=dlsym(g,"_ZN6CWorld13PlayerInFocusE");
        players=dlsym(g,"_ZN6CWorld7PlayersE");
        if (!player || !focus || !players) return -1;
    }
    unsigned slot=*focus;
    if(slot>=2)return -1;
    uintptr_t actor=0;
    memcpy(&actor,players+slot*(sizeof(void*)==8?472:404),sizeof(actor));
    if(!actor)return -1;
    // This accessor handles a missing vehicle or a despawn on its own. The
    // separate game heading accessor requires a live pedestrian even at startup.
    Vec3 p=player((int)slot);
    if(!isfinite(p.x)||!isfinite(p.y)||!isfinite(p.z))return -1;
    if(!gpsEnabled) {
        void *mp=dlopen("libmultiplayer.so",RTLD_NOW|RTLD_NOLOAD);
        if(mp)gpsEnabled=dlsym(mp,"_ZN3GPS7enabledE");
    }
    float out[4+250*3]={p.x,p.y,gpsEnabled && *gpsEnabled ? 1.f:0.f,p.z};
    int n=0;
    for(int i=0;i<250;i++) {
        Vec3 point;
        int sprite=active_point(i,&point);
        if(!sprite)continue;
        int duplicate=0;
        for(int j=0;j<n;j++){
            if((int)out[6+j*3]==sprite && fabsf(point.x-out[4+j*3])<.25f &&
               fabsf(point.y-out[5+j*3])<.25f){duplicate=1;break;}
        }
        if(duplicate)continue;
        out[4+n*3]=point.x;out[5+n*3]=point.y;out[6+n*3]=sprite;n++;
    }
    (*e)->SetFloatArrayRegion(e,result,0,4+n*3,out);
    return n;
}
