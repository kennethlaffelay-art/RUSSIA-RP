// Derived from frozen lighting_transform.cpp 66ec3195cd7730bdb2a581deedfdf811229427c1b16880c0cbaeef56f6be6d40; isolated skin path.
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include <algorithm>
#include <cctype>
#include <vector>

namespace rrp::materials {
namespace skinned_multi_detail {
struct Token {std::string text;size_t begin,end;};
using Tokens=std::vector<Token>;
bool lex(const std::string& source,Tokens& tokens) {
    if(source.size()>65536||source.find('\0')!=std::string::npos)return false;
    for(size_t p=0;p<source.size();) {
        if(std::isspace(static_cast<unsigned char>(source[p]))){++p;continue;}
        if(p+1<source.size()&&source[p]=='/'&&source[p+1]=='/') {
            p=source.find('\n',p+2);if(p==std::string::npos)break;continue;
        }
        if(p+1<source.size()&&source[p]=='/'&&source[p+1]=='*') {
            p=source.find("*/",p+2);if(p==std::string::npos)return false;p+=2;continue;
        }
        const size_t start=p;const auto c=static_cast<unsigned char>(source[p]);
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
// Only this one numeric uniform-array bound is parameterized. The compiled
// original shader remains the authoritative GPU budget/validity gate.
bool canonicalBones(Tokens& tokens) {
    unsigned found=0;
    for(size_t n=0;n+8<tokens.size();n++) {
        if(tokens[n].text!="uniform"||tokens[n+1].text!="highp"||tokens[n+2].text!="vec4"||tokens[n+3].text!="Bones"||tokens[n+4].text!="["||tokens[n+6].text!="]"||tokens[n+7].text!=";")continue;
        const auto& text=tokens[n+5].text;
        if(text.empty()||text.size()>3||text.front()=='0'||!std::all_of(text.begin(),text.end(),[](char c){return c>='0'&&c<='9';}))return false;
        unsigned value=0;for(char c:text)value=value*10+unsigned(c-'0');
        if(value<3||value>768||value%3)return false;
        tokens[n+5].text="96";++found;
    }
    return found==1;
}
bool known(const Tokens& input,const Tokens& f) {
    Tokens v=input;if(!canonicalBones(v))return false;
    struct Pair {Tokens v,f;};
    static const std::vector<Pair> profiles=[](){
        std::vector<Pair> result;
        for(const auto& source:knownSkinPairs){Pair p;if(!lex(source.vertex,p.v)||!lex(source.fragment,p.f)||!canonicalBones(p.v))return std::vector<Pair>{};result.push_back(std::move(p));}
        return result;
    }();
    for(const auto& p:profiles)if(equal(v,p.v)&&equal(f,p.f))return true;
    return false;
}
bool unique(const Tokens& source,const std::string& pattern,size_t& begin,size_t& end) {
    Tokens p;if(!lex(pattern,p)||p.empty())return false;unsigned matches=0;
    for(size_t i=0;i+p.size()<=source.size();++i) {
        bool same=true;for(size_t j=0;j<p.size();++j)if(source[i+j].text!=p[j].text){same=false;break;}
        if(same){begin=source[i].begin;end=source[i+p.size()-1].end;++matches;}
    }
    return matches==1;
}
unsigned varyingCount(const Tokens& source) {
    // Full source equality above limits this to captured non-array declarations.
    unsigned n=0;for(const auto& t:source)n+=t.text=="varying";return n;
}
struct Edit {size_t begin,end;std::string replacement;};
std::string edited(std::string source,std::vector<Edit> edits) {
    std::sort(edits.begin(),edits.end(),[](const Edit& a,const Edit& b){return a.begin>b.begin;});
    for(const auto& edit:edits)source.replace(edit.begin,edit.end-edit.begin,edit.replacement);
    return source;
}
}

bool makeSkinnedMultiDirectionalCandidate(const std::string& vertex,const std::string& fragment,unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace skinned_multi_detail;
    reason="unknown-skinned-multi-directional-profile";
    Tokens v,f;if(!lex(vertex,v)||!lex(fragment,f)||!known(v,f))return false;
    const bool three=std::any_of(v.begin(),v.end(),[](const Token& t){return t.text=="DirLight3Direction";});
    const unsigned required=std::max(varyingCount(v),varyingCount(f));
    if(required>maxVaryingVectors){reason="varying-budget";return false;}
    size_t vn0,vn1,ve0,ve1,vl0,vl1,vs0,vs1,vd0,vd1,fs0,fs1,fd0,fd1,fm0,fm1,fc0,fc1,fe0,fe1,fl0,fl1;
    const std::string environment=
        "vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);";
    std::string lighting=
        "vec3 ambEmissLight=vec3(0.0,0.0,0.0);vec3 diffColor=vec3(0.0,0.0,0.0);"
        "ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;"
        "diffColor+=(max(dot(DirLightDirection,WorldNormal),0.0)+max(dot(DirBackLightDirection,WorldNormal),0.0))*DirLightDiffuseColor;diffColor*=MaterialDiffuse.xyz;"
        "Out_Color=vec4(ambEmissLight+diffColor,MaterialAmbient.w*GlobalColor.w);Out_Color=clamp(Out_Color,0.0,1.0);"
        "float s=max(pow(max(dot(r,DirLightDirection),0.),10.0),0.0)*EnvMapCoefficient*2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);";
    std::string extra="diffColor+=max(dot(DirLight2Direction,WorldNormal),0.0)*DirLight2DiffuseColor;";
    if(three)extra+="diffColor+=max(dot(DirLight3Direction,WorldNormal),0.0)*DirLight3DiffuseColor;";
    lighting.insert(lighting.find("diffColor*=MaterialDiffuse.xyz;"),extra);
    const bool wrapped=vertex.find("float rrWrap(")!=std::string::npos;
    if(wrapped) {
        const std::string diffuse="max(dot(DirLightDirection,WorldNormal),0.0)";
        const std::string color="Out_Color=clamp(Out_Color,0.0,1.0);";
        lighting.replace(lighting.find(diffuse),diffuse.size(),"rrWrap(dot(DirLightDirection,WorldNormal))");
        lighting.replace(lighting.find(color),color.size(),"Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));");
    }
    const std::string envSample="fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);";
    const std::string normalDecl="varying highp vec3 rrpS_Normal;";
    const std::string viewDecl="varying highp vec3 rrpS_View;";
    if(!unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));",vn0,vn1)||
       !unique(v,environment,ve0,ve1)||!unique(v,lighting,vl0,vl1)||
       !unique(v,"varying lowp vec3 Out_Spec;",vs0,vs1)||!unique(v,"varying mediump vec3 vE;",vd0,vd1)||
       !unique(f,"varying lowp vec3 Out_Spec;",fs0,fs1)||!unique(f,"varying mediump vec3 vE;",fd0,fd1)||
       !unique(f,"void main(){",fm0,fm1)||!unique(f,envSample,fe0,fe1)||!unique(f,"fcolor.xyz+=Out_Spec;",fl0,fl1))return false;
    std::string colorUse;
    if(unique(f,"fcolor=Out_Color;",fc0,fc1))colorUse="fcolor=rrpS_Color;";
    else if(unique(f,"fcolor*=Out_Color;",fc0,fc1))colorUse="fcolor*=rrpS_Color;";
    else return false;
    std::string uniforms=
        "\nuniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;"
        "uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;"
        "uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;\n";
    uniforms+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\n";
    if(three)uniforms+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\n";
    if(wrapped)uniforms+=
        "highp float rrpS_Wrap(highp float d){return max((d+.30)/1.30,0.);}\n"
        "highp vec3 rrpS_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}\n";
    const std::string primaryResponse=wrapped?"rrpS_Wrap(dot(DirLightDirection,rrpS_N))":"max(dot(DirLightDirection,rrpS_N),0.)";
    const std::string diffuseResponse="("+primaryResponse+"+max(dot(DirBackLightDirection,rrpS_N),0.))";
    const std::string colorResponse=wrapped?"rrpS_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D)":"clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpS_D,0.,1.)";
    std::string secondary="rrpS_D+=max(dot(DirLight2Direction,rrpS_N),0.)*DirLight2DiffuseColor;";
    if(three)secondary+="rrpS_D+=max(dot(DirLight3Direction,rrpS_N),0.)*DirLight3DiffuseColor;";
    const std::string mainPrefix=
        "highp vec3 rrpS_N=rrpS_Normal;highp float rrpS_NS=max(max(abs(rrpS_N.x),abs(rrpS_N.y)),abs(rrpS_N.z));"
        "if(rrpS_NS>0.){rrpS_N/=rrpS_NS;rrpS_N*=inversesqrt(dot(rrpS_N,rrpS_N));}"
        "highp vec3 rrpS_V=rrpS_View;highp float rrpS_VS=max(max(abs(rrpS_V.x),abs(rrpS_V.y)),abs(rrpS_V.z));"
        "if(rrpS_VS>0.){rrpS_V/=rrpS_VS;rrpS_V*=inversesqrt(dot(rrpS_V,rrpS_V));}"
        "highp vec3 rrpS_R=reflect(rrpS_V,rrpS_N);"
        "highp float rrpS_F=clamp(1.-abs(dot(rrpS_V,rrpS_N)),0.,1.);rrpS_F=.31+.69*rrpS_F*rrpS_F;"
        "highp vec3 rrpS_D="+diffuseResponse+"*DirLightDiffuseColor;"+secondary+"rrpS_D*=MaterialDiffuse.xyz;"
        "lowp vec4 rrpS_Color=vec4("+colorResponse+",Out_Color.a);"
        "highp float rrpS_S=max(pow(max(dot(rrpS_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;"
        "lowp vec3 rrpS_Spec=DirLightDiffuseColor*rrpS_S/(.72+rrpS_S);";
    Candidate candidate;
    candidate.vertex=edited(vertex,{
        {vn0,vn1,"vec3 WorldNormal=mat3(ObjMatrix)*(Normal*mat3(Btl));float rrpS_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpS_NS>0.){WorldNormal/=rrpS_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}"},
        {ve0,ve1,"rrpS_Normal=WorldNormal;rrpS_View=WorldPos.xyz-CameraPosition.xyz;"},
        {vl0,vl1,"Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));"},
        {vs0,vs1,viewDecl},{vd0,vd1,normalDecl},
    });
    candidate.fragment=edited(fragment,{
        {fs0,fs1,viewDecl+uniforms},{fd0,fd1,normalDecl},{fm1,fm1,mainPrefix},
        {fc0,fc1,colorUse},{fe0,fe1,"highp vec2 rrpS_UV=.5+.49*rrpS_R.xy*inversesqrt(max(.015,2.+2.*rrpS_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpS_UV).rgb,EnvMapCoefficient*rrpS_F);"},
        {fl0,fl1,"fcolor.xyz+=rrpS_Spec;"},
    });
    candidate.varyingVectors=required;
    out=std::move(candidate);reason="skinned-multi-directional-candidate-ready";return true;
}
}
