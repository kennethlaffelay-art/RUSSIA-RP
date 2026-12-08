#include "gradient_transform.h"
#include "known_gradient_profile.h"
#include <cctype>
#include <vector>

namespace rrp::materials {
namespace gradient_detail {
using Tokens=std::vector<std::string>;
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
        tokens.push_back(source.substr(start,p-start));if(tokens.size()>16384)return false;
    }
    return true;
}
const char* fragment=R"RRP_G(#version 100
#extension GL_OES_standard_derivatives : require
precision mediump float;
varying lowp vec4 Out_Color;
varying highp vec3 rrpG_Color;
highp float rrpG_Bayer() {
    highp vec2 p=mod(floor(gl_FragCoord.xy),4.);
    highp vec2 lo=mod(p,2.);highp vec2 hi=floor(p*.5);
    highp float b0=2.*lo.x+3.*lo.y-4.*lo.x*lo.y;
    highp float b1=2.*hi.x+3.*hi.y-4.*hi.x*hi.y;
    return ((4.*b0+b1+.5)/16.-.5)/255.;
}
void main() {
    // Keep the original alpha and all non-gradient channels on their exact path.
    lowp vec4 fcolor;fcolor=Out_Color;
    highp vec3 rgb=rrpG_Color;
    highp vec3 active=step(vec3(1.e-6),fwidth(rgb));
    highp vec3 interior=step(vec3(1.e-8),rgb)*step(vec3(1.e-8),vec3(1.)-rgb);
    highp vec3 gradient=clamp(rgb+rrpG_Bayer()*interior,0.,1.);
    gl_FragColor=vec4(mix(fcolor.rgb,gradient,active),fcolor.a);
}
)RRP_G";
}
bool gradientDerivativesSupported(const std::string& version,const std::string& extensions) {
    constexpr const char* prefix="OpenGL ES ";
    if(version.size()>1024||version.find('\0')!=std::string::npos||version.rfind(prefix,0)!=0)return false;
    size_t i=10;unsigned major=0,digits=0;
    while(i<version.size()&&std::isdigit(static_cast<unsigned char>(version[i]))) {
        if(++digits>2)return false;major=major*10+unsigned(version[i++]-'0');
    }
    if(digits==0||i>=version.size()||version[i++]!='.')return false;
    digits=0;
    while(i<version.size()&&std::isdigit(static_cast<unsigned char>(version[i]))){++i;if(++digits>2)return false;}
    if(digits==0)return false;
    // ANGLE and some vendors expose numeric patch components, e.g.3.0.0.
    // Keep the accepted suffix bounded and retain the original core/EXT gate.
    unsigned patches=0;
    while(i<version.size()&&version[i]=='.') {
        if(++patches>2)return false;
        ++i;digits=0;
        while(i<version.size()&&std::isdigit(static_cast<unsigned char>(version[i]))) {
            ++i;if(++digits>8)return false;
        }
        if(digits==0)return false;
    }
    if(i<version.size()&&!std::isspace(static_cast<unsigned char>(version[i]))&&version[i]!='(')return false;
    if(major>=3)return true;
    if(major!=2||extensions.size()>65536||extensions.find('\0')!=std::string::npos)return false;
    for(size_t p=0;p<extensions.size();) {
        while(p<extensions.size()&&std::isspace(static_cast<unsigned char>(extensions[p])))++p;
        const size_t start=p;while(p<extensions.size()&&!std::isspace(static_cast<unsigned char>(extensions[p])))++p;
        if(extensions.compare(start,p-start,"GL_OES_standard_derivatives")==0)return true;
    }
    return false;
}
bool makeGradientCandidate(const std::string& vertex,const std::string& fragment,
                           unsigned maxVaryingVectors,Candidate& out,const char*& reason) {
    using namespace gradient_detail;
    reason="unknown-gradient-profile";Tokens v,f,knownV,knownF;
    if(!lex(vertex,v)||!lex(fragment,f)||!lex(originalVertex,knownV)||!lex(originalFragment,knownF)||v!=knownV||f!=knownF)return false;
    if(maxVaryingVectors<2){reason="varying-budget";return false;}
    Candidate candidate;candidate.vertex=candidateVertex;candidate.fragment=gradient_detail::fragment;candidate.varyingVectors=2;
    out=std::move(candidate);reason="gradient-candidate-ready";return true;
}
}
