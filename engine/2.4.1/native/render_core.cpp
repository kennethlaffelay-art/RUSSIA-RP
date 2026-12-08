#include "render_core.h"
#include "shaders.h"
#include "world_boundary_api.h"

#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <jni.h>
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <deque>
#include <iomanip>
#include <map>
#include <memory>
#include <mutex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace rrprender {
namespace {
constexpr GLenum kReadFramebuffer=0x8CA8, kDrawFramebuffer=0x8CA9;
constexpr GLenum kReadBinding=0x8CAA, kDrawBinding=0x8CA6;
constexpr GLenum kVaoBinding=0x85B5, kUnpackBuffer=0x88EC, kUnpackBinding=0x88EF;
constexpr GLenum kRasterizerDiscard=0x8C89, kSamplerBinding=0x8919;
constexpr GLenum kReadBuffer=0x0C02, kDrawBuffer0=0x8825;
constexpr GLenum kTimestamp=0x8E28, kQueryAvailable=0x8867, kQueryResult=0x8866;
constexpr GLenum kGpuDisjoint=0x8FBB, kFramebufferSRGB=0x8DB9;
constexpr EGLint kEglColorSpace=0x309D, kEglSRGB=0x3089;
constexpr std::uint64_t kMaxPixels=8388608, kMaxBytes=48ULL*1024*1024;
using Clock=std::chrono::steady_clock;

struct Fault:std::runtime_error { GLenum error=GL_NO_ERROR; using std::runtime_error::runtime_error;Fault(const std::string& s,GLenum e):std::runtime_error(s),error(e){} };
template<class T> T proc(const char* name) {
    auto p=eglGetProcAddress(name);
    return p?reinterpret_cast<T>(p):reinterpret_cast<T>(dlsym(RTLD_DEFAULT,name));
}
bool containsExtension(const std::string& list,const char* name) {
    const std::string s=" "+list+" "; return s.find(" "+std::string(name)+" ")!=std::string::npos;
}
std::string glString(GLenum name) {const auto* p=glGetString(name);return p?reinterpret_cast<const char*>(p):"";}
GLenum drainErrors() {
    GLenum first=GL_NO_ERROR;
    for(int i=0;i<16;i++){GLenum e=glGetError();if(e==GL_NO_ERROR)break;if(first==GL_NO_ERROR)first=e;}
    return first;
}
void checked(const char* stage) {
    GLenum e=drainErrors();
    if(e!=GL_NO_ERROR){std::ostringstream s;s<<stage<<" GL error 0x"<<std::hex<<e;throw Fault(s.str(),e);}
}
std::string quoted(const std::string& value) {
    std::ostringstream s;s<<'"';
    for(unsigned char c:value.substr(0,1024)){
        if(c=='"'||c=='\\')s<<'\\'<<c;
        else if(c<32)s<<"\\u"<<std::hex<<std::setw(4)<<std::setfill('0')<<static_cast<int>(c)<<std::dec;
        else s<<c;
    }
    s<<'"';return s.str();
}
double millis(Clock::duration d){return std::chrono::duration<double,std::milli>(d).count();}
double smooth(double old,double value){return old==0?value:old*0.9+value*0.1;}

struct Api {
    using BindVao=void(*)(GLuint); using GenVao=void(*)(GLsizei,GLuint*); using DeleteVao=void(*)(GLsizei,const GLuint*);
    using BindSampler=void(*)(GLuint,GLuint);
    using ReadBuffer=void(*)(GLenum);using DrawBuffers=void(*)(GLsizei,const GLenum*);
    using Blit=void(*)(GLint,GLint,GLint,GLint,GLint,GLint,GLint,GLint,GLbitfield,GLenum);
    using GetStringI=const GLubyte*(*)(GLenum,GLuint);
    using GenQueries=void(*)(GLsizei,GLuint*);using DeleteQueries=void(*)(GLsizei,const GLuint*);
    using QueryCounter=void(*)(GLuint,GLenum);using GetQueryInt=void(*)(GLuint,GLenum,GLint*);
    using GetQuery64=void(*)(GLuint,GLenum,std::uint64_t*);
    using GetQueryInfo=void(*)(GLenum,GLenum,GLint*);
    using AttribDivisor=void(*)(GLuint,GLuint);
    BindVao bindVao=nullptr;GenVao genVao=nullptr;DeleteVao deleteVao=nullptr;
    BindSampler bindSampler=nullptr;ReadBuffer readBuffer=nullptr;
    DrawBuffers drawBuffers=nullptr;Blit blit=nullptr;
    GenQueries genQueries=nullptr;DeleteQueries deleteQueries=nullptr;QueryCounter queryCounter=nullptr;
    GetQueryInt getQueryInt=nullptr;GetQuery64 getQuery64=nullptr;
    GetQueryInfo callerQueryInfo=nullptr;
    AttribDivisor attribDivisor=nullptr;
    int es=2;bool vao=false,timer=false,highPrecision=false,srgbControl=false,floatTargets=false;
    GLint maxTexture=0,maxViewport[2]={0,0};
    std::string version,renderer,extensions;
    void probe(EGLDisplay display,EGLContext context){
        EGLint v=2;eglQueryContext(display,context,EGL_CONTEXT_CLIENT_VERSION,&v);es=v>=3?3:2;
        version=glString(GL_VERSION);renderer=glString(GL_RENDERER);
        if(es>=3){
            auto stringI=proc<GetStringI>("glGetStringi");GLint n=0;glGetIntegerv(0x821D,&n);
            if(stringI)for(int i=0;i<std::min(n,4096);i++){const auto* e=stringI(GL_EXTENSIONS,static_cast<GLuint>(i));if(e){extensions+=reinterpret_cast<const char*>(e);extensions+=' ';}}
            bindVao=proc<BindVao>("glBindVertexArray");genVao=proc<GenVao>("glGenVertexArrays");deleteVao=proc<DeleteVao>("glDeleteVertexArrays");
            bindSampler=proc<BindSampler>("glBindSampler");
            readBuffer=proc<ReadBuffer>("glReadBuffer");drawBuffers=proc<DrawBuffers>("glDrawBuffers");blit=proc<Blit>("glBlitFramebuffer");
            callerQueryInfo=proc<GetQueryInfo>("glGetQueryiv");
            if(!bindVao||!genVao||!deleteVao||!bindSampler||!readBuffer||!drawBuffers||!callerQueryInfo)throw Fault("missing GLES3 state API");
            vao=true;
        }else{
            extensions=glString(GL_EXTENSIONS);
            if(containsExtension(extensions,"GL_OES_vertex_array_object")){
                bindVao=proc<BindVao>("glBindVertexArrayOES");genVao=proc<GenVao>("glGenVertexArraysOES");deleteVao=proc<DeleteVao>("glDeleteVertexArraysOES");
                vao=bindVao&&genVao&&deleteVao;
            }
            if(containsExtension(extensions,"GL_EXT_occlusion_query_boolean"))callerQueryInfo=proc<GetQueryInfo>("glGetQueryivEXT");
            const char* divisorNames[]={"glVertexAttribDivisorANGLE","glVertexAttribDivisorEXT","glVertexAttribDivisorNV"};
            const char* divisorExtensions[]={"GL_ANGLE_instanced_arrays","GL_EXT_instanced_arrays","GL_NV_instanced_arrays"};
            for(int i=0;i<3;i++)if(containsExtension(extensions,divisorExtensions[i])){attribDivisor=proc<AttribDivisor>(divisorNames[i]);if(attribDivisor)break;}
            bool advertised=false;for(const char* e:divisorExtensions)advertised|=containsExtension(extensions,e);
            if(advertised&&!attribDivisor&&!vao)throw Fault("missing GLES2 instanced-attribute state API");
        }
        GLint precision=0,range[2]={0,0};glGetShaderPrecisionFormat(GL_FRAGMENT_SHADER,GL_HIGH_FLOAT,range,&precision);highPrecision=precision>0;
        glGetIntegerv(GL_MAX_TEXTURE_SIZE,&maxTexture);glGetIntegerv(GL_MAX_VIEWPORT_DIMS,maxViewport);
        srgbControl=containsExtension(extensions,"GL_EXT_sRGB_write_control");
        // RGBA16F renderability is optional on GLES3.0/3.1. GLES2 additionally
        // needs half-float texture filtering. A real FBO probe follows below.
        floatTargets=es>=3?(containsExtension(extensions,"GL_EXT_color_buffer_half_float")||containsExtension(extensions,"GL_EXT_color_buffer_float")||version.find("OpenGL ES 3.2")!=std::string::npos):
            (containsExtension(extensions,"GL_OES_texture_half_float")&&containsExtension(extensions,"GL_OES_texture_half_float_linear")&&containsExtension(extensions,"GL_EXT_color_buffer_half_float"));
        if(containsExtension(extensions,"GL_EXT_disjoint_timer_query")){
            genQueries=proc<GenQueries>("glGenQueriesEXT");deleteQueries=proc<DeleteQueries>("glDeleteQueriesEXT");
            queryCounter=proc<QueryCounter>("glQueryCounterEXT");getQueryInt=proc<GetQueryInt>("glGetQueryObjectivEXT");getQuery64=proc<GetQuery64>("glGetQueryObjectui64vEXT");
            auto queryInfo=proc<GetQueryInfo>("glGetQueryivEXT");GLint bits=0;if(queryInfo)queryInfo(kTimestamp,0x8864,&bits);
            timer=genQueries&&deleteQueries&&queryCounter&&getQueryInt&&getQuery64&&bits>0;
        }
    }
};

struct AttribState {
    GLint enabled=0,size=0,type=0,normalized=0,stride=0,buffer=0,divisor=0;void* pointer=nullptr;GLfloat current[4]={0,0,0,1};
    void save(GLuint i,const Api& api){
        glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_ENABLED,&enabled);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_SIZE,&size);
        glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_TYPE,&type);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_NORMALIZED,&normalized);
        glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_STRIDE,&stride);glGetVertexAttribiv(i,GL_VERTEX_ATTRIB_ARRAY_BUFFER_BINDING,&buffer);
        glGetVertexAttribPointerv(i,GL_VERTEX_ATTRIB_ARRAY_POINTER,&pointer);glGetVertexAttribfv(i,GL_CURRENT_VERTEX_ATTRIB,current);
        if(api.attribDivisor)glGetVertexAttribiv(i,0x88FE,&divisor);
    }
    void restore(GLuint i,const Api& api)const{
        glBindBuffer(GL_ARRAY_BUFFER,static_cast<GLuint>(buffer));glVertexAttribPointer(i,size,static_cast<GLenum>(type),static_cast<GLboolean>(normalized),stride,pointer);
        if(enabled)glEnableVertexAttribArray(i);else glDisableVertexAttribArray(i);glVertexAttrib4fv(i,current);
        if(api.attribDivisor)api.attribDivisor(i,static_cast<GLuint>(divisor));
    }
};

