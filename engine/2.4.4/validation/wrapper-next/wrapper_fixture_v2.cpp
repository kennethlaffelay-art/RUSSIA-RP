// Isolated native EGL fixture. No Game, JNI, hooks, networking or app activities.
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>
#include "material_link.h"
#include "env_profiles.h"
#include "../../lighting/known_profiles.h"
#include "../../lighting/known_skin_profiles.h"
#include "../../lighting/multi-directional-next/known_multi_profiles.h"
#include "../../lighting/skinned-multi/known_skinned_multi_profiles.h"
#include "../../lighting/gradient-next/known_gradient_profile.h"
#include "../../lighting/gradient-next/gradient_transform.h"
#include "../../lighting/matte-next/known_matte_profiles.h"
#include "../../lighting/car-next/known_car_profiles.h"
#ifdef RRP_QA_PRELIT
#include "../../lighting/prelit-next/known_prelit_profiles.h"
#endif
using namespace rrp::materials;
struct Item {std::string name,family;const char* vertex;const char* fragment;bool valid{true};bool secondary{false};};
struct Program {GLuint p{},v{},f{};};
static std::vector<std::string> failures;
static unsigned checks=0,originalCalls=0,secondarySeen=0,newNormalsSeen=0;
static GLint forcedVaryings=-1;
static bool unavailablePrecision=false,unavailableCompiler=false,failCreate=false;
static GLuint observedProgram=0,originalVertex=0,originalFragment=0;
static std::string cloneVertex,cloneFragment;
static const char* forcedVersion=nullptr;static const char* forcedExtensions=nullptr;
static void check(bool ok,const std::string& name){++checks;if(!ok)failures.push_back(name);}
static void errors(const std::string& name){check(glGetError()==GL_NO_ERROR,name+" GL error");}
static std::string source(GLuint shader){GLint size=0;glGetShaderiv(shader,GL_SHADER_SOURCE_LENGTH,&size);if(size<1||size>65537)return {};std::string s(size,'\0');GLsizei actual=0;glGetShaderSource(shader,size,&actual,s.data());s.resize(actual);return s;}
extern "C" void __real_glGetIntegerv(GLenum,GLint*);
extern "C" void __wrap_glGetIntegerv(GLenum name,GLint* value){if(name==GL_MAX_VARYING_VECTORS&&forcedVaryings>=0){*value=forcedVaryings;return;}__real_glGetIntegerv(name,value);}
extern "C" void __real_glGetShaderPrecisionFormat(GLenum,GLenum,GLint*,GLint*);
extern "C" void __wrap_glGetShaderPrecisionFormat(GLenum shader,GLenum precision,GLint* range,GLint* value){if(unavailablePrecision){range[0]=range[1]=8;*value=8;return;}__real_glGetShaderPrecisionFormat(shader,precision,range,value);}
extern "C" void __real_glGetBooleanv(GLenum,GLboolean*);
extern "C" void __wrap_glGetBooleanv(GLenum name,GLboolean* value){if(name==GL_SHADER_COMPILER&&unavailableCompiler){*value=GL_FALSE;return;}__real_glGetBooleanv(name,value);}
extern "C" GLuint __real_glCreateShader(GLenum);
extern "C" GLuint __wrap_glCreateShader(GLenum type){return failCreate?0:__real_glCreateShader(type);}
extern "C" const GLubyte* __real_glGetString(GLenum);
extern "C" const GLubyte* __wrap_glGetString(GLenum name){if(name==GL_VERSION&&forcedVersion)return reinterpret_cast<const GLubyte*>(forcedVersion);if(name==GL_EXTENSIONS&&forcedVersion)return reinterpret_cast<const GLubyte*>(forcedExtensions?forcedExtensions:"");return __real_glGetString(name);}
extern "C" void __real_glAttachShader(GLuint,GLuint);
extern "C" void __wrap_glAttachShader(GLuint p,GLuint shader){
 if(p==observedProgram&&shader!=originalVertex&&shader!=originalFragment){GLint type=0;glGetShaderiv(shader,GL_SHADER_TYPE,&type);if(type==GL_VERTEX_SHADER)cloneVertex=source(shader);if(type==GL_FRAGMENT_SHADER)cloneFragment=source(shader);}
 __real_glAttachShader(p,shader);
}
static GLuint shader(GLenum type,const char* text,bool valid){auto s=glCreateShader(type);glShaderSource(s,1,&text,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);check((ok==GL_TRUE)==valid,"original compile expectation");return s;}
static Program create(const Item& item){Program p{glCreateProgram(),shader(GL_VERTEX_SHADER,item.vertex,true),shader(GL_FRAGMENT_SHADER,item.fragment,item.valid)};glAttachShader(p.p,p.v);glAttachShader(p.p,p.f);unsigned i=0;for(const char* n:{"Position","Normal","GlobalColor","TexCoord0","BoneWeight","BoneIndices"})glBindAttribLocation(p.p,i++,n);return p;}
static void cleanup(Program p){glDeleteProgram(p.p);if(glIsShader(p.v))glDeleteShader(p.v);if(glIsShader(p.f))glDeleteShader(p.f);}
static bool linked(GLuint p){GLint value=0;glGetProgramiv(p,GL_LINK_STATUS,&value);return value==GL_TRUE;}
static bool attachments(const Program& p){GLuint ids[2]{};GLsizei n=0;glGetAttachedShaders(p.p,2,&n,ids);return n==2&&((ids[0]==p.v&&ids[1]==p.f)||(ids[0]==p.f&&ids[1]==p.v));}
static std::vector<std::string> metadata(GLuint p,bool uniforms){GLint count=0;glGetProgramiv(p,uniforms?GL_ACTIVE_UNIFORMS:GL_ACTIVE_ATTRIBUTES,&count);check(count>=0&&count<=256,"metadata count bounded");std::vector<std::string> result;for(GLint i=0;i<count;i++){char name[256]{};GLsizei n=0;GLint size=0;GLenum type=0;if(uniforms)glGetActiveUniform(p,i,sizeof(name),&n,&size,&type,name);else glGetActiveAttrib(p,i,sizeof(name),&n,&size,&type,name);result.push_back(std::string(name)+":"+std::to_string(type)+":"+std::to_string(size));}std::sort(result.begin(),result.end());return result;}
static void original(GLuint p){++originalCalls;glLinkProgram(p);}
static void failFirstLink(GLuint p){
 ++originalCalls;
 if(originalCalls!=1){glLinkProgram(p);return;}
 GLuint ids[2]{};GLsizei n=0;glGetAttachedShaders(p,2,&n,ids);GLuint fragment=0;for(GLsizei i=0;i<n;i++){GLint t=0;glGetShaderiv(ids[i],GL_SHADER_TYPE,&t);if(t==GL_FRAGMENT_SHADER)fragment=ids[i];}
 const char* text="#version 100\nprecision mediump float;uniform highp vec4 ObjMatrix;void main(){gl_FragColor=ObjMatrix;}";
 const GLuint bad=shader(GL_FRAGMENT_SHADER,text,true);glDetachShader(p,fragment);glAttachShader(p,bad);glLinkProgram(p);check(!linked(p),"injected first link really fails");glDetachShader(p,bad);glAttachShader(p,fragment);glDeleteShader(bad);
}
static LinkResult run(const Program& p,LinkProgramFn fn=original){originalCalls=0;cloneVertex.clear();cloneFragment.clear();observedProgram=p.p;originalVertex=p.v;originalFragment=p.f;const auto before=successfulMaterialLinks();const auto r=linkWithMaterialCandidate(p.p,fn);const auto after=successfulMaterialLinks();if(r!=LinkResult::Improved)check(before.matte==after.matte&&before.prelit==after.prelit&&before.car==after.car&&before.secondary==after.secondary,"failed/skipped links do not increment success counters");observedProgram=0;return r;}
static void state(const Program& p,const Item& item){check(attachments(p),item.name+" original attachment identities");check(source(p.v)==item.vertex&&source(p.f)==item.fragment,item.name+" original source bytes");GLint active=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&active);check(active==0,item.name+" current program unchanged");errors(item.name);}
static void faults(const Item& item){
 {auto p=create(item);forcedVaryings=1;check(run(p)==LinkResult::VaryingBudget,item.name+" varying budget fallback");forcedVaryings=-1;check(originalCalls==1&&linked(p.p),"budget original exactly once");state(p,item);cleanup(p);}
 {auto p=create(item);unavailablePrecision=true;check(run(p)==LinkResult::PrecisionUnavailable,item.name+" precision unavailable");unavailablePrecision=false;check(originalCalls==1&&linked(p.p),"precision original once");state(p,item);cleanup(p);}
 {auto p=create(item);unavailableCompiler=true;check(run(p)==LinkResult::CompilerUnavailable,item.name+" compiler unavailable");unavailableCompiler=false;check(originalCalls==1&&linked(p.p),"compiler original once");state(p,item);cleanup(p);}
 {auto p=create(item);failCreate=true;check(run(p)==LinkResult::CloneCompileFailed,item.name+" clone allocation refusal");failCreate=false;check(originalCalls==1&&linked(p.p),"clone failure original once");state(p,item);cleanup(p);}
 {auto p=create(item);check(run(p,failFirstLink)==LinkResult::CloneLinkFailed,item.name+" clone link rollback");check(originalCalls==2&&linked(p.p),"rollback original relink twice");state(p,item);cleanup(p);}
 {auto p=create(item);glDeleteShader(p.f);check(run(p)==LinkResult::PendingDelete,item.name+" pending shader fallback");check(originalCalls==1&&linked(p.p),"pending original once");state(p,item);cleanup(p);}
 {auto p=create(item);glLinkProgram(p.p);glUseProgram(p.p);check(run(p)==LinkResult::CurrentProgram,item.name+" bound program fallback");GLint active=0;glGetIntegerv(GL_CURRENT_PROGRAM,&active);check(GLuint(active)==p.p&&originalCalls==1&&linked(p.p),"bound executable/identity retained");glUseProgram(0);state(p,item);cleanup(p);}
 {auto p=create(item);GLuint peer=glCreateProgram();glAttachShader(peer,p.v);glAttachShader(peer,p.f);glLinkProgram(peer);const auto um=metadata(peer,true),am=metadata(peer,false);glUseProgram(peer);check(run(p)==LinkResult::Improved,item.name+" shared original shaders");GLint active=0;glGetIntegerv(GL_CURRENT_PROGRAM,&active);check(GLuint(active)==peer&&linked(peer)&&metadata(peer,true)==um&&metadata(peer,false)==am,"shared peer metadata preserved");glUseProgram(0);glDeleteProgram(peer);state(p,item);cleanup(p);}
 if(item.family=="env") {std::string extended=std::string(item.vertex)+"\nfloat qaUnusedFunction(){return .03125;}\n";Item preserved{item.name+"-unused-helper",item.family,extended.c_str(),item.fragment};auto p=create(preserved);check(run(p)==LinkResult::Improved,"legacy known reflection block tolerates unused helper");check(originalCalls==1&&linked(p.p)&&cloneVertex.find("qaUnusedFunction")!=std::string::npos,"legacy unused helper retained, not silently deleted");state(p,preserved);cleanup(p);}
 {std::string unknown=item.vertex;
 if(item.family=="env") {const auto at=unknown.find("F=.31");check(at!=std::string::npos,"legacy actual Fresnel literal exists");if(at!=std::string::npos)unknown.replace(at,5,"F=.32");}
 else unknown+="\nfloat qaUnknownFunction(){return .03125;}\n";Item changed{item.name+"-unknown",item.family,unknown.c_str(),item.fragment};auto p=create(changed);check(run(p)==LinkResult::Unknown,item.name+" changed semantic/full-source falls through");check(originalCalls==1&&linked(p.p),"unknown original once");state(p,changed);cleanup(p);}
}
static std::string escape(const std::string& s){std::string o;for(char c:s){if(c=='"'||c=='\\')o+='\\';if(c=='\n')o+="\\n";else o+=c;}return o;}
int main(int argc,char** argv){
 int major=3;for(int i=1;i+1<argc;i++)if(!std::strcmp(argv[i],"--gles"))major=std::atoi(argv[++i]);
 const EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;if(!eglInitialize(d,&em,&en))return 2;
 const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major>=3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig config{};EGLint count=0;eglChooseConfig(d,attr,&config,1,&count);
 const EGLint pb[]={EGL_WIDTH,64,EGL_HEIGHT,64,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,config,pb);EGLContext context=eglCreateContext(d,config,EGL_NO_CONTEXT,ca);if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));const std::string renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER));
 std::vector<Item> items;unsigned idx=0;for(const auto& p:profiles)items.push_back({"env-"+std::to_string(idx++),"env",p.vertex,p.fragment,p.expectedFragmentCompile});
 idx=0;for(const auto& p:lighting_detail::knownPairs)items.push_back({"lighting-"+std::to_string(idx++),"lighting",p.vertex,p.fragment});
 idx=0;for(const auto& p:skin_detail::knownSkinPairs)items.push_back({"skin-"+std::to_string(idx++),"skin",p.vertex,p.fragment});
 idx=0;for(const auto& p:multi_detail::knownPairs)items.push_back({"multi-"+std::to_string(idx++),"multi",p.vertex,p.fragment,true,true});
 idx=0;for(const auto& p:skinned_multi_detail::knownSkinPairs)items.push_back({"skinned-multi-"+std::to_string(idx++),"skinned-multi",p.vertex,p.fragment,true,true});
 items.push_back({"gradient","gradient",gradient_detail::originalVertex,gradient_detail::originalFragment});
 idx=0;for(const auto& p:matte_detail::knownPairs)items.push_back({"matte-"+std::to_string(idx++),"matte",p.vertex,p.fragment});
 idx=0;for(const auto& p:car_detail::knownPairs)items.push_back({"car-"+std::to_string(idx++),"car",p.vertex,p.fragment});
