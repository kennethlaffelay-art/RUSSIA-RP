#include "prelit_transform.h"
#include "known_prelit_profiles.h"
#include <algorithm>
#include <cctype>
#include <vector>

namespace rrp::materials {
namespace prelit_detail {
struct Token {std::string text;size_t begin,end;};
using Tokens=std::vector<Token>;
bool lex(const std::string& source,Tokens& tokens) {
    if(source.size()>65536||source.find('\0')!=std::string::npos)return false;
    for(size_t p=0;p<source.size();) {
        const auto c=static_cast<unsigned char>(source[p]);
        if(std::isspace(c)){++p;continue;}
        if(p+1<source.size()&&source[p]=='/'&&source[p+1]=='/') {
            p=source.find('\n',p+2);if(p==std::string::npos)break;continue;
        }
        if(p+1<source.size()&&source[p]=='/'&&source[p+1]=='*') {
            p=source.find("*/",p+2);if(p==std::string::npos)return false;p+=2;continue;
        }
        const size_t start=p;
        if(std::isalpha(c)||c=='_') {
            while(++p<source.size()&&(std::isalnum(static_cast<unsigned char>(source[p]))||source[p]=='_')){}
        }else if(std::isdigit(c)||(c=='.'&&p+1<source.size()&&std::isdigit(static_cast<unsigned char>(source[p+1])))) {
            ++p;while(p<source.size()) {
                const char n=source[p];
                if(std::isalnum(static_cast<unsigned char>(n))||n=='.'||n=='_'){++p;continue;}
                if((n=='+'||n=='-')&&p>start&&(source[p-1]=='e'||source[p-1]=='E')){++p;continue;}
                break;
            }
        }else {if(c=='\"'||c=='\'')return false;++p;}
        tokens.push_back({source.substr(start,p-start),start,p});
        if(tokens.size()>16384)return false;
    }
    return true;
}
bool equal(const Tokens& a,const Tokens& b) {
    return a.size()==b.size()&&std::equal(a.begin(),a.end(),b.begin(),[](const Token& x,const Token& y){return x.text==y.text;});
}
bool necessary(const Tokens& tokens) {
    bool primary=false,environment=false,bones=false,reflection=false,vertexRGB=false;
    for(size_t i=0;i<tokens.size();++i){const auto& t=tokens[i].text;primary|=t=="DirLightDirection";environment|=t=="EnvMapCoefficient";bones|=t=="Bones";reflection|=t=="Out_Refl";vertexRGB|=t=="GlobalColor"&&i+2<tokens.size()&&tokens[i+1].text=="."&&tokens[i+2].text=="xyz";}
    (void)primary;(void)reflection;(void)vertexRGB;return primary&&!environment&&!bones&&vertexRGB;
}
bool rawKnown(const std::string& vertex,const std::string& fragment) {
    for(const auto& source:knownPairs)if(vertex==source.vertex&&fragment==source.fragment)return true;
    return false;
}
bool known(const Tokens& v,const Tokens& f) {
    struct Pair {Tokens v,f;};
    static const std::vector<Pair> profiles=[](){
        std::vector<Pair> result;
        for(const auto& source:knownPairs){Pair p;if(!lex(source.vertex,p.v)||!lex(source.fragment,p.f))return std::vector<Pair>{};result.push_back(std::move(p));}
        return result;
    }();
    for(const auto& p:profiles)if(equal(v,p.v)&&equal(f,p.f))return true;
    return false;
}
bool has(const Tokens& tokens,const char* name) {
    return std::any_of(tokens.begin(),tokens.end(),[&](const Token& t){return t.text==name;});
}
bool unique(const Tokens& source,const std::string& pattern,size_t& begin,size_t& end) {
    Tokens p;if(!lex(pattern,p)||p.empty())return false;unsigned matches=0;
    for(size_t i=0;i+p.size()<=source.size();++i) {
        bool same=true;for(size_t j=0;j<p.size();++j)if(source[i+j].text!=p[j].text){same=false;break;}
        if(same){begin=source[i].begin;end=source[i+p.size()-1].end;++matches;}
    }
    return matches==1;
}
unsigned varyingCount(const Tokens& tokens) {
    unsigned n=0;for(const auto& t:tokens)n+=t.text=="varying";return n;
}
struct Edit {size_t begin,end;std::string replacement;};
std::string edited(std::string source,std::vector<Edit> edits) {
    std::sort(edits.begin(),edits.end(),[](const Edit& a,const Edit& b){return a.begin>b.begin;});
    for(const auto& e:edits)source.replace(e.begin,e.end-e.begin,e.replacement);
    return source;
}
}

bool makePrelitMatteCandidate(const std::string& vertex,const std::string& fragment,unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace prelit_detail;
    reason="unknown-prelit-matte-profile";
    if(vertex.find("rrpD_")!=std::string::npos||fragment.find("rrpD_")!=std::string::npos)return false;
    Tokens v,f;if(!lex(vertex,v)||!lex(fragment,f)||(!rawKnown(vertex,fragment)&&(!necessary(v)||!known(v,f))))return false;
    const unsigned required=std::max(varyingCount(v),varyingCount(f))+3;
    if(required>maxVaryingVectors){reason="varying-budget";return false;}
    const bool wrapped=has(v,"rrWrap"),shoulder=has(v,"rrShoulder");
    const bool second=has(v,"DirLight2Direction"),third=has(v,"DirLight3Direction");
    size_t vn0,vn1,vd0,vd1,fd0,fd1,fm0,fm1,fc0,fc1,vb0,vb1,vg0,vg1;
    if(!unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);",vn0,vn1)||
       !unique(v,"varying lowp vec4 Out_Color;",vd0,vd1)||
       !unique(f,"varying lowp vec4 Out_Color;",fd0,fd1)||
       !unique(f,"void main(){",fm0,fm1)||
       !unique(v,"ambEmissLight=AmbientLightColor*MaterialAmbient.xyz+GlobalColor.xyz*MaterialDiffuse.xyz;",vb0,vb1)||
       !unique(v,"diffColor*=MaterialDiffuse.xyz;",vg0,vg1))return false;
    std::string colorUse;
    if(unique(f,"fcolor=Out_Color;",fc0,fc1))colorUse="fcolor=rrpD_Color;";
    else if(unique(f,"fcolor*=Out_Color;",fc0,fc1))colorUse="fcolor*=rrpD_Color;";
    else return false;
    const std::string normal=
        "vec3 WorldNormal=mat3(ObjMatrix)*Normal;"
        "float rrpD_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));"
        "if(rrpD_NS>0.){WorldNormal/=rrpD_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}"
        "rrpD_Normal=WorldNormal;";
    const std::string varyings="varying highp vec3 rrpD_Normal;varying highp vec3 rrpD_Base;varying highp vec3 rrpD_Gouraud;";
    std::string declarations="\n"+varyings+
        "\nuniform lowp vec4 MaterialDiffuse;uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;\n";
    if(second)declarations+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\n";
    if(third)declarations+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\n";
    if(wrapped)declarations+="highp float rrpD_Wrap(highp float d){return max((d+.12)/1.12,0.);}\n";
    declarations+=shoulder?
        "highp vec3 rrpD_Curve(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}\n":
        "highp vec3 rrpD_Curve(highp vec3 c){return clamp(c,0.,1.);}\n";
    std::string anyLight="any(notEqual(DirLightDiffuseColor,vec3(0.)))";
    if(second)anyLight+="||any(notEqual(DirLight2DiffuseColor,vec3(0.)))";
    if(third)anyLight+="||any(notEqual(DirLight3DiffuseColor,vec3(0.)))";
    const std::string primary=wrapped?"rrpD_Wrap(dot(DirLightDirection,rrpD_N))":"max(dot(DirLightDirection,rrpD_N),0.)";
    std::string main="lowp vec4 rrpD_Color=Out_Color;if("+anyLight+"){"
        "highp vec3 rrpD_N=rrpD_Normal;"
        "highp float rrpD_Scale=max(max(abs(rrpD_N.x),abs(rrpD_N.y)),abs(rrpD_N.z));"
        "if(rrpD_Scale>0.){rrpD_N/=rrpD_Scale;rrpD_N*=inversesqrt(dot(rrpD_N,rrpD_N));}"
        "highp vec3 rrpD_D="+primary+"*DirLightDiffuseColor;";
    if(second)main+="rrpD_D+=max(dot(DirLight2Direction,rrpD_N),0.)*DirLight2DiffuseColor;";
    if(third)main+="rrpD_D+=max(dot(DirLight3Direction,rrpD_N),0.)*DirLight3DiffuseColor;";
    main+="rrpD_D*=MaterialDiffuse.xyz;"
        "highp vec3 rrpD_Delta=rrpD_Curve(rrpD_Base+rrpD_D)-rrpD_Curve(rrpD_Base+rrpD_Gouraud);"
        "rrpD_Color.rgb=clamp(Out_Color.rgb+rrpD_Delta,0.,1.);}";
    Candidate candidate;
    candidate.vertex=edited(vertex,{{vn0,vn1,normal},{vd1,vd1,"\n"+varyings+"\n"},
        {vb1,vb1,"rrpD_Base=ambEmissLight;"},{vg1,vg1,"rrpD_Gouraud=diffColor;"}});
    candidate.fragment=edited(fragment,{{fd1,fd1,declarations},{fm1,fm1,main},{fc0,fc1,colorUse}});
    candidate.varyingVectors=required;
    out=std::move(candidate);reason="prelit-lighting-delta-ready";return true;
}

}