// Every state changed by this module is restored even on initialization/capture failure.
struct StateGuard {
    Api& api;GLint program=0,active=0,arrayBuffer=0,vao=0,readFbo=0,drawFbo=0,unpackBuffer=0,viewport[4]={};
    GLint textures[3]={},samplers[3]={};GLboolean colorMask[4]={},depthMask=GL_TRUE;
    GLint unpackAlignment=4,unpackValues[5]={};
    static constexpr GLenum unpackEnums[5]={0x0CF2,0x0CF3,0x0CF4,0x806E,0x806D};
    std::array<AttribState,2> attribs;
    GLfloat generic[2][4]={{0,0,0,1},{0,0,0,1}};
    static constexpr GLenum flags[9]={GL_BLEND,GL_DEPTH_TEST,GL_SCISSOR_TEST,GL_STENCIL_TEST,GL_CULL_FACE,GL_DITHER,GL_SAMPLE_ALPHA_TO_COVERAGE,GL_SAMPLE_COVERAGE,GL_POLYGON_OFFSET_FILL};
    GLboolean enabled[9]={},rasterizer=GL_FALSE;
    bool defaultsSaved=false;GLint defaultRead=GL_BACK,defaultDraw=GL_BACK;
    explicit StateGuard(Api& a):api(a){
        glGetIntegerv(GL_CURRENT_PROGRAM,&program);glGetIntegerv(GL_ACTIVE_TEXTURE,&active);glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&arrayBuffer);
        glGetIntegerv(GL_VIEWPORT,viewport);glGetBooleanv(GL_COLOR_WRITEMASK,colorMask);glGetBooleanv(GL_DEPTH_WRITEMASK,&depthMask);
        glGetIntegerv(GL_UNPACK_ALIGNMENT,&unpackAlignment);
        // GLES3.0 queries SAMPLER_BINDING on the active texture unit. The indexed
        // desktop-GL query is not a portable GLES3.0 sampler-state query.
        for(int i=0;i<3;i++){glActiveTexture(GL_TEXTURE0+i);glGetIntegerv(GL_TEXTURE_BINDING_2D,&textures[i]);if(api.es>=3)glGetIntegerv(kSamplerBinding,&samplers[i]);}
        glActiveTexture(static_cast<GLenum>(active));
        if(api.vao){glGetIntegerv(kVaoBinding,&vao);if(api.es<3)for(int i=0;i<2;i++)glGetVertexAttribfv(i,GL_CURRENT_VERTEX_ATTRIB,generic[i]);}
        else{attribs[0].save(0,api);attribs[1].save(1,api);}
        if(api.es>=3){glGetIntegerv(kReadBinding,&readFbo);glGetIntegerv(kDrawBinding,&drawFbo);glGetIntegerv(kUnpackBinding,&unpackBuffer);rasterizer=glIsEnabled(kRasterizerDiscard);for(int i=0;i<5;i++)glGetIntegerv(unpackEnums[i],&unpackValues[i]);}
        else{glGetIntegerv(GL_FRAMEBUFFER_BINDING,&drawFbo);readFbo=drawFbo;}
        for(std::size_t i=0;i<flagsSize();i++)enabled[i]=glIsEnabled(flags[i]);
    }
    static constexpr std::size_t flagsSize(){return sizeof(flags)/sizeof(flags[0]);}
    void prepareDefault(){
        if(api.es>=3){
            glBindFramebuffer(kReadFramebuffer,0);glBindFramebuffer(kDrawFramebuffer,0);
            if(!defaultsSaved){glGetIntegerv(kReadBuffer,&defaultRead);glGetIntegerv(kDrawBuffer0,&defaultDraw);defaultsSaved=true;}
            api.readBuffer(GL_BACK);const GLenum back=GL_BACK;api.drawBuffers(1,&back);
        }else glBindFramebuffer(GL_FRAMEBUFFER,0);
    }
    void setPassState(){
        for(GLenum f:flags)glDisable(f);
        if(api.es>=3){glDisable(kRasterizerDiscard);glBindBuffer(kUnpackBuffer,0);for(GLenum e:unpackEnums)glPixelStorei(e,0);for(int i=0;i<3;i++)api.bindSampler(i,0);}
        glPixelStorei(GL_UNPACK_ALIGNMENT,1);
        glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glDepthMask(GL_FALSE);
    }
    ~StateGuard(){
        if(api.es>=3){
            if(defaultsSaved){glBindFramebuffer(kReadFramebuffer,0);api.readBuffer(static_cast<GLenum>(defaultRead));glBindFramebuffer(kDrawFramebuffer,0);const GLenum d=static_cast<GLenum>(defaultDraw);api.drawBuffers(1,&d);}
            glBindFramebuffer(kReadFramebuffer,static_cast<GLuint>(readFbo));glBindFramebuffer(kDrawFramebuffer,static_cast<GLuint>(drawFbo));
            glBindBuffer(kUnpackBuffer,static_cast<GLuint>(unpackBuffer));
            for(int i=0;i<5;i++)glPixelStorei(unpackEnums[i],unpackValues[i]);
            if(rasterizer)glEnable(kRasterizerDiscard);else glDisable(kRasterizerDiscard);
        }else glBindFramebuffer(GL_FRAMEBUFFER,static_cast<GLuint>(drawFbo));
        if(api.vao){api.bindVao(static_cast<GLuint>(vao));if(api.es<3)for(int i=0;i<2;i++)glVertexAttrib4fv(i,generic[i]);}
        else{attribs[0].restore(0,api);attribs[1].restore(1,api);}
        glBindBuffer(GL_ARRAY_BUFFER,static_cast<GLuint>(arrayBuffer));glUseProgram(static_cast<GLuint>(program));
        for(int i=0;i<3;i++){glActiveTexture(GL_TEXTURE0+i);glBindTexture(GL_TEXTURE_2D,static_cast<GLuint>(textures[i]));if(api.es>=3)api.bindSampler(i,static_cast<GLuint>(samplers[i]));}
        glActiveTexture(static_cast<GLenum>(active));glViewport(viewport[0],viewport[1],viewport[2],viewport[3]);
        glPixelStorei(GL_UNPACK_ALIGNMENT,unpackAlignment);
        glColorMask(colorMask[0],colorMask[1],colorMask[2],colorMask[3]);glDepthMask(depthMask);
        for(std::size_t i=0;i<flagsSize();i++){if(enabled[i])glEnable(flags[i]);else glDisable(flags[i]);}
    }
};
constexpr GLenum StateGuard::flags[9];
constexpr GLenum StateGuard::unpackEnums[5];