#ifdef RRP_QA_PRELIT
 idx=0;for(const auto& p:prelit_detail::knownPairs)items.push_back({"prelit-"+std::to_string(idx++),"prelit",p.vertex,p.fragment});
#endif
 const bool gradientCap=gradientDerivativesSupported(version,std::string())||gradientDerivativesSupported(version,reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS)));
 unsigned positive=0,invalid=0,improved=0;std::vector<std::string> testedFamilies;
 for(const auto& item:items){
  auto baseline=create(item);glLinkProgram(baseline.p);std::vector<std::string> um,am;if(item.valid){um=metadata(baseline.p,true);am=metadata(baseline.p,false);}cleanup(baseline);
  auto p=create(item);const auto statsBefore=successfulMaterialLinks();const auto result=run(p);const auto statsAfter=successfulMaterialLinks();const auto expected=!item.valid?LinkResult::Uncompiled:(item.family=="gradient"&&!gradientCap?LinkResult::Unknown:LinkResult::Improved);check(result==expected,item.name+" wrapper outcome");improved+=result==LinkResult::Improved;check(originalCalls==1,item.name+" original exactly once");check(linked(p.p)==item.valid,item.name+" expected link status");state(p,item);
  const bool ok=result==LinkResult::Improved;
  check(statsAfter.matte-statsBefore.matte==unsigned(ok&&item.family=="matte")&&statsAfter.prelit-statsBefore.prelit==unsigned(ok&&item.family=="prelit")&&statsAfter.car-statsBefore.car==unsigned(ok&&item.family=="car")&&statsAfter.secondary-statsBefore.secondary==unsigned(ok&&item.secondary),item.name+" successful component counters exact");
  if(item.valid){++positive;check(metadata(p.p,true)==um&&metadata(p.p,false)==am,item.name+" active metadata");const bool ss=cloneFragment.find("rrpSS_Coverage")!=std::string::npos;check(ss==item.secondary,item.name+" secondary selection after normal adapter");secondarySeen+=ss;if(item.family=="matte"||item.family=="car"||item.family=="prelit"){const bool normal=cloneVertex.find("rrpN_Transform(mat3(ObjMatrix)")!=std::string::npos;check(normal,item.name+" actual normal adapter");newNormalsSeen+=normal;}}
  else ++invalid;
  cleanup(p);
  if(item.valid&&(item.family!="gradient"||gradientCap)&&std::find(testedFamilies.begin(),testedFamilies.end(),item.family)==testedFamilies.end()){faults(item);testedFamilies.push_back(item.family);}
 }
 check(secondarySeen==76,"all76 secondary known-baseline activations");
 // Exact unsupported derivative capability remains an original-only path.
 for(const char* ext:{"","GL_OES_standard_derivatives_fake","prefixGL_OES_standard_derivatives"}){Item grad{"gradient-capability","gradient",gradient_detail::originalVertex,gradient_detail::originalFragment};auto p=create(grad);forcedVersion="OpenGL ES 2.0 QA";forcedExtensions=ext;check(run(p)==LinkResult::Unknown,"partial extension token rejected");forcedVersion=forcedExtensions=nullptr;check(originalCalls==1&&linked(p.p),"derivative rejection original once");state(p,grad);cleanup(p);}
 auto p=create(items[0]);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);check(run(p)==LinkResult::NoContext&&originalCalls==1,"no-context original-only path");eglMakeCurrent(d,surface,surface,context);cleanup(p);errors("final context restore");
 eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
 std::cout<<"{\"schema\":\"rrp-graphics244-integrated-wrapper-v1\",\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"positiveProfiles\":"<<positive<<",\"improvedPrograms\":"<<improved<<",\"gradientRuntimeCapability\":"<<(gradientCap?"true":"false")<<",\"invalidOriginalProfiles\":"<<invalid<<",\"secondaryActivations\":"<<secondarySeen<<",\"newNormalAdapters\":"<<newNormalsSeen<<",\"requestedGLES\":"<<major<<",\"actualGLVersion\":\""<<escape(version)<<"\",\"renderer\":\""<<escape(renderer)<<"\",\"GameFrame\":false,\"pixelReadbackCompared\":false,\"ownedContextClosed\":true,\"failures\":[";
 for(size_t i=0;i<failures.size();i++){if(i)std::cout<<',';std::cout<<'"'<<escape(failures[i])<<'"';}std::cout<<"]}\n";return failures.empty()?0:1;
}
