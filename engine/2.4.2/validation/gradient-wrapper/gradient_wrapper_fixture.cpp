#include "material_link.h"
#include "gradient_transform.h"
#include "known_gradient_profile.h"
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/multi-directional-next/multi_transform.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/multi-directional-next/known_multi_profiles.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/skin_transform.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/known_skin_profiles.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/lighting_transform.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/engine-evening-20261208/lighting/known_profiles.h"
#include "material_transform.h"
#include "C:/Users/vladi/Documents/Codex/2026-12-01/https-release-assets-githubusercontent-com-github/work/render-upgrade-20261207/materials/fixtures/profiles.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace rrp::materials;
static std::vector<std::string> failures;
static unsigned checks=0;
static void check(bool passed,const std::string& name){++checks;if(!passed)failures.push_back(name);}
static void errors(const char* label){auto e=glGetError();check(e==GL_NO_ERROR,std::string(label)+" GLerror="+std::to_string(e));}
static GLuint shader(GLenum type,const char* text,bool expected=true) {
    auto id=glCreateShader(type);glShaderSource(id,1,&text,nullptr);glCompileShader(id);
    GLint good=0;glGetShaderiv(id,GL_COMPILE_STATUS,&good);
    if(!good){char log[4096]{};glGetShaderInfoLog(id,sizeof(log),nullptr,log);std::cerr<<(expected?"UNEXPECTED_COMPILE_FAILURE: ":"EXPECTED_INVALID_FLAG_COMBINATION: ")<<log<<'\n';}
    check((good==GL_TRUE)==expected,expected?"original shader compile":"incompatible envmap+detail original remains uncompiled");return id;
}
struct Program {GLuint p,v,f;};
static Program program(const Profile& profile) {
    Program x{glCreateProgram(),shader(GL_VERTEX_SHADER,profile.vertex),shader(GL_FRAGMENT_SHADER,profile.fragment,profile.expectedFragmentCompile)};
    glAttachShader(x.p,x.v);glAttachShader(x.p,x.f);
    glBindAttribLocation(x.p,0,"Position");glBindAttribLocation(x.p,1,"Normal");glBindAttribLocation(x.p,2,"GlobalColor");glBindAttribLocation(x.p,3,"TexCoord0");glBindAttribLocation(x.p,4,"BoneWeight");glBindAttribLocation(x.p,5,"BoneIndices");
    return x;
}
static void cleanup(Program x){glDeleteProgram(x.p);if(glIsShader(x.v))glDeleteShader(x.v);if(glIsShader(x.f))glDeleteShader(x.f);}
static bool linked(GLuint p){GLint status=0;glGetProgramiv(p,GL_LINK_STATUS,&status);return status==GL_TRUE;}
static std::string source(GLuint s){GLint n=0;glGetShaderiv(s,GL_SHADER_SOURCE_LENGTH,&n);std::string t(n,'\0');GLsizei actual=0;glGetShaderSource(s,n,&actual,&t[0]);t.resize(actual);return t;}
static bool attachments(const Program& p){GLuint ids[2]{};GLsizei n=0;glGetAttachedShaders(p.p,2,&n,ids);return n==2&&((ids[0]==p.v&&ids[1]==p.f)||(ids[1]==p.v&&ids[0]==p.f));}

static GLint qaForcedVaryings=-1;
extern "C" void __real_glGetIntegerv(GLenum,GLint*);
extern "C" void __wrap_glGetIntegerv(GLenum name,GLint*value){if(name==GL_MAX_VARYING_VECTORS&&qaForcedVaryings>=0){*value=qaForcedVaryings;return;}__real_glGetIntegerv(name,value);}
static std::vector<std::string> activeMetadata(GLuint p,bool uniforms){
 GLint count=0;glGetProgramiv(p,uniforms?GL_ACTIVE_UNIFORMS:GL_ACTIVE_ATTRIBUTES,&count);check(count>=0&&count<=256,"bounded active GL metadata");std::vector<std::string> result;
 for(GLint i=0;i<count;i++){char name[256]{};GLsizei n=0;GLint size=0;GLenum type=0;if(uniforms)glGetActiveUniform(p,GLuint(i),sizeof(name),&n,&size,&type,name);else glGetActiveAttrib(p,GLuint(i),sizeof(name),&n,&size,&type,name);result.push_back(std::string(name)+":"+std::to_string(type)+":"+std::to_string(size));}
 std::sort(result.begin(),result.end());return result;
}