struct Program {GLuint id=0;GLint source=-1,other=-1,texel=-1,footprint=-1,direction=-1,bright=-1,bloom=-1,aa=-1,detail=-1,outputLinear=-1;GLsizei vertexCount=4;};
GLuint compile(GLenum type,const std::string& source){
    GLuint shader=glCreateShader(type);if(!shader)throw Fault("shader allocation failed");
    const char* text=source.c_str();glShaderSource(shader,1,&text,nullptr);glCompileShader(shader);GLint ok=0;glGetShaderiv(shader,GL_COMPILE_STATUS,&ok);
    if(!ok){char log[768]={};glGetShaderInfoLog(shader,sizeof(log)-1,nullptr,log);glDeleteShader(shader);throw Fault(std::string("shader compilation: ")+log);}
    return shader;
}
Program makeProgram(const Api& api,const char* body){
    const std::string version=api.es>=3?"#version 300 es\n":"#version 100\n";
    const std::string varyingPrecision=api.highPrecision?"highp ":"mediump ";
    std::string vertex=version+"precision highp float;\n"+(api.es>=3?"out ":"attribute vec2 a_position;varying ")+varyingPrecision+"vec2 v_uv;\n"+(api.es>=3?kVertexBodyES3:kVertexBody);
    std::string fragment=version+(api.highPrecision?"precision highp float;\n":"precision mediump float;\n")+
        (api.es>=3?"in ":"varying ")+varyingPrecision+"vec2 v_uv;\n"+
        (api.es>=3?"out vec4 outColor;\n#define SAMPLE texture\n#define OUTPUT outColor\n":"#define SAMPLE texture2D\n#define OUTPUT gl_FragColor\n")+body;
    GLuint vs=0,fs=0,p=0;
    try{
        vs=compile(GL_VERTEX_SHADER,vertex);fs=compile(GL_FRAGMENT_SHADER,fragment);p=glCreateProgram();if(!p)throw Fault("program allocation failed");
        glAttachShader(p,vs);glAttachShader(p,fs);glBindAttribLocation(p,0,"a_position");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);
        if(!ok){char log[768]={};glGetProgramInfoLog(p,sizeof(log)-1,nullptr,log);throw Fault(std::string("program link: ")+log);}
        glDetachShader(p,vs);glDetachShader(p,fs);glDeleteShader(vs);glDeleteShader(fs);
    }catch(...){if(p)glDeleteProgram(p);if(vs)glDeleteShader(vs);if(fs)glDeleteShader(fs);throw;}
    Program r;r.id=p;r.vertexCount=api.es>=3?3:4;r.source=glGetUniformLocation(p,"u_source");if(r.source<0)r.source=glGetUniformLocation(p,"u_fine");
    r.other=glGetUniformLocation(p,"u_coarse");if(r.other<0)r.other=glGetUniformLocation(p,"u_bloom");
    r.texel=glGetUniformLocation(p,"u_texel");r.footprint=glGetUniformLocation(p,"u_footprint");r.direction=glGetUniformLocation(p,"u_direction");r.bright=glGetUniformLocation(p,"u_bright");
    r.bloom=glGetUniformLocation(p,"u_bloomStrength");r.aa=glGetUniformLocation(p,"u_aa");r.detail=glGetUniformLocation(p,"u_detail");r.outputLinear=glGetUniformLocation(p,"u_outputLinear");return r;
}
struct Level {GLuint tex[2]={},fbo[2]={};int width=0,height=0;};
struct QueryPair {GLuint ids[2]={};bool pending=false;};
std::uint64_t memoryEstimate(int w,int h,bool floating=false);
struct Resources {
    GLuint capture=0,captureFbo=0,vbo=0,vao=0;Program down,blur,combine,composite;Level levels[3];QueryPair queries[4];int queryCursor=0;
    int width=0,height=0;bool ready=false,floatIntermediates=false;
    void destroy(Api& api){
        for(auto* p:{&down,&blur,&combine,&composite}){if(p->id)glDeleteProgram(p->id);p->id=0;}
        if(vbo)glDeleteBuffers(1,&vbo);if(vao&&api.vao)api.deleteVao(1,&vao);
        if(capture)glDeleteTextures(1,&capture);if(captureFbo)glDeleteFramebuffers(1,&captureFbo);
        for(auto& l:levels){glDeleteTextures(2,l.tex);glDeleteFramebuffers(2,l.fbo);}
        if(api.timer)for(auto& q:queries)api.deleteQueries(2,q.ids);
        *this=Resources{};
    }
    static GLuint texture(Api& api,int width,int height,bool floating=false){
        GLuint t=0;glGenTextures(1,&t);if(!t)throw Fault("texture allocation failed");glBindTexture(GL_TEXTURE_2D,t);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
        const GLint internal=api.es>=3?(floating?0x881A:0x8058):GL_RGBA;
        const GLenum type=floating?(api.es>=3?0x140B:0x8D61):GL_UNSIGNED_BYTE;
        glTexImage2D(GL_TEXTURE_2D,0,internal,width,height,0,GL_RGBA,type,nullptr);return t;
    }
    static GLuint framebuffer(GLuint texture){
        GLuint f=0;glGenFramebuffers(1,&f);if(!f)throw Fault("framebuffer allocation failed");glBindFramebuffer(GL_FRAMEBUFFER,f);
        glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,texture,0);
        if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){glDeleteFramebuffers(1,&f);throw Fault("RGBA8 framebuffer incomplete");}return f;
    }
    void create(Api& api,int w,int h){
        width=w;height=h;down=makeProgram(api,kDownsampleBody);blur=makeProgram(api,kBlurBody);combine=makeProgram(api,kCombineBody);composite=makeProgram(api,kCompositeBody);
        if(api.vao){api.genVao(1,&vao);if(!vao)throw Fault("vertex array allocation failed");api.bindVao(vao);}
        if(api.es<3){
            glGenBuffers(1,&vbo);if(!vbo)throw Fault("vertex buffer allocation failed");
            glBindBuffer(GL_ARRAY_BUFFER,vbo);const GLfloat vertices[]={-1,-1,1,-1,-1,1,1,1};glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
            glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,nullptr);
        }
        glActiveTexture(GL_TEXTURE0);capture=texture(api,w,h);captureFbo=framebuffer(capture);
        if(api.floatTargets&&memoryEstimate(w,h,true)<=kMaxBytes){
            GLuint probeTexture=0,probeFbo=0;
            try {
                probeTexture=texture(api,1,1,true);glGenFramebuffers(1,&probeFbo);
                if(!probeFbo)throw Fault("precision probe allocation failed");
                glBindFramebuffer(GL_FRAMEBUFFER,probeFbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,probeTexture,0);
                const GLenum status=glCheckFramebufferStatus(GL_FRAMEBUFFER),error=drainErrors();
                glDeleteFramebuffers(1,&probeFbo);probeFbo=0;glDeleteTextures(1,&probeTexture);probeTexture=0;
                if(error!=GL_NO_ERROR)throw Fault("half-float precision probe GL error",error);
                floatIntermediates=status==GL_FRAMEBUFFER_COMPLETE;
            } catch(...) {
                if(probeFbo)glDeleteFramebuffers(1,&probeFbo);if(probeTexture)glDeleteTextures(1,&probeTexture);throw;
            }
        }
        int lw=std::max(1,(w+3)/4),lh=std::max(1,(h+3)/4);
        for(auto& l:levels){l.width=lw;l.height=lh;for(int i=0;i<2;i++){l.tex[i]=texture(api,lw,lh,floatIntermediates);l.fbo[i]=framebuffer(l.tex[i]);}lw=std::max(1,lw/2);lh=std::max(1,lh/2);}
        if(api.timer)for(auto& q:queries)api.genQueries(2,q.ids);
        checked("resource allocation");ready=true;
    }
    void vertices(Api& api){if(api.vao)api.bindVao(vao);if(api.es>=3)return;if(!api.vao&&api.attribDivisor)api.attribDivisor(0,0);glBindBuffer(GL_ARRAY_BUFFER,vbo);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,nullptr);}
};

