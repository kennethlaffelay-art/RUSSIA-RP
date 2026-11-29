#include <jni.h>
#include <dlfcn.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
typedef struct { float x,y; } Vec2;
typedef struct { float x,y,z; } Vec3;
typedef void (*Transform)(Vec2*,const Vec2*);
typedef int (*Screen)(const Vec3*,Vec3*,float*,float*,_Bool,_Bool);

static Transform radar,screenMap;
static Screen screenWorld;
static const unsigned char *traces;
static const int *area,*dimensions;
static const float *opacity;
static int load_api(void) {
    if (traces) return 1;
    void *g=dlopen("libGame.so",RTLD_NOW|RTLD_NOLOAD);
    if (!g) return 0;
    radar=dlsym(g,"_ZN6CRadar35TransformRealWorldPointToRadarSpaceER9CVector2DRKS0_");
    screenMap=dlsym(g,"_ZN6CRadar32TransformRadarPointToScreenSpaceER9CVector2DRKS0_");
    screenWorld=dlsym(g,"_ZN7CSprite15CalcScreenCoorsERK5RwV3dPS0_PfS4_bb");
    area=dlsym(g,"_ZN5CGame8currAreaE");
    opacity=dlsym(g,"mapModeOpacity");
    const char *rs=dlsym(g,"RsGlobal");
    if (!radar || !screenMap || !screenWorld || !area || !opacity || !rs) return 0;
    dimensions=(const int*)(rs+sizeof(void*));
    traces=dlsym(g,"_ZN6CRadar13ms_RadarTraceE");
    return traces!=0;
}

// Output [x,y,scale,code] in viewport fractions. The active flag and sprite
// are read from the renderer's own 250-entry coordinate blip pool.
JNIEXPORT jint JNICALL Java_com_russiarp_map_PlacesView_positions(JNIEnv *e,jclass cl,jfloatArray locations,jfloatArray output,jboolean map) {
    const int stride=sizeof(void*)==8?48:40;
    const int spriteOff=sizeof(void*)==8?40:36;
    if (!load_api() || *area!=0 || ((*opacity>=.96f && *opacity<=1.f)!=!!map)) return 0;
    int w=dimensions[0],h=dimensions[1];
    int n=(*e)->GetArrayLength(e,locations)/4;
    if (n>512 || (*e)->GetArrayLength(e,output)<(n+250)*4 || w<64 || h<64) return 0;
    float in[512*4],out[(512+250)*4];
    (*e)->GetFloatArrayRegion(e,locations,0,n*4,in);
    Vec3 active[250]; unsigned char ids[250]; int count=0;
    for (int i=0;i<250;i++) {
        const unsigned char *p=traces+i*stride;
        if (!(p[spriteOff+1]&2) || p[spriteOff]<5 || p[spriteOff]>63) continue;
        memcpy(&active[count],p+8,sizeof(Vec3));
        ids[count++]=p[spriteOff];
    }
    int placed=0;
    for (int i=0;i<(map?n:count);i++) {
        Vec3 pos; int code;
        if (map) {
            pos=(Vec3){in[i*4],in[i*4+1],in[i*4+2]};code=i;
            int present=0;
            for (int j=0;j<count;j++) {
                float dx=active[j].x-pos.x,dy=active[j].y-pos.y;
                if (dx*dx+dy*dy<4 && ids[j]==(int)in[i*4+3]) { present=1;break; }
            }
            // Negative sprite means a shared slot with a location-specific role.
            if (present) continue;
            Vec2 point={pos.x,pos.y},relative={0},screen={0};
            radar(&relative,&point);screenMap(&screen,&relative);
            out[placed*4]=screen.x*h/(448.f*w);out[placed*4+1]=screen.y/448.f;
            out[placed*4+2]=1.f;
        } else {
            if (ids[i]!=55 && ids[i]!=50 && ids[i]!=17) continue;
            pos=active[i];pos.z+=.55f;code=-ids[i];
            Vec3 screen={0};float sx,sy;
            if (!screenWorld(&pos,&screen,&sx,&sy,1,1) || screen.z<.8f || screen.z>18.f) continue;
            out[placed*4]=screen.x/w;out[placed*4+1]=screen.y/h;
            out[placed*4+2]=screen.z;
        }
        float x=out[placed*4],y=out[placed*4+1];
        if (!isfinite(x)||!isfinite(y)|| x<0||x>1||y<0||y>1) continue;
        out[placed*4+3]=(float)code;placed++;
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
    int stride=sizeof(void*)==8?48:40, off=sizeof(void*)==8?40:36, n=0;
    for(int i=0;i<250;i++) {
        const unsigned char *raw=traces+i*stride;
        if(!(raw[off+1]&2) || raw[off]<2 || raw[off]>63)continue;
        memcpy(out+4+n*3,raw+8,sizeof(float)*2);
        out[6+n*3]=raw[off];n++;
    }
    (*e)->SetFloatArrayRegion(e,result,0,4+n*3,out);
    return n;
}
