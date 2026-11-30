#include "place_hints.hpp"
#include <jni.h>
#include <android/log.h>

extern "C" {
int near_shop_entrance(float,float,float);
int shadowhook_init(int,bool);
int shadowhook_get_mode();
int shadowhook_get_errno();
void *shadowhook_hook_sym_name(const char *,const char *,void *,void **);
void *shadowhook_get_prev_func(void *);
void shadowhook_pop_stack(void *);
}

namespace {
struct Position { float x,y,z; };
using Draw = void (*)(void *,void *,void *,Position,const std::string &,unsigned);
void *originalDraw=nullptr;
bool shared=false;

void drawLabel(void *self,void *renderer,void *label,Position pos,const std::string &text,unsigned color){
    auto draw=reinterpret_cast<Draw>(shared?shadowhook_get_prev_func(reinterpret_cast<void *>(drawLabel)):originalDraw);
    std::string cleaned;
    bool changed=place_hints::filterLabel(text,[&]{return near_shop_entrance(pos.x,pos.y,pos.z);},cleaned);
    if(!changed || !cleaned.empty())draw(self,renderer,label,pos,changed?cleaned:text,color);
    if(shared)shadowhook_pop_stack(__builtin_return_address(0));
}
}

extern "C" JNIEXPORT void JNICALL Java_com_russiarp_map_ClassicOverlay_installShopLabels(JNIEnv *,jclass){
    static const bool installed=[](){
        if(shadowhook_init(1,false)!=0)return false;
        shared=shadowhook_get_mode()==0;
        const char *name="_ZN16C3DTextLabelPool4DrawEP13ImGuiRendererP11_TEXT_LABEL7CVectorRKNSt6__ndk112basic_stringIcNS5_11char_traitsIcEENS5_9allocatorIcEEEEj";
        return shadowhook_hook_sym_name("libmultiplayer.so",name,reinterpret_cast<void *>(drawLabel),&originalDraw)!=nullptr;
    }();
    __android_log_print(installed?ANDROID_LOG_INFO:ANDROID_LOG_ERROR,"MoscowShop","shop label filter %s (%d)",installed?"ready":"unavailable",shadowhook_get_errno());
}