struct Stats {
    bool enabled=false,aa=true,detail=true,floatIntermediates=false;int es=0,width=0,height=0,bloomLevels=3;std::uint64_t seen=0,processed=0,skipped=0,preexisting=0,reductions=0,gpuSamples=0,resourceBytes=0;
    double cpuMs=0,gpuMs=0,cadenceMs=0;std::string reason,version,renderer;
    bool worldMode=false,hudSeparated=false;
    std::uint64_t worldCalls=0,worldPasses=0,worldAcknowledged=0,worldDuplicateTickets=0,worldMissed=0;
};
struct Session {
    std::int64_t token=0;EGLContext context=EGL_NO_CONTEXT;EGLDisplay display=EGL_NO_DISPLAY;std::thread::id thread;
    std::atomic<bool> shutdown{false},invalidated{false};Api api;Resources resources;Stats stats,published;std::mutex statsMutex;
    std::atomic<bool> boundaryReady{false};
    bool worldMode=false,worldPending=false;
    std::uint64_t lastWorldTicket=0;
    EGLSurface worldSurface=EGL_NO_SURFACE;EGLint worldWidth=0,worldHeight=0;
    std::atomic<int> rejection{0};std::atomic<std::uint64_t> rejectedFrames{0};
    bool fatal=false,apiReady=false;int overBudget=0,cooldown=0;Clock::time_point lastFrame{};
    void publish(){std::lock_guard<std::mutex> l(statsMutex);published=stats;}
};
std::mutex gMutex;std::map<std::int64_t,std::shared_ptr<Session>> gSessions;std::deque<std::int64_t> gRetired;
bool retired(std::int64_t token){return std::find(gRetired.begin(),gRetired.end(),token)!=gRetired.end();}
std::shared_ptr<Session> find(std::int64_t token){std::lock_guard<std::mutex> l(gMutex);auto i=gSessions.find(token);return i==gSessions.end()?nullptr:i->second;}

