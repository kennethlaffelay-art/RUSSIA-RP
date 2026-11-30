#pragma once
#include <algorithm>
#include <cctype>
#include <iterator>
#include <string>
#include <string_view>
#include <vector>

namespace place_hints {
inline bool isColor(std::string_view s) {
    return s.size()>=8 && s[0]=='{' && s[7]=='}' &&
        std::all_of(s.begin()+1,s.begin()+7,[](unsigned char c){return std::isxdigit(c)!=0;});
}

// Labels arrive in CP1251 from Classic servers. Some send UTF-8.
// Compare case-insensitively while retaining original colours and bytes for drawing.
inline std::string plain(std::string_view raw) {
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

inline bool isApproachHint(std::string key) {
    if (key.size() >= 2 && key.front() == '[' && key.back() == ']')
        key = key.substr(1, key.size()-2);
    if (key.rfind("| ", 0) == 0) key.erase(0, 2);
    key.erase(std::remove(key.begin(),key.end(),','),key.end());
    const std::string_view here = " сюда";
    if (auto pos=key.find(here);pos!=key.npos) key.erase(pos,here.size());
    const std::string_view nearer = " ближе";
    if (auto pos=key.find(nearer);pos!=key.npos) key.erase(pos,nearer.size());
    if (key=="для входа в магазин подойдите ко входу" ||
        key=="для взаимодействия подойдите к пикапу") return true;
    std::string_view tail=key;
    if(tail.rfind("подойдите ",0)==0)tail.remove_prefix(sizeof("подойдите ")-1);
    else if(tail.rfind("подойди ",0)==0)tail.remove_prefix(sizeof("подойди ")-1);
    else return false;
    static constexpr std::string_view actions[]={
        "ко входу","к входу","ко входу в магазин","к входу в магазин",
        "к метке чтобы войти","к пикапу чтобы войти","ко входу чтобы войти",
        "чтобы войти","что бы войти","для входа","для взаимодействия",
        "чтобы взаимодействовать","для выбора транспорта","для выбора товара",
        "чтобы открыть","чтобы арендовать","чтобы взять предмет","чтобы взять предметы",
        "чтобы начать","чтобы собрать"
    };
    return std::find(std::begin(actions),std::end(actions),tail)!=std::end(actions);
}

template<typename NearShop>
bool filterLabel(const std::string &raw,NearShop nearShop,std::string &result) {
    // Labels may arrive in UTF-8 or the original CP1251. Avoid decoding ordinary labels each frame.
    if (raw.find("одой")==raw.npos && raw.find("\xee\xe4\xee\xe9")==raw.npos &&
        raw.find("ОДОЙ")==raw.npos && raw.find("\xce\xc4\xce\xc9")==raw.npos &&
        raw.find("/buybiz")==raw.npos) return false;
    struct Line { std::string_view raw; std::string key; bool hidden=false; };
    std::vector<Line> lines;
    std::string_view text=raw;
    for(size_t start=0;;){
        size_t end=text.find('\n',start);
        auto line=text.substr(start,end==text.npos?end:end-start);
        lines.push_back({line,plain(line)});
        if(end==text.npos)break;
        start=end+1;
    }
    bool changed=false, useful=false, gap=false;
    for(size_t i=0;i<lines.size();i++){
        auto &line=lines[i];
        if (line.hidden) continue;
        if (isApproachHint(line.key)) line.hidden=true;
        else if(i+1<lines.size() && isApproachHint(line.key+" "+lines[i+1].key)) {
            line.hidden=true;lines[i+1].hidden=true;
        } else if(line.key=="используйте /buybiz") {
            line.hidden=std::any_of(lines.begin(),lines.end(),[](const Line &l){
                return l.key.find("магазин")!=l.key.npos || l.key.find("24/7")!=l.key.npos;
            }) || nearShop();
        }
        changed|=line.hidden;
        if(!line.hidden && !line.key.empty() && line.key.rfind("[id ",0)!=0)useful=true;
    }
    if(!changed)return false;
    // A detached instruction has no world caption of its own. Suppress its orphan ID too.
    if(!useful)return true;
    for(const auto &line:lines) {
        if(line.hidden)continue;
        if(line.key.empty()){gap=!result.empty();continue;}
        if(!result.empty())result+=gap?"\n\n":"\n";
        result.append(line.raw);
        gap=false;
    }
    return true;
}

}
