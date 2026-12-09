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
constexpr const char* skinHelper=R"GLSL(
// Skin positions use row-vector Btl, so the local position matrix is its
// explicit ESSL100 transpose. Normalize matrix scales before composition.
// This solves only the constant-weight affine deformation at this vertex.
vec3 rrpN_SkinTransform(mat3 objectMatrix,mat3 boneRows,vec3 normal) {
    vec3 result=vec3(0.0);
    bool corrected=false;
    vec3 om=max(max(abs(objectMatrix[0]),abs(objectMatrix[1])),abs(objectMatrix[2]));
    vec3 bm=max(max(abs(boneRows[0]),abs(boneRows[1])),abs(boneRows[2]));
    float os=max(max(om.x,om.y),om.z),bs=max(max(bm.x,bm.y),bm.z);
    if(os>0.0&&bs>0.0) {
        mat3 b=boneRows/bs;
        mat3 bt=mat3(vec3(b[0].x,b[1].x,b[2].x),vec3(b[0].y,b[1].y,b[2].y),vec3(b[0].z,b[1].z,b[2].z));
        mat3 combined=(objectMatrix/os)*bt;
        vec3 mm=max(max(abs(combined[0]),abs(combined[1])),abs(combined[2]));
        float ms=max(max(mm.x,mm.y),mm.z);
        if(ms>0.0) {
            mat3 a=combined/ms;
            vec3 c0=cross(a[1],a[2]),c1=cross(a[2],a[0]),c2=cross(a[0],a[1]);
            float determinant=dot(a[0],c0);
            // Conservative dimensionless gate for collapsed/unstable blends.
            if(abs(determinant)>1.0e-6) {
                result=(mat3(c0,c1,c2)*normal)*(determinant<0.0?-1.0:1.0);
                corrected=true;
            }
        }
    }
    // Keep the exact old normal route on a failed matrix gate. It executes
    // only on fallback, not as redundant work on every invertible vertex.
    if(!corrected)result=rrpN_Transform(objectMatrix,normal*boneRows);
    return result;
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
      {"vec3 WorldNormal=mat3(ObjMatrix)*(Normal*mat3(Btl));","vec3 WorldNormal=rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);"},
    }};
    for(const auto& rule:rules) {
        size_t at=0;if(!once(v,rule.first,at)||at<main)continue;
        std::string source=v;source.replace(at,rule.first.size(),rule.second);
        source.insert(main,rule.first.find("Btl")!=std::string::npos?std::string(helper)+skinHelper:std::string(helper));candidate.vertex=std::move(source);return true;
    }
    return false;
}
}