void bindTexture(int unit,GLuint texture){glActiveTexture(GL_TEXTURE0+unit);glBindTexture(GL_TEXTURE_2D,texture);}
void draw(const Program& p,GLuint source,GLuint other=0){glUseProgram(p.id);bindTexture(0,source);if(p.source>=0)glUniform1i(p.source,0);if(p.other>=0){bindTexture(1,other);glUniform1i(p.other,1);}glDrawArrays(p.vertexCount==3?GL_TRIANGLES:GL_TRIANGLE_STRIP,0,p.vertexCount);}
void target(GLuint fbo,int w,int h){glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,w,h);}
std::uint64_t memoryEstimate(int w,int h,bool floating){
    std::uint64_t bytes=static_cast<std::uint64_t>(w)*h*4;w=std::max(1,(w+3)/4);h=std::max(1,(h+3)/4);
    for(int i=0;i<3;i++){bytes+=static_cast<std::uint64_t>(w)*h*(floating?16:8);w=std::max(1,w/2);h=std::max(1,h/2);}return bytes;
}
void pollTimers(Session& s){
    if(!s.api.timer)return;GLint disjoint=0;glGetIntegerv(kGpuDisjoint,&disjoint);
    for(auto& q:s.resources.queries){if(!q.pending)continue;GLint available=0;s.api.getQueryInt(q.ids[1],kQueryAvailable,&available);if(!available)continue;
        std::uint64_t start=0,end=0;s.api.getQuery64(q.ids[0],kQueryResult,&start);s.api.getQuery64(q.ids[1],kQueryResult,&end);q.pending=false;
        if(!disjoint&&end>=start&&end-start<1000000000ULL){s.stats.gpuMs=smooth(s.stats.gpuMs,static_cast<double>(end-start)/1000000.0);s.stats.gpuSamples++;}
    }
}
QueryPair* beginTimer(Session& s){
    if(!s.api.timer)return nullptr;auto& q=s.resources.queries[s.resources.queryCursor++%4];if(q.pending||!q.ids[0]||!q.ids[1])return nullptr;
    s.api.queryCounter(q.ids[0],kTimestamp);return &q;
}
void adapt(Session& s){
    if(s.stats.processed<12)return;if(s.cooldown>0){--s.cooldown;return;}
    const double own=s.stats.gpuSamples?s.stats.gpuMs:s.stats.cpuMs;
    const bool slow=own>3.0 || (s.stats.cadenceMs>21.0&&own>0.65);
    if(!slow){s.overBudget=0;return;}if(++s.overBudget<8)return;s.overBudget=0;s.cooldown=30;s.stats.reductions++;
    if(s.stats.bloomLevels>0)--s.stats.bloomLevels;else if(s.stats.aa)s.stats.aa=false;else if(s.stats.detail)s.stats.detail=false;
    else if(own>5.0){s.fatal=true;s.boundaryReady=false;s.stats.enabled=false;s.stats.reason="frame-budget-exceeded";}
}
bool outputIsSRGB(Session& s,EGLSurface surface){
    const char* ext=eglQueryString(s.display,EGL_EXTENSIONS);
    if(!ext||!containsExtension(ext,"EGL_KHR_gl_colorspace"))return false;
    EGLint color=0;if(!eglQuerySurface(s.display,surface,kEglColorSpace,&color)||color!=kEglSRGB)return false;
    return !s.api.srgbControl||glIsEnabled(kFramebufferSRGB);
}

