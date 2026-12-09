#include "material_transform.h"
#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <vector>

namespace rrp::materials {
namespace {
struct Token { std::string text; size_t begin, end; };
using Tokens=std::vector<Token>;
bool lex(const std::string& s, Tokens& out) {
    if(s.size()>65536 || s.find('\0')!=std::string::npos) return false;
    for(size_t p=0;p<s.size();) {
        if(std::isspace(static_cast<unsigned char>(s[p]))){++p;continue;}
        if(p+1<s.size() && s[p]=='/' && s[p+1]=='/') {
            p=s.find('\n',p+2);if(p==std::string::npos)break;continue;
        }
        if(p+1<s.size() && s[p]=='/' && s[p+1]=='*') {
            p=s.find("*/",p+2);if(p==std::string::npos)return false;p+=2;continue;
        }
        size_t b=p;
        const auto c=static_cast<unsigned char>(s[p]);
        if(std::isalpha(c)||c=='_') {
            while(++p<s.size() && (std::isalnum(static_cast<unsigned char>(s[p]))||s[p]=='_')){}
        } else if(std::isdigit(c) || (c=='.' && p+1<s.size() && std::isdigit(static_cast<unsigned char>(s[p+1])))) {
            ++p;while(p<s.size()) {
                const char n=s[p];
                if(std::isalnum(static_cast<unsigned char>(n))||n=='.'||n=='_'){++p;continue;}
                if((n=='+'||n=='-')&&p>b&&(s[p-1]=='e'||s[p-1]=='E')){++p;continue;}
                break;
            }
        } else { if(c=='\"'||c=='\'')return false;++p; }
        out.push_back({s.substr(b,p-b),b,p});
    }
    return out.size()<=16384;
}
bool unique(const Tokens& source,const std::string& pattern,size_t& begin,size_t& end) {
    Tokens p;if(!lex(pattern,p)||p.empty())return false;
    unsigned found=0;
    for(size_t i=0;i+p.size()<=source.size();++i) {
        bool same=true;for(size_t j=0;j<p.size();++j)if(source[i+j].text!=p[j].text){same=false;break;}
        if(same){begin=source[i].begin;end=source[i+p.size()-1].end;++found;}
    }
    return found==1;
}
bool has(const Tokens& t,const char* s) {for(const auto& x:t)if(x.text==s)return true;return false;}
bool varyingBudget(const Tokens& t,unsigned& total) {
    total=0;
    for(size_t i=0;i<t.size();++i) {
        if(t[i].text!="varying")continue;
        size_t j=i+1;if(j<t.size()&&(t[j].text=="mediump"||t[j].text=="highp"||t[j].text=="lowp"))++j;
        if(j>=t.size())return false;
        const auto type=t[j++].text;
        unsigned rows=type=="mat2"?2:type=="mat3"?3:type=="mat4"?4:1;
        if(type!="float"&&type!="vec2"&&type!="vec3"&&type!="vec4"&&type!="mat2"&&type!="mat3"&&type!="mat4")return false;
        if(j>=t.size())return false;
        ++j; // exactly one identifier, no comma declarations
        unsigned count=1;
        if(j<t.size()&&t[j].text=="[") {
            if(j+2>=t.size()||t[j+2].text!="]")return false;
            const auto& n=t[j+1].text;
            if(n.empty()||n.size()>3||!std::all_of(n.begin(),n.end(),[](char c){return c>='0'&&c<='9';}))return false;
            count=static_cast<unsigned>(std::strtoul(n.c_str(),nullptr,10));j+=3;
            if(!count||count>128)return false;
        }
        if(j>=t.size()||t[j].text!=";")return false;
        total+=rows*count;if(total>128)return false;i=j;
    }
    return true;
}
struct Edit {size_t begin,end;std::string replacement;};
std::string edited(std::string s,std::vector<Edit> edits) {
    std::sort(edits.begin(),edits.end(),[](const Edit& a,const Edit& b){return a.begin>b.begin;});
    for(const auto& e:edits)s.replace(e.begin,e.end-e.begin,e.replacement);
    return s;
}
}
bool makeCandidate(const std::string& vertex,const std::string& fragment,unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    reason="unknown-source-profile";
    Tokens v,f;if(!lex(vertex,v)||!lex(fragment,f))return false;
    if(has(v,"define")||has(f,"define")||
       vertex.find("rrpM_")!=std::string::npos||fragment.find("rrpM_")!=std::string::npos||
       has(v,"Out_Refl")||has(f,"Out_Refl")||has(v,"gl_VertexID")||has(v,"300")||has(f,"300"))return false;
    size_t vd0,vd1,fd0,fd1,vb0,vb1,fb0,fb1,n0,n1;
    const std::string decl="varying mediump vec3 vE;";
    const std::string block="vec3 r=normalize(WorldPos.xyz-CameraPosition.xyz);float F;F=1.-abs(dot(r,WorldNormal));F=.31+.69*F*F;r=reflect(r,WorldNormal);vE=vec3(.5+.49*r.xy*inversesqrt(max(.015,2.+2.*r.z)),F);";
    const std::string sample="fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,vE.xy).rgb,EnvMapCoefficient*vE.z);";
    if(!unique(v,decl,vd0,vd1)||!unique(f,decl,fd0,fd1)||!unique(v,block,vb0,vb1)||!unique(f,sample,fb0,fb1))return false;
    std::string normalExpression;
    if(unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*Normal);",n0,n1))normalExpression="mat3(ObjMatrix)*Normal";
    else if(unique(v,"vec3 WorldNormal=normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)));",n0,n1))normalExpression="mat3(ObjMatrix)*(Normal*mat3(Btl))";
    else return false;
    // vE must have exactly the known declaration/write and sample uses. Avoid
    // changing a semantic shared by any additional, unrecognised branch.
    unsigned vc=0,fc=0;for(const auto& t:v)vc+=t.text=="vE";for(const auto& t:f)fc+=t.text=="vE";
    if(vc!=2||fc!=3)return false;
    for(const auto& t:v)if((t.text=="r"||t.text=="F")&&(t.begin<vb0||t.end>vb1))return false;
    // Existing billboard normal is intentionally non-unit (.85); do not change it.
    if(vertex.find("0.0001")!=std::string::npos)return false;
    unsigned vv=0,fv=0;
    if(!varyingBudget(v,vv)||!varyingBudget(f,fv)){reason="unsupported-varying-declaration";return false;}
    const auto required=std::max(vv,fv)+1;
    if(maxVaryingVectors<required){reason="varying-budget";return false;}
    const auto newDecl=decl+"\nvarying highp vec3 rrpM_View;\n";
    const auto newNormal="vec3 WorldNormal="+normalExpression+";float rrpM_NS=max(max(abs(WorldNormal.x),abs(WorldNormal.y)),abs(WorldNormal.z));if(rrpM_NS>0.){WorldNormal/=rrpM_NS;WorldNormal*=inversesqrt(dot(WorldNormal,WorldNormal));}";
    const std::string newBlock="vE=WorldNormal;rrpM_View=WorldPos.xyz-CameraPosition.xyz;";
    const std::string newSample=
        "highp vec3 rrpM_N=vE*inversesqrt(max(dot(vE,vE),.0001));"
        "highp vec3 rrpM_V=rrpM_View;highp float rrpM_VS=max(max(abs(rrpM_V.x),abs(rrpM_V.y)),abs(rrpM_V.z));"
        "if(rrpM_VS>0.){rrpM_V/=rrpM_VS;rrpM_V*=inversesqrt(dot(rrpM_V,rrpM_V));}"
        "highp float rrpM_F=clamp(1.-abs(dot(rrpM_V,rrpM_N)),0.,1.);rrpM_F=.31+.69*rrpM_F*rrpM_F;"
        "highp vec3 rrpM_R=reflect(rrpM_V,rrpM_N);"
        "highp vec2 rrpM_UV=.5+.49*rrpM_R.xy*inversesqrt(max(.015,2.+2.*rrpM_R.z));"
        "fcolor.rgb=mix(fcolor.rgb,texture2D(EnvMap,rrpM_UV).rgb,EnvMapCoefficient*rrpM_F);";
    Candidate candidate;
    candidate.vertex=edited(vertex,{{vd0,vd1,newDecl},{vb0,vb1,newBlock},{n0,n1,newNormal}});
    candidate.fragment=edited(fragment,{{fd0,fd1,newDecl},{fb0,fb1,newSample}});
    candidate.varyingVectors=required;
    out=std::move(candidate);reason="candidate-ready";return true;
}
}