static const char* qaVersion=nullptr;static const char*qaExtensions=nullptr;static unsigned qaExtensionQueries=0;
extern "C" const GLubyte* __real_glGetString(GLenum);
extern "C" const GLubyte* __wrap_glGetString(GLenum name){if(name==GL_VERSION&&qaVersion)return reinterpret_cast<const GLubyte*>(qaVersion);if(name==GL_EXTENSIONS&&qaVersion){++qaExtensionQueries;return reinterpret_cast<const GLubyte*>(qaExtensions?qaExtensions:"");}return __real_glGetString(name);}

static unsigned forcedCalls=0;
static GLint forcedInitialStatus=-1,forcedCompileStatus=-1;
static void forceFirstLinkFailure(GLuint p){
    ++forcedCalls;
    if(forcedCalls==1){GLuint ids[2]{};GLsizei n=0;glGetAttachedShaders(p,2,&n,ids);GLuint fragment=0;
        for(int i=0;i<n;++i){GLint type=0;glGetShaderiv(ids[i],GL_SHADER_TYPE,&type);if(type==GL_FRAGMENT_SHADER)fragment=ids[i];}
        const auto incompatible=glCreateShader(GL_FRAGMENT_SHADER);
        const char* text="#version 100\nprecision mediump float;uniform highp vec4 ObjMatrix;void main(){gl_FragColor=ObjMatrix;}";
        glShaderSource(incompatible,1,&text,nullptr);glCompileShader(incompatible);glGetShaderiv(incompatible,GL_COMPILE_STATUS,&forcedCompileStatus);
        glDetachShader(p,fragment);glAttachShader(p,incompatible);glLinkProgram(p);glGetProgramiv(p,GL_LINK_STATUS,&forcedInitialStatus);
        char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);std::cerr<<"INJECTED_UNIFORM_TYPE_CONFLICT compile="<<forcedCompileStatus<<" link="<<forcedInitialStatus<<" log="<<log<<'\n';
        glDetachShader(p,incompatible);glDeleteShader(incompatible);glAttachShader(p,fragment);
    }else glLinkProgram(p);
}
static void matrix(GLuint p,const char* name){const GLfloat identity[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};const auto l=glGetUniformLocation(p,name);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,identity);}
static void u3(GLuint p,const char* n,float a,float b,float c){const auto l=glGetUniformLocation(p,n);if(l>=0)glUniform3f(l,a,b,c);}
static void u4(GLuint p,const char* n,float a,float b,float c,float d){const auto l=glGetUniformLocation(p,n);if(l>=0)glUniform4f(l,a,b,c,d);}
static std::vector<unsigned char> render(GLuint p,int w,int h,GLuint texture,GLuint buffer,float cameraZ=3,float modelScale=1){
    glViewport(0,0,w,h);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);
    glClearColor(.02f,.03f,.05f,.25f);glClear(GL_COLOR_BUFFER_BIT);glUseProgram(p);
    matrix(p,"ProjMatrix");matrix(p,"ViewMatrix");matrix(p,"ObjMatrix");
    if(modelScale!=1){const GLfloat object[]={modelScale,0,0,0,0,modelScale,0,0,0,0,modelScale,0,0,0,0,1};const GLfloat projection[]={1/modelScale,0,0,0,0,1/modelScale,0,0,0,0,1/modelScale,0,0,0,0,1};glUniformMatrix4fv(glGetUniformLocation(p,"ObjMatrix"),1,GL_FALSE,object);glUniformMatrix4fv(glGetUniformLocation(p,"ProjMatrix"),1,GL_FALSE,projection);}
    u3(p,"CameraPosition",0,0,cameraZ);u3(p,"AmbientLightColor",.65f,.65f,.65f);
    u4(p,"MaterialEmissive",.04f,.04f,.04f,1);u4(p,"MaterialAmbient",.4f,.4f,.4f,.75f);u4(p,"MaterialDiffuse",.6f,.6f,.6f,1);
    const auto coefficient=glGetUniformLocation(p,"EnvMapCoefficient");if(coefficient>=0)glUniform1f(coefficient,.8f);
    const auto sampler=glGetUniformLocation(p,"EnvMap");if(sampler>=0)glUniform1i(sampler,0);
    glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);glBindBuffer(GL_ARRAY_BUFFER,buffer);
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);glDisableVertexAttribArray(2);glVertexAttrib4f(2,1,1,1,1);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,6*sizeof(float),nullptr);
    glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,6*sizeof(float),reinterpret_cast<void*>(3*sizeof(float)));
    glDrawArrays(GL_TRIANGLES,0,6);glFinish();std::vector<unsigned char> pixels(size_t(w)*h*4);glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    glUseProgram(0);return pixels;
}
static void write(const std::string& path,const std::vector<unsigned char>& b){std::ofstream f(path,std::ios::binary);f.write(reinterpret_cast<const char*>(b.data()),b.size());check(bool(f),"write image");}
int main(int argc,char** argv){
    const std::string out=argc>1?argv[1]:"/data/local/tmp/materials";const int major=argc>2?std::atoi(argv[2]):2;
    const int w=256,h=256;auto d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;
    if(d==EGL_NO_DISPLAY||!eglInitialize(d,&em,&en)){std::cout<<"{\"passed\":false,\"error\":\"eglInitialize\"}\n";return 2;}
    const EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major>=3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg{};EGLint n=0;eglChooseConfig(d,attrs,&cfg,1,&n);
    const EGLint pb[]={EGL_WIDTH,w,EGL_HEIGHT,h,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};
    auto surface=eglCreatePbufferSurface(d,cfg,pb);auto context=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ca);
    if(n!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context)){std::cout<<"{\"passed\":false,\"error\":\"eglContext\"}\n";return 2;}
    const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));
    check(version.find(major>=3?"OpenGL ES 3":"OpenGL ES 2")!=std::string::npos,"actual GL major");
    GLint maxVaryings=0;glGetIntegerv(GL_MAX_VARYING_VECTORS,&maxVaryings);
    for(const auto& profile:profiles){
        Candidate candidate;const char* reason=nullptr;check(makeCandidate(profile.vertex,profile.fragment,maxVaryings,candidate,reason),std::string(profile.name)+" transform");
        auto p=program(profile);const auto vs=source(p.v),fs=source(p.f);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==(profile.expectedFragmentCompile?LinkResult::Improved:LinkResult::Uncompiled),std::string(profile.name)+(profile.expectedFragmentCompile?" improved":" uncompiled-original pass-through"));
        check(linked(p.p)==profile.expectedFragmentCompile,profile.expectedFragmentCompile?"candidate link":"invalid original link status preserved");check(attachments(p),"original attachments restored");check(source(p.v)==vs&&source(p.f)==fs,"original sources unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,"current program unchanged");errors(profile.name);cleanup(p);
    }

    unsigned integratedLightingProfiles=0;
    for(const auto& pair:lighting_detail::knownPairs){
        const std::string name="integrated-lighting-"+std::to_string(integratedLightingProfiles++);
        const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeLightingCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);const auto vs=source(p.v),fs=source(p.f);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual wrapper improved");
        check(linked(p.p)&&attachments(p),name+" linked and restored attachments");
        check(source(p.v)==vs&&source(p.f)==fs,name+" source ownership unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        if(integratedLightingProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"lighting candidate failure rollback");
            check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"lighting rollback really relinks original");errors("lighting rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"lighting pending-delete pass through");check(linked(pending.p)&&attachments(pending),"lighting pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"lighting current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"lighting bound program preserved");glUseProgram(0);cleanup(bound);
            std::string altered=pair.vertex;const auto where=altered.find(".94");check(where!=std::string::npos,"altered lighting literal fixture");altered.replace(where,3,".95");const Profile unknown{"altered-lighting",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered authored lighting original pass through");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"altered source original ownership");cleanup(u);errors("lighting negative branch");
        }
    }

    unsigned integratedSkinProfiles=0;
    for(const auto& pair:skin_detail::knownSkinPairs){
        const std::string name="integrated-skin-"+std::to_string(integratedSkinProfiles++);
        const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeSkinLightingCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);const auto vs=source(p.v),fs=source(p.f);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual wrapper improved");
        check(linked(p.p)&&attachments(p),name+" linked and restored attachments");
        check(source(p.v)==vs&&source(p.f)==fs,name+" source ownership unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        if(integratedSkinProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"skin candidate failure rollback");
            check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"skin rollback really relinks original");errors("skin rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"skin pending-delete pass through");check(linked(pending.p)&&attachments(pending),"skin pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"skin current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"skin bound program preserved");glUseProgram(0);cleanup(bound);
            auto shared=program(profile);auto peer=glCreateProgram();glAttachShader(peer,shared.v);glAttachShader(peer,shared.f);glLinkProgram(peer);check(linked(peer),"skin shared peer initially linked");glUseProgram(peer);check(linkWithMaterialCandidate(shared.p,glLinkProgram)==LinkResult::Improved,"skin shared program improved");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==peer&&linked(peer)&&attachments(shared),"skin shared ownership and current peer preserved");glUseProgram(0);glDeleteProgram(peer);cleanup(shared);errors("skin shared shader ownership");
            for(const auto field:std::array<std::array<const char*,2>,2>{{{{"Bones[96]","Bones[96+0]"}},{{"BoneWeight.x","BoneWeight.y"}}}}){
                std::string changed=pair.vertex;const auto where=changed.find(field[0]);check(where!=std::string::npos,"altered skin fixture literal exists");changed.replace(where,std::strlen(field[0]),field[1]);const Profile unknown{"altered-skin",changed.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered authored bones/weights original pass through");check(linked(u.p)&&attachments(u)&&source(u.v)==changed,"altered skin source and attachment ownership");cleanup(u);errors("skin negative branch");
            }
        }
    }

    unsigned integratedMultiProfiles=0;bool alteredThirdChecked=false;
    for(const auto& pair:multi_detail::knownPairs){
        const std::string name="integrated-multi-"+std::to_string(integratedMultiProfiles++);const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeMultiDirectionalCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);glLinkProgram(p.p);check(linked(p.p),name+" original metadata link");const auto originalUniforms=activeMetadata(p.p,true),originalAttributes=activeMetadata(p.p,false),vs=std::vector<std::string>{source(p.v),source(p.f)};
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual NEXT wrapper improved");check(linked(p.p)&&attachments(p),name+" linked/restored attachments");
        check(source(p.v)==vs[0]&&source(p.f)==vs[1],name+" original shader source ownership unchanged");check(activeMetadata(p.p,true)==originalUniforms&&activeMetadata(p.p,false)==originalAttributes,name+" active uniform/attribute name-type-array metadata preserved");
        check(glGetAttribLocation(p.p,"Position")==0&&glGetAttribLocation(p.p,"Normal")==1&&glGetAttribLocation(p.p,"GlobalColor")==2,name+" explicit attribute bindings preserved");
        check(glGetUniformLocation(p.p,"DirLight2Direction")>=0&&glGetUniformLocation(p.p,"DirLight2DiffuseColor")>=0,name+" existing second-light uniform transport active");
        if(std::string(pair.vertex).find("DirLight3Direction")!=std::string::npos)check(glGetUniformLocation(p.p,"DirLight3Direction")>=0&&glGetUniformLocation(p.p,"DirLight3DiffuseColor")>=0,name+" existing third-light uniforms active");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        auto budget=program(profile);qaForcedVaryings=GLint(candidate.varyingVectors)-1;const auto budgetResult=linkWithMaterialCandidate(budget.p,glLinkProgram);qaForcedVaryings=-1;
        check(budgetResult==LinkResult::VaryingBudget,name+" actual wrapper forced varying budget fallback");check(linked(budget.p)&&attachments(budget)&&source(budget.v)==pair.vertex,name+" budget fallback preserves original executable/ownership");errors("multi budget query injection");cleanup(budget);
        if(integratedMultiProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"multi actual clone link failure rollback");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"multi rollback really relinks originals");errors("multi rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"multi pending-delete pass through");check(linked(pending.p)&&attachments(pending),"multi pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"multi current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"multi bound program remains current");glUseProgram(0);cleanup(bound);
            auto shared=program(profile);auto peer=glCreateProgram();glAttachShader(peer,shared.v);glAttachShader(peer,shared.f);glLinkProgram(peer);const auto peerMetadata=activeMetadata(peer,true);check(linked(peer),"multi shared peer initially linked");glUseProgram(peer);check(linkWithMaterialCandidate(shared.p,glLinkProgram)==LinkResult::Improved,"multi shared owned program improved");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==peer&&linked(peer)&&attachments(shared)&&activeMetadata(peer,true)==peerMetadata,"multi shared shader/current-peer metadata preserved");glUseProgram(0);glDeleteProgram(peer);cleanup(shared);errors("multi shared ownership");
            std::string altered=pair.vertex;const auto at=altered.find(".94");check(at!=std::string::npos,"altered multi literal present");altered.replace(at,3,".95");const Profile unknown{"altered-multi",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered multi original fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"altered multi source ownership preserved");cleanup(u);errors("multi unknown fallback");
        }
        if(!alteredThirdChecked&&std::string(pair.vertex).find("DirLight3Direction")!=std::string::npos){
            alteredThirdChecked=true;std::string altered=pair.vertex;const std::string old="DirLight3Direction",replacement="DirLight4Direction";for(size_t at=0;(at=altered.find(old,at))!=std::string::npos;at+=replacement.size())altered.replace(at,old.size(),replacement);
            const Profile unknown{"altered-third",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"changed third-light uniform valid original fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"third-light original ownership preserved");cleanup(u);errors("third light unknown fallback");
        }
    }
    check(integratedMultiProfiles==20&&alteredThirdChecked,"all20 new profiles and third-light negative covered");

    unsigned integratedSkinnedMulti=0;unsigned integratedSkinVariants=0;
    for(const auto& pair:skinned_multi_detail::knownSkinPairs){
      for(unsigned bound:{48u,96u,192u}){
        std::string vertex=pair.vertex;const auto begin=vertex.find("Bones[");const auto end=vertex.find(']',begin);vertex.replace(begin+6,end-begin-6,std::to_string(bound));
        const std::string name="integrated-skinned-multi-"+std::to_string(integratedSkinnedMulti)+"-"+std::to_string(bound);const Profile profile{name.c_str(),vertex.c_str(),pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeSkinnedMultiDirectionalCandidate(vertex,pair.fragment,maxVaryings,candidate,reason),name+" frozen prototype accepts");
        auto p=program(profile);glLinkProgram(p.p);check(linked(p.p),name+" original links");const auto uniforms=activeMetadata(p.p,true),attributes=activeMetadata(p.p,false);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual final wrapper improves");check(linked(p.p)&&attachments(p),name+" restored ownership and linked executable");
        check(source(p.v)==vertex&&source(p.f)==pair.fragment,name+" original sources unchanged");check(activeMetadata(p.p,true)==uniforms&&activeMetadata(p.p,false)==attributes,name+" active uniform/attribute names types and array bounds unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");check(glGetAttribLocation(p.p,"Position")==0&&glGetAttribLocation(p.p,"Normal")==1&&glGetAttribLocation(p.p,"GlobalColor")==2&&glGetAttribLocation(p.p,"BoneWeight")==4&&glGetAttribLocation(p.p,"BoneIndices")==5,name+" explicit weighted skin attribute bindings preserved");
        check(glGetUniformLocation(p.p,"DirLight2Direction")>=0&&glGetUniformLocation(p.p,"DirLight2DiffuseColor")>=0,name+" native second-light transport remains active");cleanup(p);errors("skinned multi metadata/ownership");
        auto budget=program(profile);qaForcedVaryings=GLint(candidate.varyingVectors)-1;const auto result=linkWithMaterialCandidate(budget.p,glLinkProgram);qaForcedVaryings=-1;
        check(result==LinkResult::VaryingBudget,name+" actual wrapper budget fallback");check(linked(budget.p)&&attachments(budget)&&source(budget.v)==vertex,name+" budget fallback preserves original executable/source");cleanup(budget);errors("skinned multi budget");
        if(integratedSkinnedMulti==0&&bound==96){
          auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"skinned multi real clone-link failure");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"skinned multi original executable rollback");cleanup(rollback);errors("skinned multi rollback");
          auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"skinned multi pending-delete fallback");check(linked(pending.p)&&attachments(pending),"skinned multi pending-delete ownership");cleanup(pending);
          auto currentProgram=program(profile);glLinkProgram(currentProgram.p);glUseProgram(currentProgram.p);check(linkWithMaterialCandidate(currentProgram.p,glLinkProgram)==LinkResult::CurrentProgram,"skinned multi current executable fallback");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==currentProgram.p&&linked(currentProgram.p)&&attachments(currentProgram),"skinned multi current ownership");glUseProgram(0);cleanup(currentProgram);
          for(const auto mutation:std::array<std::array<const char*,2>,2>{{{{"Bones[96]","Bones[96+0]"}},{{"BoneWeight.x","BoneWeight.y"}}}}){std::string changed=vertex;const auto at=changed.find(mutation[0]);check(at!=std::string::npos,"skin negative source token exists");changed.replace(at,std::strlen(mutation[0]),mutation[1]);const Profile unknown{"altered-skinned-multi",changed.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"valid altered weighted/bone source fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==changed,"altered source ownership preserved");cleanup(u);errors("skinned multi altered source");}
        }
        ++integratedSkinVariants;
      }
      ++integratedSkinnedMulti;
    }
    check(integratedSkinnedMulti==56&&integratedSkinVariants==168,"all56 weighted multi-light templates and3 bone bounds integrated");

    const Profile gradientProfile{"exact-gradient",gradient_detail::originalVertex,gradient_detail::originalFragment};
    const std::string actualExtensions=reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS));const bool actualGradientCap=gradientDerivativesSupported(version,actualExtensions);
    auto gradient=program(gradientProfile);glLinkProgram(gradient.p);const auto gradientUniforms=activeMetadata(gradient.p,true),gradientAttributes=activeMetadata(gradient.p,false);
    check(linkWithMaterialCandidate(gradient.p,glLinkProgram)==(actualGradientCap?LinkResult::Improved:LinkResult::Unknown),"gradient actual unmodified context capability selection");check(linked(gradient.p)&&attachments(gradient)&&source(gradient.v)==gradient_detail::originalVertex&&source(gradient.f)==gradient_detail::originalFragment,"gradient actual-context executable/original ownership");check(activeMetadata(gradient.p,true)==gradientUniforms&&activeMetadata(gradient.p,false)==gradientAttributes,"gradient uniform/attribute name-type-array metadata preserved");cleanup(gradient);errors("actual gradient capability");
    for(const char* tokens:{"","GL_OES_standard_derivatives_fake","prefixGL_OES_standard_derivatives","GL_A GL_OES_standard_derivativesX GL_B"}){auto unsupported=program(gradientProfile);qaVersion="OpenGL ES 2.0 QA";qaExtensions=tokens;qaExtensionQueries=0;check(linkWithMaterialCandidate(unsupported.p,glLinkProgram)==LinkResult::Unknown,"unsupported/exact-partial token runtime original fallback");check(qaExtensionQueries==1&&linked(unsupported.p)&&attachments(unsupported)&&source(unsupported.v)==gradient_detail::originalVertex,"unsupported capability queried extension once and preserves executable");qaVersion=nullptr;qaExtensions=nullptr;cleanup(unsupported);errors("unsupported derivative fallback");}
    // QA-only capability query injection exercises both supported branches on
    // this actual compiler; it is not evidence that an unadvertised ES2 device supports derivatives.
    for(const char* capVersion:{"OpenGL ES 3.1 QA","OpenGL ES 2.0 QA"}){qaVersion=capVersion;qaExtensions="GL_A GL_OES_standard_derivatives GL_B";qaExtensionQueries=0;auto p=program(gradientProfile);check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,"exact core/ES2 token wrapper branch compiles and links");check(linked(p.p)&&attachments(p)&&activeMetadata(p.p,true)==gradientUniforms,"gradient supported branch metadata/ownership");check(qaExtensionQueries==(capVersion[10]=='3'?0u:1u),"ES3 core bypasses extension query; ES2 queries exact tokens");cleanup(p);qaVersion=nullptr;qaExtensions=nullptr;errors("supported derivative wrapper");}
    qaVersion="OpenGL ES 3.1 QA";qaExtensions="";
    auto low=program(gradientProfile);qaForcedVaryings=1;check(linkWithMaterialCandidate(low.p,glLinkProgram)==LinkResult::VaryingBudget,"gradient actual wrapper varying fallback");qaForcedVaryings=-1;check(linked(low.p)&&attachments(low),"gradient budget restores original");cleanup(low);
    auto rollback=program(gradientProfile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"gradient actual clone-link failure");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"gradient failure really restores original executable");cleanup(rollback);
    auto pending=program(gradientProfile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"gradient pending-delete pass through");check(linked(pending.p)&&attachments(pending),"gradient pending ownership");cleanup(pending);
    auto currentGradient=program(gradientProfile);glLinkProgram(currentGradient.p);glUseProgram(currentGradient.p);check(linkWithMaterialCandidate(currentGradient.p,glLinkProgram)==LinkResult::CurrentProgram,"gradient current-program fallback");GLint activeGradient=0;glGetIntegerv(GL_CURRENT_PROGRAM,&activeGradient);check(GLuint(activeGradient)==currentGradient.p&&linked(currentGradient.p)&&attachments(currentGradient),"gradient current executable unchanged");glUseProgram(0);cleanup(currentGradient);
    auto sharedGradient=program(gradientProfile);auto peer=glCreateProgram();glAttachShader(peer,sharedGradient.v);glAttachShader(peer,sharedGradient.f);glLinkProgram(peer);glUseProgram(peer);check(linkWithMaterialCandidate(sharedGradient.p,glLinkProgram)==LinkResult::Improved,"gradient shared shader peer preserved");glGetIntegerv(GL_CURRENT_PROGRAM,&activeGradient);check(GLuint(activeGradient)==peer&&linked(peer)&&attachments(sharedGradient)&&activeMetadata(peer,true)==gradientUniforms,"gradient current peer/metadata/source ownership");glUseProgram(0);glDeleteProgram(peer);cleanup(sharedGradient);
    std::string alteredGradient=gradient_detail::originalVertex;const std::string originalColor="Out_Color = GlobalColor;";auto gradientAt=alteredGradient.find(originalColor);check(gradientAt!=std::string::npos,"gradient mutation marker");alteredGradient.replace(gradientAt,originalColor.size(),"Out_Color=GlobalColor*.99;");const Profile changedGradient{"gradient-unknown",alteredGradient.c_str(),gradient_detail::originalFragment};auto unknownGradient=program(changedGradient);check(linkWithMaterialCandidate(unknownGradient.p,glLinkProgram)==LinkResult::Unknown,"valid altered gradient original fallback");check(linked(unknownGradient.p)&&attachments(unknownGradient)&&source(unknownGradient.v)==alteredGradient,"altered gradient source preserved");cleanup(unknownGradient);qaVersion=nullptr;qaExtensions=nullptr;errors("gradient lifecycle fallback controls");
    const Profile* chosen=nullptr;for(const auto& profile:profiles)if(std::string(profile.name)=="actual-00000042.vertex")chosen=&profile;
    if(!chosen){std::cout<<"{\"passed\":false,\"error\":\"profile missing\"}\n";return 2;}
    {
        auto p=program(*chosen);forcedCalls=0;check(linkWithMaterialCandidate(p.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"candidate link failure fallback");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE,"injected active uniform type conflict really fails link");check(forcedCalls==2&&linked(p.p)&&attachments(p),"fallback original link and attachments");errors("link fallback");cleanup(p);
    }
    {
        auto p=program(*chosen);glDeleteShader(p.f);check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::PendingDelete,"pending delete guarded");check(linked(p.p)&&attachments(p)&&glIsShader(p.f),"pending shader remains alive");errors("pending delete");cleanup(p);
    }
    {
        auto p=program(*chosen);glLinkProgram(p.p);glUseProgram(p.p);check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::CurrentProgram,"current program guarded");GLint id=0;glGetIntegerv(GL_CURRENT_PROGRAM,&id);check(static_cast<GLuint>(id)==p.p,"current program retained");glUseProgram(0);errors("current program");cleanup(p);
    }
    {
        Candidate c;const char* reason=nullptr;check(!makeCandidate(chosen->vertex,chosen->fragment,1,c,reason)&&std::string(reason)=="varying-budget","low varying skip");
        check(!makeCandidate(chosen->vertex,"void main(){gl_FragColor=vec4(1.);}",16,c,reason),"unknown profile skip");
        const auto water=std::string(chosen->vertex)+"\nvarying vec3 Out_Refl;\n";check(!makeCandidate(water,chosen->fragment,16,c,reason),"water branch skip");
        check(!makeCandidate(std::string("#define F 1\n")+chosen->vertex,chosen->fragment,16,c,reason),"macro semantic override skip");
        check(!makeCandidate(std::string(65537,' '),chosen->fragment,16,c,reason),"source bound skip");
    }
    {
        auto p=program(*chosen);auto peer=glCreateProgram();glAttachShader(peer,p.v);glAttachShader(peer,p.f);glLinkProgram(peer);check(linked(peer),"shared peer initial link");
        glUseProgram(peer);check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,"shared shaders candidate");
        GLint current=0;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(static_cast<GLuint>(current)==peer&&linked(peer)&&attachments(p),"shared shaders and other current program intact");
        glUseProgram(0);glDeleteProgram(peer);errors("shared shader ownership");cleanup(p);
    }
    {
        auto p=program(*chosen);glBindTexture(0xffffffffu,0);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,"prior error candidate");
        check(glGetError()==GL_INVALID_ENUM&&glGetError()==GL_NO_ERROR,"caller error queue not consumed");cleanup(p);
    }
    auto before=program(*chosen),after=program(*chosen);glLinkProgram(before.p);check(linkWithMaterialCandidate(after.p,glLinkProgram)==LinkResult::Improved,"render candidate");
    GLuint texture=0,buffer=0;glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);
    std::vector<unsigned char> env(128*128*4);for(int y=0;y<128;++y)for(int x=0;x<128;++x){auto i=(y*128+x)*4;env[i]=x*2;env[i+1]=y*2;env[i+2]=((x/8+y/8)%2)?230:30;env[i+3]=255;}
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,128,128,0,GL_RGBA,GL_UNSIGNED_BYTE,env.data());glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    const GLfloat mesh[]={-.9f,-.9f,0,-.8f,-.3f,.6f, .9f,-.9f,0,.8f,-.3f,.6f, .9f,.9f,0,.4f,.8f,.45f, -.9f,-.9f,0,-.8f,-.3f,.6f, .9f,.9f,0,.4f,.8f,.45f, -.9f,.9f,0,-.4f,.8f,.45f};
    glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(mesh),mesh,GL_STATIC_DRAW);
    const auto a=render(before.p,w,h,texture,buffer),b=render(after.p,w,h,texture,buffer);uint64_t total=0;bool alpha=true;unsigned changed=0;
    for(size_t i=0;i<a.size();i+=4){bool diff=false;for(int c=0;c<3;++c){auto delta=std::abs(int(a[i+c])-int(b[i+c]));total+=delta;diff|=delta>1;}changed+=diff;alpha&=a[i+3]==b[i+3];}
    const auto mad=double(total)/(w*h*3);check(changed>1000&&mad>1,"visible per fragment reflection difference");check(alpha,"authored alpha unchanged");errors("render output");
    write(out+"-before.rgba",a);write(out+"-after.rgba",b);
    auto positiveCenter=[&](const std::vector<unsigned char>& pixels,const char* name){const auto i=(size_t(h/2)*w+w/2)*4;check(pixels[i]>10&&pixels[i+1]>10&&pixels[i+2]>5&&pixels[i+3]>=190&&pixels[i+3]<=192,name);};
    const auto distant=render(after.p,w,h,texture,buffer,5000);positiveCenter(distant,"highp view 5000 finite positive RGB and alpha");
    const auto scaled=render(after.p,w,h,texture,buffer,.0003f,.0001f);unsigned scaledMax=0;uint64_t scaledSum=0;for(size_t i=0;i<scaled.size();++i){auto delta=unsigned(std::abs(int(scaled[i])-int(b[i])));scaledMax=std::max(scaledMax,delta);scaledSum+=delta;}check(scaledMax<=2&&double(scaledSum)/scaled.size()<.1,"normal/view normalization invariant under scene scale .0001");
    std::array<GLfloat,sizeof(mesh)/sizeof(mesh[0])> zeroNormals{};std::copy(std::begin(mesh),std::end(mesh),zeroNormals.begin());for(size_t i=0;i<zeroNormals.size();i+=6)zeroNormals[i+3]=zeroNormals[i+4]=zeroNormals[i+5]=0;
    glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(zeroNormals),zeroNormals.data(),GL_STATIC_DRAW);
    const auto degenerateNormal=render(after.p,w,h,texture,buffer);positiveCenter(degenerateNormal,"zero source normal finite positive RGB and alpha");
    glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(mesh),mesh,GL_STATIC_DRAW);
    std::string zeroViewVertex=chosen->vertex;const std::string position="gl_Position = ProjMatrix * ViewPos;";const auto where=zeroViewVertex.find(position);check(where!=std::string::npos,"zero view fixture insert");
    zeroViewVertex.insert(where+position.size(),"WorldPos.xyz=CameraPosition.xyz;");Profile zeroView{"zero-view",zeroViewVertex.c_str(),chosen->fragment};auto zero=program(zeroView);
    check(linkWithMaterialCandidate(zero.p,glLinkProgram)==LinkResult::Improved,"zero view profile candidate");const auto degenerateView=render(zero.p,w,h,texture,buffer);positiveCenter(degenerateView,"zero view finite positive RGB and alpha");cleanup(zero);errors("degenerate and distant view");
    glDeleteBuffers(1,&buffer);glDeleteTextures(1,&texture);cleanup(before);cleanup(after);errors("cleanup");
    std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"positiveProfiles\":159,\"gradientProfiles\":1,\"newSkinnedMultiProfiles\":56,\"newSkinVariants\":168,\"oldPositiveProfiles\":82,\"newMultiProfiles\":20,\"negativeOriginalProfiles\":5,\"negativeReason\":\"manually combined envmap+detail flags0x10462 reference undeclared DetailTiling in untouched original FS; must pass through uncompiled\",\"glVersion\":\""<<version<<"\",\"requestedMajor\":"<<major<<",\"maxVaryingVectors\":"<<maxVaryings<<",\"meanAbsoluteRGBDifference\":"<<mad<<",\"changedPixels\":"<<changed<<",\"alphaIdentical\":"<<(alpha?"true":"false")<<",\"failures\":[";
    for(size_t i=0;i<failures.size();++i){if(i)std::cout<<',';std::cout<<'\"'<<failures[i]<<'\"';}
    std::cout<<"],\"images\":[{\"file\":\"before.rgba\",\"path\":\""<<out<<"-before.rgba\",\"width\":"<<w<<",\"height\":"<<h<<",\"lowerLeftOrigin\":true},{\"file\":\"after.rgba\",\"path\":\""<<out<<"-after.rgba\",\"width\":"<<w<<",\"height\":"<<h<<",\"lowerLeftOrigin\":true}]}\n";
    eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
    return failures.empty()?0:1;
}