bool render(Session& s,EGLSurface surface,int w,int h){
    StateGuard guard(s.api);guard.setPassState();
    if(s.resources.ready&&(w!=s.resources.width||h!=s.resources.height))s.resources.destroy(s.api);
    if(!s.resources.ready)s.resources.create(s.api,w,h);
    s.stats.floatIntermediates=s.resources.floatIntermediates;s.stats.resourceBytes=memoryEstimate(w,h,s.resources.floatIntermediates);
    Resources& r=s.resources;r.vertices(s.api);pollTimers(s);
    QueryPair* timer=beginTimer(s);
    guard.prepareDefault();GLint samples=0;glGetIntegerv(GL_SAMPLES,&samples);
    if(samples>1){
        if(s.api.es<3||!s.api.blit)throw Fault("multisample capture requires GLES3 resolve");
        glBindFramebuffer(kReadFramebuffer,0);glBindFramebuffer(kDrawFramebuffer,r.captureFbo);
        s.api.blit(0,0,w,h,0,0,w,h,GL_COLOR_BUFFER_BIT,GL_NEAREST);
    }else{bindTexture(0,r.capture);glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,w,h);}
    checked("default-surface capture");
    GLuint bloom=r.capture;
    const int count=s.stats.bloomLevels;
    for(int i=0;i<count;i++){
        Level& l=r.levels[i];GLuint input=i==0?r.capture:r.levels[i-1].tex[0];int iw=i==0?w:r.levels[i-1].width,ih=i==0?h:r.levels[i-1].height;
        target(l.fbo[0],l.width,l.height);glUseProgram(r.down.id);glUniform2f(r.down.texel,1.0f/iw,1.0f/ih);glUniform2f(r.down.footprint,static_cast<float>(iw)/l.width,static_cast<float>(ih)/l.height);glUniform1f(r.down.bright,i==0?1.0f:0.0f);draw(r.down,input);
        target(l.fbo[1],l.width,l.height);glUseProgram(r.blur.id);glUniform2f(r.blur.direction,1.0f/l.width,0);draw(r.blur,l.tex[0]);
        target(l.fbo[0],l.width,l.height);glUniform2f(r.blur.direction,0,1.0f/l.height);draw(r.blur,l.tex[1]);
    }
    if(count){bloom=r.levels[count-1].tex[0];for(int i=count-2;i>=0;i--){Level& l=r.levels[i];target(l.fbo[1],l.width,l.height);draw(r.combine,l.tex[0],bloom);bloom=l.tex[1];}}
    checked("offscreen postprocessing");
    if(s.shutdown.load()||s.invalidated.load())return false;
    guard.prepareDefault();glViewport(0,0,w,h);glUseProgram(r.composite.id);glUniform2f(r.composite.texel,1.0f/w,1.0f/h);
    glUniform1f(r.composite.bloom,count?0.085f:0.0f);glUniform1f(r.composite.aa,s.stats.aa?1.0f:0.0f);glUniform1f(r.composite.detail,s.stats.detail?0.45f:0.0f);glUniform1f(r.composite.outputLinear,outputIsSRGB(s,surface)?1.0f:0.0f);
    bindTexture(0,r.capture);bindTexture(1,bloom);glUniform1i(r.composite.source,0);glUniform1i(r.composite.other,1);
    checked("composite preflight");
    glDrawArrays(r.composite.vertexCount==3?GL_TRIANGLES:GL_TRIANGLE_STRIP,0,r.composite.vertexCount);checked("composite draw");
    if(timer){s.api.queryCounter(timer->ids[1],kTimestamp);timer->pending=true;}
    return true;
}
}

void onContextCreated(std::int64_t token){
    if(token<=0)return;EGLContext context=eglGetCurrentContext();EGLDisplay display=eglGetCurrentDisplay();
    if(context==EGL_NO_CONTEXT||display==EGL_NO_DISPLAY)return;
    {std::lock_guard<std::mutex> l(gMutex);if(retired(token))return;}
    auto session=std::make_shared<Session>();session->token=token;session->context=context;session->display=display;session->thread=std::this_thread::get_id();
    try{session->api.probe(display,context);session->apiReady=true;session->stats.enabled=true;session->stats.es=session->api.es;session->stats.version=session->api.version;session->stats.renderer=session->api.renderer;session->boundaryReady=true;}
    catch(const std::exception& e){session->fatal=true;session->boundaryReady=false;session->stats.reason=e.what();}
    session->publish();
    std::lock_guard<std::mutex> l(gMutex);if(retired(token))return;
    for(auto& item:gSessions)if(item.second->context==context&&item.second->display==display)item.second->invalidated.store(true);
    // Closed foreign contexts have already been destroyed (or will be destroyed by
    // their owner). Erase metadata only; never issue GL deletes against this context.
    for(auto i=gSessions.begin();i!=gSessions.end();)if((i->second->invalidated.load()||i->second->shutdown.load())&&i->first!=token)i=gSessions.erase(i);else++i;
    if(gSessions.size()>=16&&gSessions.find(token)==gSessions.end())return;
    // Abandon old-generation IDs. Deleting here could destroy unrelated new-context IDs.
    gSessions[token]=std::move(session);
}

