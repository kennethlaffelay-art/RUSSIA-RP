#include "secondary_specular.h"
#include "secondary_profiles.h"
#include "secondary_sha256.h"
#include <cstring>

namespace rrp::materials {
bool makeSecondarySpecularCandidate(const Candidate& baseline,
        bool fragmentHighpAvailable,Candidate& output,const char*& reason) {
    reason="secondary-specular-unknown-baseline";
    if(!fragmentHighpAvailable){reason="secondary-specular-no-fragment-highp";return false;}
    if(baseline.vertex.empty()||baseline.fragment.empty()||baseline.vertex.size()>65536||
       baseline.fragment.size()>65536||baseline.vertex.find('\0')!=std::string::npos||
       baseline.fragment.find('\0')!=std::string::npos)return false;
    const auto vertexSHA=secondary_detail::sha256(std::vector<uint8_t>(baseline.vertex.begin(),baseline.vertex.end()));
    const auto fragmentSHA=secondary_detail::sha256(std::vector<uint8_t>(baseline.fragment.begin(),baseline.fragment.end()));
    const secondary_detail::KnownBaseline* known=nullptr;
    for(const auto& row:secondary_detail::knownBaselines)
        if(vertexSHA==row.vertexSHA&&fragmentSHA==row.fragmentSHA){known=&row;break;}
    if(!known)return false;
    if(baseline.varyingVectors!=known->varyings){reason="secondary-specular-varying-metadata-mismatch";return false;}
    const std::string prefix=known->skinned?"rrpS_":"rrpL_";
    const std::string marker="fcolor.xyz+="+prefix+"Spec;";
    const auto at=baseline.fragment.find(marker);
    if(at==std::string::npos||baseline.fragment.find(marker,at+marker.size())!=std::string::npos||
       baseline.fragment.find("rrpSS_")!=std::string::npos)return false;
    const bool three=known->lights==3;
    std::string positive="any(greaterThan(DirLight2DiffuseColor,vec3(0.)))";
    if(three)positive+="||any(greaterThan(DirLight3DiffuseColor,vec3(0.)))";
    const std::string n=prefix+"N",r=prefix+"R";
    std::string extra="highp float rrpSS_E=clamp(EnvMapCoefficient,0.,1.);"
        "highp float rrpSS_Coverage=fcolor.a;";
    if(known->alphaModulated)extra+="rrpSS_Coverage*=AlphaModulate;";
    extra+="rrpSS_Coverage=clamp(rrpSS_Coverage,0.,1.);"
        "if(rrpSS_E>0.&&rrpSS_Coverage>0.&&("+positive+")){"
        "highp float rrpSS_W2=clamp(dot("+n+",DirLight2Direction),0.,1.)*pow(clamp(dot("+r+",DirLight2Direction),0.,1.),10.);"
        "highp vec3 rrpSS_Num=max(DirLight2DiffuseColor,vec3(0.))*rrpSS_W2/(1.+rrpSS_W2);";
    if(three)extra+=
        "highp float rrpSS_W3=clamp(dot("+n+",DirLight3Direction),0.,1.)*pow(clamp(dot("+r+",DirLight3Direction),0.,1.),10.);"
        "rrpSS_Num+=max(DirLight3DiffuseColor,vec3(0.))*rrpSS_W3/(1.+rrpSS_W3);";
    extra+="fcolor.rgb+=.25*rrpSS_E*rrpSS_Num*rrpSS_Coverage;}";
    // Keep the entire old primary/diffuse/environment/alpha/fog path intact.
    // Zero secondary RGB, E<=0 or effective coverage<=0 performs no RGB add.
    // Include the existing later AlphaModulate in the NEW term's coverage;
    // leave the original output-alpha operation in its original position.
    Candidate candidate=baseline;
    candidate.fragment.insert(at+marker.size(),extra);
    output=std::move(candidate);reason="secondary-specular-candidate-ready";return true;
}
}
