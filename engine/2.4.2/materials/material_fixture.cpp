#include "material_link.h"
#include "material_transform.h"
#include "fixtures/profiles.h"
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
    glBindAttribLocation(x.p,0,"Position");glBindAttribLocation(x.p,1,"Normal");glBindAttribLocation(x.p,2,"GlobalColor");
    return x;
}
static void cleanup(Program x){glDeleteProgram(x.p);if(glIsShader(x.v))glDeleteShader(x.v);if(glIsShader(x.f))glDeleteShader(x.f);}
static bool linked(GLuint p){GLint status=0;glGetProgramiv(p,GL_LINK_STATUS,&status);return status==GL_TRUE;}
static std::string source(GLuint s){GLint n=0;glGetShaderiv(s,GL_SHADER_SOURCE_LENGTH,&n);std::string t(n,'\0');GLsizei actual=0;glGetShaderSource(s,n,&actual,&t[0]);t.resize(actual);return t;}
static bool attachments(const Program& p){GLuint ids[2]{};GLsizei n=0;glGetAttachedShaders(p.p,2,&n,ids);return n==2&&((ids[0]==p.v&&ids[1]==p.f)||(ids[1]==p.v&&ids[0]==p.f));}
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
    std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"positiveProfiles\":45,\"negativeOriginalProfiles\":5,\"negativeReason\":\"manually combined envmap+detail flags0x10462 reference undeclared DetailTiling in untouched original FS; must pass through uncompiled\",\"glVersion\":\""<<version<<"\",\"requestedMajor\":"<<major<<",\"maxVaryingVectors\":"<<maxVaryings<<",\"meanAbsoluteRGBDifference\":"<<mad<<",\"changedPixels\":"<<changed<<",\"alphaIdentical\":"<<(alpha?"true":"false")<<",\"failures\":[";
    for(size_t i=0;i<failures.size();++i){if(i)std::cout<<',';std::cout<<'\"'<<failures[i]<<'\"';}
    std::cout<<"],\"images\":[{\"file\":\"before.rgba\",\"path\":\""<<out<<"-before.rgba\",\"width\":"<<w<<",\"height\":"<<h<<",\"lowerLeftOrigin\":true},{\"file\":\"after.rgba\",\"path\":\""<<out<<"-after.rgba\",\"width\":"<<w<<",\"height\":"<<h<<",\"lowerLeftOrigin\":true}]}\n";
    eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
    return failures.empty()?0:1;
}