static bool processFrameImpl(std::int64_t token,bool worldBoundary){
    auto s=find(token);if(!s)return false;
    int rejection=s->invalidated.load()?1:eglGetCurrentContext()!=s->context?2:eglGetCurrentDisplay()!=s->display?3:std::this_thread::get_id()!=s->thread?4:0;
    if(rejection){s->rejection.store(rejection);s->rejectedFrames.fetch_add(1);return false;}s->rejection.store(0);
    if(!worldBoundary&&s->worldMode&&!s->shutdown.load()&&!s->fatal) {
        bool acknowledge=false;
        if(s->worldPending) {
            EGLSurface draw=eglGetCurrentSurface(EGL_DRAW);EGLint width=0,height=0;
            GLint framebuffer=0;glGetIntegerv(s->api.es>=3?kDrawBinding:GL_FRAMEBUFFER_BINDING,&framebuffer);
            acknowledge=framebuffer==0&&draw!=EGL_NO_SURFACE&&draw==s->worldSurface&&
                eglGetCurrentSurface(EGL_READ)==draw&&
                eglQuerySurface(s->display,draw,EGL_WIDTH,&width)&&
                eglQuerySurface(s->display,draw,EGL_HEIGHT,&height)&&
                width==s->worldWidth&&height==s->worldHeight;
        }
        s->worldPending=false;s->stats.hudSeparated=acknowledge;
        if(acknowledge){s->stats.worldAcknowledged++;s->stats.reason.clear();}
        else{s->stats.worldMissed++;s->stats.reason="no-fresh-world-boundary";}
        // A successful world boundary owns this context's postprocessing stage.
        // Never re-process HUD or an already processed world on UI-only frames.
        s->publish();return acknowledge;
    }
    s->stats.seen++;
    // A delete-pending program, or an old executable retained after a failed
    // relink, can remain current. Switching away would make exact restoration
    // impossible. Defer rendering and cleanup without changing any binding.
    if(s->apiReady){
        GLint currentProgram=0;glGetIntegerv(GL_CURRENT_PROGRAM,&currentProgram);
        if(currentProgram!=0){
            GLint pending=GL_FALSE,linked=GL_FALSE;
            glGetProgramiv(static_cast<GLuint>(currentProgram),GL_DELETE_STATUS,&pending);
            glGetProgramiv(static_cast<GLuint>(currentProgram),GL_LINK_STATUS,&linked);
            if(pending||!linked){
                s->stats.reason=pending?(s->shutdown.load()?"shutdown-deferred-delete-pending-program":"delete-pending-caller-program"):
                    (s->shutdown.load()?"shutdown-deferred-failed-relink-program":"failed-relink-caller-program");
                s->stats.skipped++;s->publish();return false;
            }
        }
    }
    // Even glUseProgram during restoration is illegal while unpaused transform
    // feedback is active. Defer shutdown cleanup as well as rendering in that case.
    if(s->apiReady&&s->api.es>=3){GLboolean active=GL_FALSE;glGetBooleanv(0x8E24,&active);if(active){s->stats.reason=s->shutdown.load()?"shutdown-deferred-active-transform-feedback":"active-transform-feedback";s->stats.skipped++;s->publish();return false;}}
    if(s->shutdown.load()){
        if(s->apiReady){StateGuard guard(s->api);s->resources.destroy(s->api);}
        s->stats.enabled=false;s->stats.reason="shutdown";s->stats.skipped++;s->publish();return false;
    }
    if(s->fatal){s->stats.skipped++;s->publish();return false;}
    if(s->api.callerQueryInfo){
        const GLenum targets[]={0x8C2F,0x8D6A,0x8C88};
        const int count=s->api.es>=3?3:2;
        for(int i=0;i<count;i++){GLint current=0;s->api.callerQueryInfo(targets[i],0x8865,&current);if(current){s->stats.reason="active-caller-query";s->stats.skipped++;s->publish();return false;}}
    }
    EGLSurface surface=eglGetCurrentSurface(EGL_DRAW);EGLint width=0,height=0;
    if(surface==EGL_NO_SURFACE||eglGetCurrentSurface(EGL_READ)!=surface||!eglQuerySurface(s->display,surface,EGL_WIDTH,&width)||!eglQuerySurface(s->display,surface,EGL_HEIGHT,&height)||width<=0||height<=0){
        s->stats.reason="no-readable-draw-surface";s->stats.skipped++;s->publish();return false;
    }
    s->stats.width=width;s->stats.height=height;
    if(width>s->api.maxTexture||height>s->api.maxTexture||width>s->api.maxViewport[0]||height>s->api.maxViewport[1]||
       static_cast<std::uint64_t>(width)*height>kMaxPixels||memoryEstimate(width,height)>kMaxBytes||(!s->api.highPrecision&&std::max(width,height)>2048)){
        s->stats.reason="surface-exceeds-renderer-budget";s->stats.skipped++;s->publish();return false;
    }
    GLenum preexisting=drainErrors();if(preexisting!=GL_NO_ERROR){s->stats.preexisting++;s->stats.reason="preexisting-GL-error-consumed";s->stats.skipped++;s->publish();return false;}
    auto start=Clock::now();if(s->lastFrame!=Clock::time_point{}){double interval=millis(start-s->lastFrame);if(interval>0&&interval<250)s->stats.cadenceMs=smooth(s->stats.cadenceMs,interval);}s->lastFrame=start;
    bool result=false;
    try{
        result=render(*s,surface,width,height);
        if(result){
            s->stats.processed++;s->stats.reason.clear();s->stats.enabled=true;
            if(worldBoundary){
                // Commit before publishing diagnostic strings: a later allocation
                // failure must not cause another postprocess over the native HUD.
                s->worldMode=true;s->worldPending=true;s->worldSurface=surface;
                s->worldWidth=width;s->worldHeight=height;s->stats.worldMode=true;s->stats.worldPasses++;
            }
        }else{s->stats.skipped++;s->stats.reason="session-retired-before-composite";}
    }catch(const Fault& e){
        // StateGuard has restored the caller's bindings. Own IDs remain tied to this generation.
        if(e.error==0x0507){s->invalidated.store(true);s->resources=Resources{};}
        else if(!s->invalidated.load()&&eglGetCurrentContext()==s->context){StateGuard cleanup(s->api);s->resources.destroy(s->api);}
        s->fatal=true;s->boundaryReady=false;s->stats.enabled=false;s->stats.reason=e.what();s->stats.skipped++;
    }catch(const std::exception& e){
        if(!s->invalidated.load()&&eglGetCurrentContext()==s->context){StateGuard cleanup(s->api);s->resources.destroy(s->api);}
        s->fatal=true;s->boundaryReady=false;s->stats.enabled=false;s->stats.reason=e.what();s->stats.skipped++;
    }
    s->stats.cpuMs=smooth(s->stats.cpuMs,millis(Clock::now()-start));adapt(*s);s->publish();return result;
}

bool processFrame(std::int64_t token){return processFrameImpl(token,false);}

std::uint64_t worldBoundarySession() noexcept {
    try {
        std::lock_guard<std::mutex> lock(gMutex);std::uint64_t result=0;
        for(const auto& item:gSessions) {
            const auto& s=item.second;
            if(!s->boundaryReady.load()||s->invalidated.load()||s->shutdown.load())continue;
            if(result)return 0; // No arbitrary selection across active contexts.
            result=static_cast<std::uint64_t>(s->token);
        }
        return result;
    }catch(...){return 0;}
}

