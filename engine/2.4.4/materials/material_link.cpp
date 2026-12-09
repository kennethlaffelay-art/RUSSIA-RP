#include "material_link.h"
#include "material_transform.h"
#include "../lighting/skinned-multi/skinned_multi_transform.h"
#include "../lighting/gradient-next/gradient_transform.h"
#include "../lighting/matte-next/matte_transform.h"
#include "../lighting/prelit-next/prelit_transform.h"
#include "../lighting/car-next/car_transform.h"
#include "../lighting/secondary-next/secondary_specular.h"
#include "../lighting/multi-directional-next/multi_transform.h"
#include "../lighting/lighting_transform.h"
#include "../lighting/skin_transform.h"
#include "../normal_math/normal_adapter.h"
#include <EGL/egl.h>
#include <array>
#include <atomic>
#include <string>

namespace rrp::materials {
namespace {
std::atomic<uint64_t> matteLinks{},prelitLinks{},carLinks{},secondaryLinks{};
bool gradientDerivativesInCurrentContext() {
    const auto* raw=glGetString(GL_VERSION);
    if(!raw)return false;
    const std::string version(reinterpret_cast<const char*>(raw));
    // ES3 has core derivatives. Only ES2 needs an extension-string query;
    // never issue GL_MAJOR_VERSION on an ES2 context.
    if(gradientDerivativesSupported(version,std::string()))return true;
    const auto* extensions=glGetString(GL_EXTENSIONS);
    return extensions&&gradientDerivativesSupported(version,reinterpret_cast<const char*>(extensions));
}
bool shaderSource(GLuint shader,std::string& source) {
    GLint length=0;glGetShaderiv(shader,GL_SHADER_SOURCE_LENGTH,&length);
    if(length<2||length>65537)return false;
    source.resize(static_cast<size_t>(length));GLsizei actual=0;
    glGetShaderSource(shader,length,&actual,&source[0]);
    if(actual<1||actual>=length)return false;
    source.resize(static_cast<size_t>(actual));return true;
}
struct Clone {
    GLuint id{};
    ~Clone(){if(id)glDeleteShader(id);}
    bool compile(GLenum type,const std::string& source) {
        id=glCreateShader(type);if(!id)return false;
        const char* text=source.c_str();const GLint length=static_cast<GLint>(source.size());
        glShaderSource(id,1,&text,&length);glCompileShader(id);
        GLint status=0;glGetShaderiv(id,GL_COMPILE_STATUS,&status);return status==GL_TRUE;
    }
};
struct Attachments {
    GLuint program,vertex,fragment,cloneVertex,cloneFragment;bool replaced{};
    void replace(){
        glDetachShader(program,vertex);glDetachShader(program,fragment);
        glAttachShader(program,cloneVertex);glAttachShader(program,cloneFragment);replaced=true;
    }
    void restore() noexcept {
        if(!replaced)return;
        glDetachShader(program,cloneVertex);glDetachShader(program,cloneFragment);
        glAttachShader(program,vertex);glAttachShader(program,fragment);replaced=false;
    }
    ~Attachments(){restore();}
};
}
LinkResult linkWithMaterialCandidate(GLuint program,LinkProgramFn original) noexcept {
    // No exception is allowed to cross a GL ABI boundary. All allocation is
    // completed before the first detach, and attachment rollback is RAII-owned.
    if(!original)return LinkResult::Exception;
    try {
        if(eglGetCurrentContext()==EGL_NO_CONTEXT){original(program);return LinkResult::NoContext;}
        if(!glIsProgram(program)){original(program);return LinkResult::Unknown;}
        GLint current=0;glGetIntegerv(GL_CURRENT_PROGRAM,&current);
        if(static_cast<GLuint>(current)==program){original(program);return LinkResult::CurrentProgram;}
        GLint deleted=0;glGetProgramiv(program,GL_DELETE_STATUS,&deleted);
        if(deleted){original(program);return LinkResult::PendingDelete;}
        GLint attached=0;glGetProgramiv(program,GL_ATTACHED_SHADERS,&attached);
        if(attached!=2){original(program);return LinkResult::Unknown;}
        std::array<GLuint,2> shaders{};GLsizei count=0;
        glGetAttachedShaders(program,2,&count,shaders.data());
        if(count!=2){original(program);return LinkResult::Unknown;}
        GLuint vertex=0,fragment=0;
        for(const auto shader:shaders) {
            GLint type=0,compiled=0,pending=0;glGetShaderiv(shader,GL_SHADER_TYPE,&type);
            glGetShaderiv(shader,GL_COMPILE_STATUS,&compiled);glGetShaderiv(shader,GL_DELETE_STATUS,&pending);
            if(pending){original(program);return LinkResult::PendingDelete;}
            if(!compiled){original(program);return LinkResult::Uncompiled;}
            if(type==GL_VERTEX_SHADER&&!vertex)vertex=shader;
            else if(type==GL_FRAGMENT_SHADER&&!fragment)fragment=shader;
            else {original(program);return LinkResult::Unknown;}
        }
        GLboolean compiler=GL_FALSE;glGetBooleanv(GL_SHADER_COMPILER,&compiler);
        if(!compiler){original(program);return LinkResult::CompilerUnavailable;}
        GLint precision=0,range[2]{};glGetShaderPrecisionFormat(GL_FRAGMENT_SHADER,GL_HIGH_FLOAT,range,&precision);
        if(precision<16||range[0]<62||range[1]<62){original(program);return LinkResult::PrecisionUnavailable;}
        std::string vs,fs;if(!shaderSource(vertex,vs)||!shaderSource(fragment,fs)){original(program);return LinkResult::Unknown;}
        GLint maximum=0;glGetIntegerv(GL_MAX_VARYING_VECTORS,&maximum);
        Candidate candidate;const char* gradientReason=nullptr;const char* matteReason=nullptr;const char* prelitReason=nullptr;const char* carReason=nullptr;const char* skinnedMultiReason=nullptr;const char* multiReason=nullptr;const char* skinReason=nullptr;const char* lightingReason=nullptr;const char* environmentReason=nullptr;
        bool matte=false,prelit=false,car=false;
        const bool ready=maximum>0&&(
            (makeGradientCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,gradientReason)&&gradientDerivativesInCurrentContext())||
            (matte=makeMatteLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,matteReason))||
            (prelit=makePrelitMatteCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,prelitReason))||
            (car=makeCarReflectionCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,carReason))||
            makeSkinnedMultiDirectionalCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinnedMultiReason)||
            makeMultiDirectionalCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,multiReason)||
            makeSkinLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,skinReason)||
            makeLightingCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,lightingReason)||
            makeCandidate(vs,fs,static_cast<unsigned>(maximum),candidate,environmentReason));
        if(!ready) {
            const bool varyingBudget=(gradientReason&&std::string(gradientReason)=="varying-budget")||
                                     (matteReason&&std::string(matteReason)=="varying-budget")||
                                     (prelitReason&&std::string(prelitReason)=="varying-budget")||
                                     (carReason&&std::string(carReason)=="varying-budget")||
                                     (skinnedMultiReason&&std::string(skinnedMultiReason)=="varying-budget")||
                                     (multiReason&&std::string(multiReason)=="varying-budget")||
                                     (skinReason&&std::string(skinReason)=="varying-budget")||
                                     (lightingReason&&std::string(lightingReason)=="varying-budget")||
                                     (environmentReason&&std::string(environmentReason)=="varying-budget");
            original(program);return varyingBudget?LinkResult::VaryingBudget:LinkResult::Unknown;
        }
        // The source is already vetted above. Correct world-scale normals while
        // leaving bone deformation, uniforms, alpha and fragment formula intact.
        improveNormalMatrix(candidate);
        // Fingerprints include the corrected normal helper. Apply the overlay
        // only after it, and keep the baseline unchanged on an unknown family.
        Candidate overlay;const char* secondaryReason=nullptr;
        const bool secondary=makeSecondarySpecularCandidate(candidate,true,overlay,secondaryReason);
        if(secondary)candidate=std::move(overlay);
        Clone v,f;if(!v.compile(GL_VERTEX_SHADER,candidate.vertex)||!f.compile(GL_FRAGMENT_SHADER,candidate.fragment)) {
            original(program);return LinkResult::CloneCompileFailed;
        }
        Attachments restore{program,vertex,fragment,v.id,f.id,false};restore.replace();
        original(program);GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);
        restore.restore();
        if(linked!=GL_TRUE){original(program);return LinkResult::CloneLinkFailed;}
        if(matte)matteLinks.fetch_add(1,std::memory_order_relaxed);
        if(prelit)prelitLinks.fetch_add(1,std::memory_order_relaxed);
        if(car)carLinks.fetch_add(1,std::memory_order_relaxed);
        if(secondary)secondaryLinks.fetch_add(1,std::memory_order_relaxed);
        return LinkResult::Improved;
    } catch(...) {
        original(program);return LinkResult::Exception;
    }
}
SuccessfulMaterialLinks successfulMaterialLinks() noexcept {
    return {matteLinks.load(std::memory_order_relaxed),prelitLinks.load(std::memory_order_relaxed),
            carLinks.load(std::memory_order_relaxed),secondaryLinks.load(std::memory_order_relaxed)};
}
}
