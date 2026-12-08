#include "multi_transform.h"
#include "known_multi_profiles.h"
#include <algorithm>
#include <cctype>
#include <vector>

namespace rrp::materials {
namespace multi_detail {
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

bool makeMultiDirectionalCandidate(const std::string& vertex,const std::string& fragment,unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace multi_detail;
    reason="unknown-multi-directional-profile";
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
        "diffColor+=max(dot(DirLightDirection,WorldNormal),0.0)*DirLightDiffuseColor;diffColor*=MaterialDiffuse.xyz;"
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
    const std::string normalDecl="varying highp vec3 rrpL_Normal;";
    const std::string viewDecl="varying highp vec3 rrpL_View;";
    if(!unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);",vn0,vn1)||
       !unique(v,environment,ve0,ve1)||!unique(v,lighting,vl0,vl1)||
       !unique(v,"varying lowp vec3 Out_Spec;",vs0,vs1)||!unique(v,"varying mediump vec3 vE;",vd0,vd1)||
       !unique(f,"varying lowp vec3 Out_Spec;",fs0,fs1)||!unique(f,"varying mediump vec3 vE;",fd0,fd1)||
       !unique(f,"void main(){",fm0,fm1)||!unique(f,envSample,fe0,fe1)||!unique(f,"fcolor.xyz+=Out_Spec;",fl0,fl1))return false;
    std::string colorUse;
    if(unique(f,"fcolor=Out_Color;",fc0,fc1))colorUse="fcolor=rrpL_Color;";
    else if(unique(f,"fcolor*=Out_Color;",fc0,fc1))colorUse="fcolor*=rrpL_Color;";
    else return false;
    std::string uniforms=
        "\nuniform lowp vec3 AmbientLightColor;uniform lowp vec4 MaterialEmissive;"
        "uniform lowp vec4 MaterialAmbient;uniform lowp vec4 MaterialDiffuse;"
        "uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;\n";
    uniforms+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\n";
    if(three)uniforms+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\n";
    if(wrapped)uniforms+=
        "highp float rrpL_Wrap(highp float d){return max((d+.12)/1.12,0.);}\n"
        "highp vec3 rrpL_Shoulder(highp vec3 c){highp vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);}\n";
    const std::string diffuseResponse=wrapped?"rrpL_Wrap(dot(DirLightDirection,rrpL_N))":"max(dot(DirLightDirection,rrpL_N),0.)";
    const std::string colorResponse=wrapped?"rrpL_Shoulder(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpL_D)":"clamp(AmbientLightColor*MaterialAmbient.rgb*.94+MaterialEmissive.rgb+rrpL_D,0.,1.)";
    std::string secondary="rrpL_D+=max(dot(DirLight2Direction,rrpL_N),0.)*DirLight2DiffuseColor;";
    if(three)secondary+="rrpL_D+=max(dot(DirLight3Direction,rrpL_N),0.)*DirLight3DiffuseColor;";
    const std::string mainPrefix=
        "highp vec3 rrpL_N=rrpL_Normal;highp float rrpL_NS=max(max(abs(rrpL_N.x),abs(rrpL_N.y)),abs(rrpL_N.z));"
        "if(rrpL_NS>0.){rrpL_N/=rrpL_NS;rrpL_N*=inversesqrt(dot(rrpL_N,rrpL_N));}"
        "highp vec3 rrpL_V=rrpL_View;highp float rrpL_VS=max(max(abs(rrpL_V.x),abs(rrpL_V.y)),abs(rrpL_V.z));"
        "if(rrpL_VS>0.){rrpL_V/=rrpL_VS;rrpL_V*=inversesqrt(dot(rrpL_V,rrpL_V));}"
        "highp vec3 rrpL_R=reflect(rrpL_V,rrpL_N);"
        "highp float rrpL_F=clamp(1.-abs(dot(rrpL_V,rrpL_N)),0.,1.);rrpL_F=.31+.69*rrpL_F*rrpL_F;"
        "highp vec3 rrpL_D="+diffuseResponse+"*DirLightDiffuseColor;"+secondary+"rrpL_D*=MaterialDiffuse.xyz;"
        "lowp vec4 rrpL_Color=vec4("+colorResponse+",Out_Color.a);"
        "highp float rrpL_S=max(pow(max(dot(rrpL_R,DirLightDirection),0.),10.0),0.)*EnvMapCoefficient*2.0;"
        "lowp vec3 rrpL_Spec=DirLightDiffuseColor*rrpL_S/(.72+rrpL_S);";
    Candidate candidate;
    candidate.vertex=edited(vertex,{
        {vn0,vn1,"vec3 WorldNormal=mat3(ObjMatrix)*Normal;float rrpL_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpL_NS>0.){WorldNormal/=rrpL_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}"},
        {ve0,ve1,"rrpL_Normal=WorldNormal;rrpL_View=WorldPos.xyz-CameraPosition.xyz;"},
        {vl0,vl1,"Out_Color=vec4(0.,0.,0.,clamp(MaterialAmbient.w*GlobalColor.w,0.,1.));"},
        {vs0,vs1,viewDecl},{vd0,vd1,normalDecl},
    });
    candidate.fragment=edited(fragment,{
        {fs0,fs1,viewDecl+uniforms},{fd0,fd1,normalDecl},{fm1,fm1,mainPrefix},
        {fc0,fc1,colorUse},{fe0,fe1,"highp vec2 rrpL_UV=.5+.49*rrpL_R.xy*inversesqrt(max(.015,2.+2.*rrpL_R.z));fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpL_UV).rgb,EnvMapCoefficient*rrpL_F);"},
        {fl0,fl1,"fcolor.xyz+=rrpL_Spec;"},
    });
    candidate.varyingVectors=required;
    out=std::move(candidate);reason="multi-directional-candidate-ready";return true;
}
}