bool beforeHUD(std::uint64_t token,std::uint64_t ticket) noexcept {
    try {
        if(!token||token>0x7fffffffffffffffULL||!ticket)return false;
        const auto s=find(static_cast<std::int64_t>(token));
        if(!s||!s->boundaryReady.load()||s->shutdown.load()||s->invalidated.load())return false;
        if(eglGetCurrentContext()!=s->context||eglGetCurrentDisplay()!=s->display||std::this_thread::get_id()!=s->thread)return false;
        s->stats.worldCalls++;
        if(ticket<=s->lastWorldTicket){s->stats.worldDuplicateTickets++;s->publish();return false;}
        s->lastWorldTicket=ticket;s->worldPending=false;s->stats.hudSeparated=false;
        // Current-target FBO metadata is deliberately not inferred from an EGL
        // surface. Only a proven resolve to the actual default FBO is eligible.
        GLint draw=0,read=0,viewport[4]{};
        glGetIntegerv(s->api.es>=3?kDrawBinding:GL_FRAMEBUFFER_BINDING,&draw);
        if(s->api.es>=3)glGetIntegerv(kReadBinding,&read);else read=draw;
        glGetIntegerv(GL_VIEWPORT,viewport);
        EGLSurface surface=eglGetCurrentSurface(EGL_DRAW);EGLint width=0,height=0;
        if(draw||read||surface==EGL_NO_SURFACE||eglGetCurrentSurface(EGL_READ)!=surface||
           !eglQuerySurface(s->display,surface,EGL_WIDTH,&width)||!eglQuerySurface(s->display,surface,EGL_HEIGHT,&height)||
           width<=0||height<=0||viewport[0]!=0||viewport[1]!=0||viewport[2]!=width||viewport[3]!=height){
            s->stats.reason="world-boundary-target-not-proven-default";s->publish();return false;
        }
        return processFrameImpl(static_cast<std::int64_t>(token),true);
    }catch(...){return false;}
}

void requestShutdown(std::int64_t token){
    if(token<=0)return;std::lock_guard<std::mutex> l(gMutex);auto i=gSessions.find(token);if(i!=gSessions.end()){i->second->shutdown.store(true);i->second->boundaryReady=false;}
    if(!retired(token)){gRetired.push_back(token);if(gRetired.size()>128)gRetired.pop_front();}
}

std::string getStatsJSON(std::int64_t token){
    auto s=find(token);if(!s)return "{\"enabled\":false,\"failReason\":\"unknown-session\",\"framesSeen\":0,\"framesProcessed\":0}";
    Stats st;{std::lock_guard<std::mutex> l(s->statsMutex);st=s->published;}
    const int rejection=s->rejection.load();const auto rejectedFrames=s->rejectedFrames.load();
    if(rejection){const char* reasons[]={"","superseded-context-session","wrong-context","wrong-display","wrong-render-thread"};st.reason=reasons[rejection];}
    std::ostringstream out;out<<std::fixed<<std::setprecision(4);
    out<<"{\"session\":"<<token<<",\"enabled\":"<<(st.enabled&&!s->shutdown.load()&&!s->invalidated.load()&&!rejection?"true":"false")
       <<",\"shutdownRequested\":"<<(s->shutdown.load()?"true":"false")<<",\"failReason\":"<<quoted(st.reason)
       <<",\"esMajor\":"<<st.es<<",\"surfaceWidth\":"<<st.width<<",\"surfaceHeight\":"<<st.height
       <<",\"framesSeen\":"<<st.seen+rejectedFrames<<",\"framesProcessed\":"<<st.processed<<",\"framesSkipped\":"<<st.skipped+rejectedFrames
       <<",\"preexistingErrorsConsumed\":"<<st.preexisting<<",\"bloomLevels\":"<<st.bloomLevels<<",\"aaEnabled\":"<<(st.aa?"true":"false")
       <<",\"detailEnabled\":"<<(st.detail?"true":"false")<<",\"workingFormat\":"<<quoted(st.floatIntermediates?"RGBA16F-linear":"RGBA8-linear")<<",\"textureResourceBytes\":"<<st.resourceBytes
       <<",\"qualityReductions\":"<<st.reductions<<",\"elapsedMsEWMA\":"<<(st.gpuSamples?st.gpuMs:st.cpuMs)
       <<",\"cpuMsEWMA\":"<<st.cpuMs<<",\"gpuMsEWMA\":"<<st.gpuMs<<",\"frameIntervalMsEWMA\":"<<st.cadenceMs
       <<",\"timingSource\":"<<quoted(st.gpuSamples?"EXT_disjoint_timer_query":"CPU-enqueue-and-frame-cadence")
       <<",\"gpuSamples\":"<<st.gpuSamples<<",\"glVersion\":"<<quoted(st.version)<<",\"renderer\":"<<quoted(st.renderer)
       <<",\"captureFormat\":\"RGBA8-LDR\",\"bloomSpace\":\"linear-light\",\"bloomKernel\":\"exact-area-extraction-13tap-pyramid\",\"detailAlgorithm\":\"bounded-linear-CAS-weight\",\"postprocessVersion\":240,\"antialiasing\":\"directional-FXAA\",\"nativeHUDSeparated\":"<<(st.hudSeparated?"true":"false")
       <<",\"worldBoundaryMode\":"<<(st.worldMode?"true":"false")<<",\"worldBoundaryCalls\":"<<st.worldCalls<<",\"worldPasses\":"<<st.worldPasses<<",\"worldPresentationsAcknowledged\":"<<st.worldAcknowledged<<",\"worldDuplicateTicketsRejected\":"<<st.worldDuplicateTickets<<",\"worldPresentationsWithoutFreshBoundary\":"<<st.worldMissed
       <<",\"trueHDR\":false,\"maxResourceBytes\":"<<kMaxBytes<<"}";return out.str();
}
}

extern "C" JNIEXPORT void JNICALL Java_com_russiarp_render_NativeRenderer_onContextCreated(JNIEnv*,jclass,jlong token){try{rrprender::onContextCreated(token);}catch(...) {}}
extern "C" JNIEXPORT jboolean JNICALL Java_com_russiarp_render_NativeRenderer_processFrame(JNIEnv*,jclass,jlong token){try{return rrprender::processFrame(token)?JNI_TRUE:JNI_FALSE;}catch(...){return JNI_FALSE;}}
extern "C" JNIEXPORT void JNICALL Java_com_russiarp_render_NativeRenderer_requestShutdown(JNIEnv*,jclass,jlong token){try{rrprender::requestShutdown(token);}catch(...) {}}
extern "C" JNIEXPORT jstring JNICALL Java_com_russiarp_render_NativeRenderer_getStatsJSON(JNIEnv* env,jclass,jlong token){try{return env->NewStringUTF(rrprender::getStatsJSON(token).c_str());}catch(...){return env->NewStringUTF("{\"enabled\":false,\"failReason\":\"native-exception\"}");}}
extern "C" __attribute__((visibility("default"))) std::uint64_t RRP_Renderer_WorldBoundarySession_v1() noexcept {return rrprender::worldBoundarySession();}
extern "C" __attribute__((visibility("default"))) bool RRP_Renderer_BeforeHUD_v1(std::uint64_t session,std::uint64_t ticket) noexcept {return rrprender::beforeHUD(session,ticket);}
