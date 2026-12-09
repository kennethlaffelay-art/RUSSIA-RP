#include "normal_adapter.h"
#include <array>

namespace rrp::materials {
namespace {
constexpr const char* helper=R"GLSL(
// Inverse-transpose normal direction without inverse()/transpose() (ESSL100).
// Common matrix scaling bounds the cofactors; determinant sign handles mirrors.
vec3 rrpN_Transform(mat3 m,vec3 n) {
    vec3 magnitude=max(max(abs(m[0]),abs(m[1])),abs(m[2]));
    float scale=max(max(magnitude.x,magnitude.y),magnitude.z);
    if(!(scale>0.0))return vec3(0.0);
    mat3 a=m/max(scale,1.0e-20);
    vec3 c0=cross(a[1],a[2]);
    vec3 c1=cross(a[2],a[0]);
    vec3 c2=cross(a[0],a[1]);
    float determinant=dot(a[0],c0);
    if(abs(determinant)>0.0) {
        return (mat3(c0,c1,c2)*n)*(determinant<0.0?-1.0:1.0);
    }
    // Numerically singular/underflowing transforms lack a reliable inverse.
    // Keep the finite legacy
    // direction rather than inventing a surface normal or dividing by zero.
    return a*n;
}
)GLSL";
bool once(const std::string& s,const std::string& needle,size_t& at) {
    at=s.find(needle);return at!=std::string::npos&&s.find(needle,at+needle.size())==std::string::npos;
}
}
bool improveNormalMatrix(Candidate& candidate) {
    const auto& v=candidate.vertex;
    if(v.empty()||v.size()>65536||v.find("rrpN_")!=std::string::npos||
       v.find("//")!=std::string::npos||v.find("/*")!=std::string::npos)return false;
    unsigned families=0;
    for(const char* family:{"rrpM_","rrpL_","rrpS_","rrpD_"})families+=v.find(family)!=std::string::npos;
    if(families!=1)return false;
    size_t main=0;if(!once(v,"void main(",main))return false;
    const std::array<std::pair<std::string,std::string>,2> rules={{
      {"vec3 WorldNormal=mat3(ObjMatrix)*Normal;","vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal);"},
      {"vec3 WorldNormal=mat3(ObjMatrix)*(Normal*mat3(Btl));","vec3 WorldNormal=rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));"},
    }};
    for(const auto& rule:rules) {
        size_t at=0;if(!once(v,rule.first,at)||at<main)continue;
        std::string source=v;source.replace(at,rule.first.size(),rule.second);
        source.insert(main,helper);candidate.vertex=std::move(source);return true;
    }
    return false;
}
}
