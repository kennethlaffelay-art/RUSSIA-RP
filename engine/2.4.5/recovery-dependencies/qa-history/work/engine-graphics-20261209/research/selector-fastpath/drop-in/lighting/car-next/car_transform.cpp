#include "car_transform.h"
#include "known_car_profiles.h"
#include <algorithm>
#include <cctype>
#include <vector>

namespace rrp::materials {
namespace car_detail {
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
bool necessary(const Tokens& tokens) {
    bool primary=false,environment=false,bones=false,reflection=false,vertexRGB=false;
    for(size_t i=0;i<tokens.size();++i){const auto& t=tokens[i].text;primary|=t=="DirLightDirection";environment|=t=="EnvMapCoefficient";bones|=t=="Bones";reflection|=t=="Out_Refl";vertexRGB|=t=="GlobalColor"&&i+2<tokens.size()&&tokens[i+1].text=="."&&tokens[i+2].text=="xyz";}
    (void)primary;(void)reflection;(void)vertexRGB;return reflection&&environment&&!bones;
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

bool makeCarReflectionCandidate(const std::string& vertex,const std::string& fragment,
                                unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace car_detail;
    reason="unknown-car-reflection-profile";
    Tokens v,f;
    if(!lex(vertex,v)||!lex(fragment,f)||(!rawKnown(vertex,fragment)&&(!necessary(v)||!known(v,f))))return false;
    const bool wrapped=vertex.find("float rrWrap(")!=std::string::npos;
    const bool coat=fragment.find("vec3 rrCoat(")!=std::string::npos;
    const bool second=vertex.find("DirLight2Direction")!=std::string::npos;
    const bool third=vertex.find("DirLight3Direction")!=std::string::npos;
    const bool fog=vertex.find("Out_FogAmt")!=std::string::npos;
    const unsigned required=4u+unsigned(fog);
    if(required>maxVaryingVectors){reason="varying-budget";return false;}
    std::vector<Edit> ve,fe;
    auto replace=[&](const Tokens& source,std::vector<Edit>& edits,
                     const std::string& oldText,const std::string& newText)->bool {
        size_t begin,end;if(!unique(source,oldText,begin,end))return false;
        edits.push_back({begin,end,newText});return true;
    };
    const std::string legacyEnvironment=
        "vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;F=1.-abs(dot(r,WorldNormal));"
        "F=.31+.69*F*F;r=reflect(r,WorldNormal);Out_Refl=vec4(r,F);";
    const std::string coatEnvironment=
        "vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;F=1.-abs(dot(r,WorldNormal));"
        "F=.31+.69*F*F;r=reflect(r,WorldNormal);"
        "Out_Refl=vec4((WorldPos.xyz-CameraPosition.xyz)*.015625,F);rrN=WorldNormal;";
    const std::string primary=wrapped?"rrWrap(dot(DirLightDirection,WorldNormal))":"max(dot(DirLightDirection,WorldNormal),0.0)";
    std::string lighting=
        "vec3 ambEmissLight=vec3(0.0,0.0,0.0);vec3 diffColor=vec3(0.0,0.0,0.0);"
        "ambEmissLight=AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb;"
        "diffColor+="+primary+"*DirLightDiffuseColor;";
    if(second)lighting+="diffColor+=max(dot(DirLight2Direction,WorldNormal),0.0)*DirLight2DiffuseColor;";
    if(third)lighting+="diffColor+=max(dot(DirLight3Direction,WorldNormal),0.0)*DirLight3DiffuseColor;";
    lighting+="diffColor*=MaterialDiffuse.xyz;Out_Color=vec4(ambEmissLight+diffColor,MaterialAmbient.w*GlobalColor.w);";
    lighting+=wrapped?"Out_Color=vec4(rrShoulder(Out_Color.rgb),clamp(Out_Color.a,0.,1.));":"Out_Color=clamp(Out_Color,0.0,1.0);";
    lighting+="float s=max(pow(max(dot(r,DirLightDirection),0.),10.0),0.0)*EnvMapCoefficient*2.0;Out_Spec=DirLightDiffuseColor*s/(.72+s);";
    const std::string normalDecl="varying highp vec3 rrpL_Normal;";
    const std::string viewDecl="varying highp vec3 rrpL_View;";
    const std::string normal=
        "vec3 WorldNormal=mat3(ObjMatrix)*Normal;float rrpL_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));"
        "if(rrpL_NS>0.){WorldNormal/=rrpL_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}";
    if(!replace(v,ve,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);",normal)||
       !replace(v,ve,coat?coatEnvironment:legacyEnvironment,"rrpL_Normal=WorldNormal;rrpL_View=WorldPos.xyz-CameraPosition.xyz;")||
       !replace(v,ve,lighting,"Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));")||
       !replace(v,ve,"varying lowp vec3 Out_Spec;",normalDecl)||
       !replace(v,ve,"varying mediump vec4 Out_Refl;",viewDecl)||
       !replace(f,fe,"varying mediump vec4 Out_Refl;",viewDecl))return false;
    if(coat&&(!replace(v,ve,"varying mediump vec3 rrN;","")||
              !replace(f,fe,"varying mediump vec3 rrN;","")))return false;
    std::string uniforms=
        "\nuniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;"
        "uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;"
        "uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;\n";
    if(second)uniforms+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\n";
    if(third)uniforms+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\n";
    if(wrapped)uniforms+=
        "highp float rrpL_Wrap(highp float d){return max((d+.12)/1.12,0.);}\n"
        "highp vec3 rrpL_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}\n";
    if(!replace(f,fe,"varying lowp vec3 Out_Spec;",normalDecl+uniforms))return false;
    std::string mainPrefix=
        "highp vec3 rrpL_N=rrpL_Normal;highp float rrpL_NS=max(max(abs(rrpL_N.x),abs(rrpL_N.y)),abs(rrpL_N.z));"
        "if(rrpL_NS>0.){rrpL_N/=rrpL_NS;rrpL_N*=inversesqrt(dot(rrpL_N,rrpL_N));}"
        "highp vec3 rrpL_V=rrpL_View;highp float rrpL_VS=max(max(abs(rrpL_V.x),abs(rrpL_V.y)),abs(rrpL_V.z));"
        "if(rrpL_VS>0.){rrpL_V/=rrpL_VS;rrpL_V*=inversesqrt(dot(rrpL_V,rrpL_V));}"
        "highp vec3 rrpL_R=reflect(rrpL_V,rrpL_N);";
    if(!coat)mainPrefix+=
        "highp float rrpL_F=1.-abs(dot(rrpL_V,rrpL_N));rrpL_F=.31+.69*rrpL_F*rrpL_F;";
    mainPrefix+=std::string("highp vec3 rrpL_D=")+
        (wrapped?"rrpL_Wrap(dot(DirLightDirection,rrpL_N))":"max(dot(DirLightDirection,rrpL_N),0.)")+"*DirLightDiffuseColor;";
    if(second)mainPrefix+="rrpL_D+=max(dot(DirLight2Direction,rrpL_N),0.)*DirLight2DiffuseColor;";
    if(third)mainPrefix+="rrpL_D+=max(dot(DirLight3Direction,rrpL_N),0.)*DirLight3DiffuseColor;";
    mainPrefix+="rrpL_D*=MaterialDiffuse.xyz;lowp vec4 rrpL_Color=vec4(";
    mainPrefix+=wrapped?
        "rrpL_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpL_D)":
        "clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpL_D,0.,1.)";
    mainPrefix+=
        ",Out_Color.a);highp float rrpL_S=max(pow(max(dot(rrpL_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;"
        "lowp vec3 rrpL_Spec=DirLightDiffuseColor*rrpL_S/(.72+rrpL_S);";
    size_t mainBegin,mainEnd;if(!unique(f,"void main(){",mainBegin,mainEnd))return false;
    fe.push_back({mainEnd,mainEnd,mainPrefix});
    if(!replace(f,fe,"fcolor*=Out_Color;","fcolor*=rrpL_Color;")||
       !replace(f,fe,"fcolor.xyz+=Out_Spec;","fcolor.xyz+=rrpL_Spec;"))return false;
    if(coat) {
        // rrCoat and rrUnit remain byte-identical. Their threshold and scaled-view
        // convention are retained; they are independent of primary specular.
        if(!replace(f,fe,
            "vec3 n=rrUnit(rrN),v=rrUnit(Out_Refl.xyz),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);",
            "vec3 n=rrUnit(rrpL_Normal),v=rrUnit(rrpL_View*.015625),q=reflect(v,n);float face=1.-clamp(abs(dot(n,v)),0.,1.);"))return false;
    }else{
        if(!replace(f,fe,"vec3 q=normalize(Out_Refl.xyz);","vec3 q=rrpL_R;")||
           !replace(f,fe,"fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-.6*fcolor.g)*Out_Refl.w,0.,.9);",
                         "fcolor.rgb+=(env.rgb-fcolor.rgb)*clamp(EnvMapCoefficient*(1.6-.6*fcolor.g)*rrpL_F,0.,.9);"))return false;
    }
    Candidate candidate;candidate.vertex=edited(vertex,std::move(ve));candidate.fragment=edited(fragment,std::move(fe));
    Tokens cv,cf;if(!lex(candidate.vertex,cv)||!lex(candidate.fragment,cf)||
       varyingCount(cv)!=required||varyingCount(cf)!=required)return false;
    candidate.varyingVectors=required;out=std::move(candidate);reason="car-reflection-candidate-ready";return true;
}
}
