#include <algorithm>
#include <cctype>
#include <string>
#include <string_view>
#include <vector>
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

bool isColor(std::string_view s) {
    return s.size()>=8 && s[0]=='{' && s[7]=='}' &&
        std::all_of(s.begin()+1,s.begin()+7,[](unsigned char c){return std::isxdigit(c)!=0;});
}

// Labels arrive in CP1251 from Classic servers. Some send UTF-8.
// Compare case-insensitively while retaining original colours and bytes for drawing.
std::string plain(std::string_view raw) {
    std::string result;
    bool utf8=false;
    for(size_t i=1;i<raw.size();i++){
        unsigned char a=raw[i-1],b=raw[i];
        if((a==0xd0 || a==0xd1) && (b&0xc0)==0x80){utf8=true;break;}
    }
    for(size_t i=0;i<raw.size();){
        if(raw[i]=='{' && isColor(raw.substr(i))){i+=8;continue;}
        unsigned char c=raw[i++];
        unsigned ch=c;
        if(utf8 && (c==0xd0 || c==0xd1) && i<raw.size()){
            ch=((c&31u)<<6)|(static_cast<unsigned char>(raw[i++])&63u);
        }else if(!utf8 && c>=0xc0)ch=0x410+c-0xc0;
        if(ch>=0x410 && ch<=0x42f)ch+=32;
        if(ch>=0x430 && ch<=0x44f){
            result+=static_cast<char>(0xc0|(ch>>6));
            result+=static_cast<char>(0x80|(ch&63));
        }else if(ch<=127){
            c=static_cast<unsigned char>(ch);
            if(std::isspace(c)){if(!result.empty() && result.back()!=' ')result+=' ';}
            else result+=static_cast<char>(std::tolower(c));
        }else result+=static_cast<char>(c);
    }
    while(!result.empty() && (result.back()==' ' || result.back()=='.' || result.back()=='!'))result.pop_back();
    return result;
}

bool filterLabel(const std::string &raw,Position p,std::string &result) {
    // Cheap rejection for ordinary names, prices, owner information and chat.
    if(raw.find("ход")==raw.npos && raw.find("\xF5\xEE\xE4")==raw.npos &&
       raw.find("ХОД")==raw.npos && raw.find("\xD5\xCE\xC4")==raw.npos &&
       raw.find("/buybiz")==raw.npos)return false;
    struct Line { std::string_view raw; std::string key; bool instruction; };
    std::vector<Line> lines;
    bool shop=false,hasInstruction=false;
    std::string_view text(raw);
    for(size_t start=0;start<=text.size();){
        size_t end=text.find('\n',start);
        auto line=text.substr(start,end==text.npos?end:end-start);
        auto key=plain(line);
        shop |= key.find("магазин")!=key.npos || key.find("24/7")!=key.npos;
        bool instruction=key=="подойдите ко входу" || key=="подойдите к входу" ||
            key=="подойдите ко входу в магазин" || key=="подойдите к входу в магазин" ||
            key=="для входа в магазин подойдите ко входу" || key=="используйте /buybiz";
        hasInstruction|=instruction;
        lines.push_back({line,std::move(key),instruction});
        if(end==text.npos)break;
        start=end+1;
    }
    if(!hasInstruction || (!shop && !near_shop_entrance(p.x,p.y,p.z)))return false;
    bool first=true;
    for(const auto &line:lines){
        if(line.instruction || line.key=="магазин")continue;
        if(!first)result+='\n';
        result.append(line.raw.data(),line.raw.size());first=false;
    }
    return true;
}

void drawLabel(void *self,void *renderer,void *label,Position pos,const std::string &text,unsigned color){
    auto draw=reinterpret_cast<Draw>(shared?shadowhook_get_prev_func(reinterpret_cast<void *>(drawLabel)):originalDraw);
    std::string cleaned;
    bool changed=filterLabel(text,pos,cleaned);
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
