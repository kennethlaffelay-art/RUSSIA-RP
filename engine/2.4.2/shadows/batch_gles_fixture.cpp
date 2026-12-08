#include "shadow_filter.h"
#include "draw_callback_guard.h"
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstring>
#include <fstream>
#include <functional>
#include <iostream>
#include <map>
#include <string>
#include <thread>
#include <vector>
using namespace rrp::shadowv2;
namespace rrp::shadowv2::legacy {
bool configure(const Api&); void managerEnter(); void managerLeave();
void afterShadowEnd(void*); void* projectedRaster(void*); bool resetForFixture();
}

namespace {
constexpr int N=1024;
struct Raster {GLuint texture{},fbo{};int width=N,height=N;};
struct Camera {Raster* raster{};};
std::array<uintptr_t,64> rw{};
std::vector<std::function<void()>> queue;
Camera* current{};
GLuint program{},buffer{};
GLint xyLocation{},colorLocation{},uvLocation{},sizeLocation{},textureLocation{};
unsigned passed{},failed{},allocations{},deletions{},getFailures{},setFailures{},createFailureAt{},drawFailureAt{},drawCalls{},slowDrawAt{};
unsigned successfulCreates{};
unsigned rwUnit{};
unsigned shaderFlags{};
float alphaModulate=1;
bool driver=true;
std::array<uintptr_t,16> mockGlobals{};
std::array<uint8_t,204> mockCode{},expectedMockCode{};
bool mockDrawGuard(){return drawCallbackMatches(reinterpret_cast<uintptr_t>(mockGlobals.data()),0x50,reinterpret_cast<uintptr_t>(mockCode.data()),mockCode.data(),expectedMockCode.data(),mockCode.size());}

std::vector<std::string> failures;
std::map<void*,bool> rasterAlive;
void check(bool value,const char* name){if(value)passed++;else{failed++;failures.emplace_back(name);}}
void flush(){for(auto& command:queue)command();queue.clear();glFinish();}
GLuint shader(GLenum type,const char* source) {
    GLuint s=glCreateShader(type);glShaderSource(s,1,&source,nullptr);glCompileShader(s);GLint good=0;glGetShaderiv(s,GL_COMPILE_STATUS,&good);
    if(!good){char log[512];glGetShaderInfoLog(s,sizeof log,nullptr,log);std::cerr<<log;std::exit(2);}return s;
}
Raster* raster() {
    auto r=new Raster;
    glGenTextures(1,&r->texture);glBindTexture(GL_TEXTURE_2D,r->texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,N,N,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
    glGenFramebuffers(1,&r->fbo);glBindFramebuffer(GL_FRAMEBUFFER,r->fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,r->texture,0);
    check(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE,"fixture-rgba-target-complete");
    rasterAlive[r]=true;return r;
}
void release(Raster* r){if(!r)return;GLuint texture=r->texture,fbo=r->fbo;rasterAlive[r]=false;queue.push_back([=]{glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&texture);});delete r;}
void construct(CameraStorage* s){*s={};}
void* create(CameraStorage* s,int exponent) {
    allocations++;if(createFailureAt&&allocations==createFailureAt)return nullptr;
    if(exponent!=10)return nullptr;
    auto c=new Camera;c->raster=raster();s->camera=c;s->texture=c->raster;successfulCreates++;return c;
}
void destroy(CameraStorage* s){auto c=static_cast<Camera*>(s->camera);if(c){release(c->raster);delete c;deletions++;}*s={};}
void* getRaster(const CameraStorage* s){return s&&s->camera?static_cast<Camera*>(s->camera)->raster:nullptr;}
bool dimensions(void* p,int& w,int& h){if(!p||!rasterAlive[p])return false;auto r=static_cast<Raster*>(p);w=r->width;h=r->height;return true;}
void* currentCamera(){return current;}
bool driverReady(){return driver&&mockDrawGuard();}
unsigned activeTextureUnit(){return rwUnit;}
bool shaderStateSafe(){return (shaderFlags&~0x30u)==0&&alphaModulate==1.0f;}
void* begin(void* p){if(current||!p)return nullptr;current=static_cast<Camera*>(p);GLuint f=current->raster->fbo;queue.push_back([=]{glBindFramebuffer(GL_FRAMEBUFFER,f);glViewport(0,0,N,N);});return p;}
void* end(void* p){if(current!=p)return nullptr;current=nullptr;queue.push_back([]{glBindFramebuffer(GL_FRAMEBUFFER,0);});return p;}
void* clear(void* p,const Color* color,int flags){if(!p||flags!=1)return nullptr;auto c=static_cast<Camera*>(p);GLuint f=c->raster->fbo;Color value=*color;queue.push_back([=]{glBindFramebuffer(GL_FRAMEBUFFER,f);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glDisable(GL_SCISSOR_TEST);glClearColor(value.r/255.f,value.g/255.f,value.b/255.f,value.a/255.f);glClear(GL_COLOR_BUFFER_BIT);glBindFramebuffer(GL_FRAMEBUFFER,0);});return p;}
int get(unsigned state,void* output) {
    if(getFailures){getFailures--;return 0;}
    if(state<1||state>20)return 0;
    if(state==1)std::memcpy(output,&rw[state],sizeof(uintptr_t));else{unsigned value=static_cast<unsigned>(rw[state]);std::memcpy(output,&value,sizeof(value));}
    return 1;
}
int set(unsigned state,void* value) {
    if(!current)return 0;
    if(setFailures){setFailures--;return 0;}
    if(state==21)return 0;
    if(state==29||state==30)return 1; // Exact native driver's no-op cases.
    if(state<1||state>20)return 0;
    rw[state]=reinterpret_cast<uintptr_t>(value);
    // Model native sampler side effects on the currently bound texture. This
    // deliberately catches a filter that changes sampler states before
    // unbinding a foreign RasterGradient texture.
    if(state==1||((state==2||state==9)&&rw[1])){
        GLuint texture=0;if(rw[1]){auto r=static_cast<Raster*>(reinterpret_cast<void*>(rw[1]));if(!rasterAlive[r])return 0;texture=r->texture;}
        const GLint filter=rw[9]==1?GL_NEAREST:GL_LINEAR,wrap=rw[2]==3?GL_CLAMP_TO_EDGE:GL_REPEAT;
        queue.push_back([=]{glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);if(texture){glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,filter);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,filter);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,wrap);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,wrap);}});
    }
    return 1;
}
int draw(unsigned type,Vertex* data,int count) {
    drawCalls++;if(slowDrawAt&&drawCalls==slowDrawAt)std::this_thread::sleep_for(std::chrono::milliseconds(4));
    if(drawFailureAt&&drawCalls==drawFailureAt)return 0;
    if(!((type==4&&count==4)||(type==3&&count==30))||!current||!rw[1])return 0;
    auto source=static_cast<Raster*>(reinterpret_cast<void*>(rw[1]));
    if(!rasterAlive[source])return 0;
    GLuint f=current->raster->fbo,t=source->texture;std::vector<Vertex> vertices(data,data+count);
    auto state=rw;
    queue.push_back([=]{
        glBindFramebuffer(GL_FRAMEBUFFER,f);glViewport(0,0,N,N);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
        glDisable(GL_DEPTH_TEST);glDisable(GL_STENCIL_TEST);glDisable(GL_SCISSOR_TEST);glDisable(GL_CULL_FACE);
        glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);glBlendFunc(GL_ONE,GL_ONE);
        glUseProgram(program);const float identity[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};const float projection[]={2.f/N,0,0,0,0,-2.f/N,0,0,0,0,1,0,-1,1,0,1};glUniformMatrix4fv(glGetUniformLocation(program,"ProjMatrix"),1,GL_FALSE,projection);glUniformMatrix4fv(glGetUniformLocation(program,"ViewMatrix"),1,GL_FALSE,identity);glUniformMatrix4fv(glGetUniformLocation(program,"ObjMatrix"),1,GL_FALSE,identity);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,t);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,state[9]==2?GL_LINEAR:GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,state[9]==2?GL_LINEAR:GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);glUniform1i(textureLocation,0);
        glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,static_cast<GLsizeiptr>(vertices.size()*sizeof(Vertex)),vertices.data(),GL_STREAM_DRAW);
        glEnableVertexAttribArray(xyLocation);glEnableVertexAttribArray(colorLocation);glEnableVertexAttribArray(uvLocation);
        glVertexAttribPointer(xyLocation,3,GL_FLOAT,GL_FALSE,sizeof(Vertex),nullptr);
        glVertexAttribPointer(colorLocation,4,GL_UNSIGNED_BYTE,GL_TRUE,sizeof(Vertex),reinterpret_cast<void*>(16));
        glVertexAttribPointer(uvLocation,2,GL_FLOAT,GL_FALSE,sizeof(Vertex),reinterpret_cast<void*>(20));glDrawArrays(type==3?GL_TRIANGLES:GL_TRIANGLE_STRIP,0,count);
    });return 1;
}
float nearZ(){return 0;}
Api functions(){return {construct,create,destroy,getRaster,dimensions,driverReady,activeTextureUnit,shaderStateSafe,currentCamera,begin,end,clear,get,set,draw,nearZ};}
void reset() {
    check(resetForFixture(),"owned-filter-core-reset");flush();current=nullptr;rw.fill(0);
    rw[2]=1;rw[6]=1;rw[8]=1;rw[9]=1;rw[10]=5;rw[11]=6;rw[12]=0;rw[14]=1;rw[20]=2;
    // Unsupported state fields are deliberately nondefault sentinels. Core
    // must not query or overwrite them; exact native29/30 setters are no-ops.
    rw[21]=0x1234;rw[29]=0x5678;rw[30]=0x9abc;
    getFailures=setFailures=createFailureAt=drawFailureAt=drawCalls=slowDrawAt=rwUnit=shaderFlags=0;driver=true;alphaModulate=1;
    mockCode.fill(0x71);expectedMockCode=mockCode;mockGlobals.fill(0);mockGlobals[0x50/sizeof(uintptr_t)]=reinterpret_cast<uintptr_t>(mockCode.data());
    check(configure(functions()),"production-core-configured");
}
std::vector<uint8_t> image(bool constant=false) {
    std::vector<uint8_t> out(N*N*4);
    for(int y=0;y<N;y++)for(int x=0;x<N;x++){
        const bool shape=(x>335&&x<690&&y>250&&y<780)||(x>225&&x<800&&y>480&&y<620);
        int v=shape?255:0;if(constant)v=173;
        // A native distance gradient is queued AFTER EndUpdate notification.
        int fade=constant?255:(255-y/8);
        for(int k=0;k<4;k++)out[(y*N+x)*4+k]=static_cast<uint8_t>(v*fade/255);
    }
    return out;
}
void upload(Raster* r,const std::vector<uint8_t>& data){GLuint t=r->texture;queue.push_back([=]{glBindTexture(GL_TEXTURE_2D,t);glTexSubImage2D(GL_TEXTURE_2D,0,0,0,N,N,GL_RGBA,GL_UNSIGNED_BYTE,data.data());});}
std::vector<uint8_t> read(Raster* r){std::vector<uint8_t> data(N*N*4);glBindFramebuffer(GL_FRAMEBUFFER,r->fbo);glReadPixels(0,0,N,N,GL_RGBA,GL_UNSIGNED_BYTE,data.data());return data;}
std::array<GLint,4> sampler(Raster* r){std::array<GLint,4> values{};glBindTexture(GL_TEXTURE_2D,r->texture);const GLenum p[]={GL_TEXTURE_MIN_FILTER,GL_TEXTURE_MAG_FILTER,GL_TEXTURE_WRAP_S,GL_TEXTURE_WRAP_T};for(size_t n=0;n<values.size();n++)glGetTexParameteriv(GL_TEXTURE_2D,p[n],&values[n]);return values;}
void notify(Camera& cam){check(begin(&cam)!=nullptr,"native-shadow-camera-begin");check(end(&cam)!=nullptr,"native-shadow-camera-end");afterShadowEnd(&cam);}
void file(const std::string& path,const std::vector<uint8_t>& bytes){std::ofstream f(path,std::ios::binary);f.write(reinterpret_cast<const char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()));check(f.good(),"fixture-image-written");}
std::vector<uint8_t> reference(const std::vector<uint8_t>& input) {
    const int weight[]={16,64,95,64,16};std::vector<uint8_t> a(input.size()),b(input.size());
    for(int axis=0;axis<2;axis++){
        const auto& src=axis?a:input;auto& dst=axis?b:a;
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)for(int c=0;c<4;c++){
            double sum=0;for(int t=0;t<5;t++){int sx=axis?x:std::clamp(x+t-2,0,N-1),sy=axis?std::clamp(y+t-2,0,N-1):y;sum+=src[(sy*N+sx)*4+c]*weight[t]/255.0;}
            dst[(y*N+x)*4+c]=static_cast<uint8_t>(std::clamp(static_cast<int>(std::lround(sum)),0,255));
        }
    }return b;
}
}
int main(int argc,char** argv) {
    std::string prefix;int requested=0;
    if(argc==3){prefix=argv[1];requested=std::stoi(argv[2]);}
    else if(argc==5&&std::string(argv[1])=="--gles"&&std::string(argv[3])=="--out"){requested=std::stoi(argv[2]);prefix=argv[4];}
    else return 2;queue.reserve(2048);
    EGLDisplay display=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint major=0,minor=0;if(!eglInitialize(display,&major,&minor))return 3;
    EGLint configAttrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,requested==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig config{};EGLint count=0;if(!eglChooseConfig(display,configAttrs,&config,1,&count)||count!=1)return 4;
    EGLint surfaceAttrs[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE},contextAttrs[]={EGL_CONTEXT_CLIENT_VERSION,requested,EGL_NONE};
    EGLSurface surface=eglCreatePbufferSurface(display,config,surfaceAttrs);EGLContext context=eglCreateContext(display,config,EGL_NO_CONTEXT,contextAttrs);
    if(!eglMakeCurrent(display,surface,surface,context))return 5;
    std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));check(version.find("OpenGL ES "+std::to_string(requested))!=std::string::npos,"requested-actual-GLES-major-matches");
    const char* vs=R"GLSL(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;Out_Tex0 = TexCoord0;Out_Color = GlobalColor;})GLSL";
    const char* fs=R"GLSL(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;gl_FragColor = fcolor;})GLSL";
    GLuint vert=shader(GL_VERTEX_SHADER,vs),frag=shader(GL_FRAGMENT_SHADER,fs);program=glCreateProgram();glAttachShader(program,vert);glAttachShader(program,frag);glLinkProgram(program);
    GLint linked=0;glGetProgramiv(program,GL_LINK_STATUS,&linked);check(linked==GL_TRUE,"queued-Im2D-shader-linked");
    xyLocation=glGetAttribLocation(program,"Position");colorLocation=glGetAttribLocation(program,"GlobalColor");uvLocation=glGetAttribLocation(program,"TexCoord0");sizeLocation=glGetUniformLocation(program,"size");textureLocation=glGetUniformLocation(program,"Diffuse");glGenBuffers(1,&buffer);
    if(requested==3){GLuint vao=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);}

    unsigned abCases=0,abMaxError=0;uint64_t abDifferent=0;
    for(unsigned scenario=0;scenario<10;scenario++){
        std::vector<uint8_t> pixels(N*N*4);
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)for(int channel=0;channel<4;channel++){
            int value=0;
            switch(scenario){
            case 0:value=x%256;break; // all UNORM constants and ramps
            case 1:value=((x==0||x==N-1||y==0||y==N-1)||(x==512&&y==512))?255:0;break;
            case 2:value=((x+y)&1)?255:0;break;
            case 3:value=((x/3+y/5)&1)?255:0;break;
            case 4:value=((x*29+y*47+channel*63)^((x+y)<<2))&255;break;
            case 5:value=(x==y||x+1==y)?255:0;break;
            default:{double edge=512.0+(scenario-6)*.25;value=static_cast<int>(std::lround(255*std::clamp(x+.5-edge+1.0,0.0,1.0)));break;}
            }
            pixels[(y*N+x)*4+channel]=static_cast<uint8_t>(value);
        }
        reset();Camera a{raster()};upload(a.raster,pixels);flush();
        const auto caller=rw;managerEnter();notify(a);managerLeave();
        check(drawCalls==2,"candidate-exactly-two-native-draws-per-map");
        check(rw==caller,"batched-draw-restores-all-native-states");
        auto out=static_cast<Raster*>(projectedRaster(a.raster));check(out!=a.raster,"batch-route-active");
        flush();auto candidate=read(out);check(read(a.raster)==pixels,"batch-input-unchanged");
        release(a.raster);reset();
        check(legacy::resetForFixture(),"baseline-core-reset");check(legacy::configure(functions()),"baseline-core-configured");
        Camera b{raster()};upload(b.raster,pixels);flush();drawCalls=0;
        legacy::managerEnter();check(begin(&b)!=nullptr,"baseline-camera-begin");check(end(&b)!=nullptr,"baseline-camera-end");legacy::afterShadowEnd(&b);legacy::managerLeave();
        check(drawCalls==10,"baseline-exactly-ten-native-draws-per-map");
        auto baselineRaster=static_cast<Raster*>(legacy::projectedRaster(b.raster));check(baselineRaster!=b.raster,"baseline-route-active");
        flush();auto baseline=read(baselineRaster);unsigned mismatch=0;
        for(size_t n=0;n<baseline.size();n++){unsigned delta=static_cast<unsigned>(std::abs(int(candidate[n])-int(baseline[n])));abMaxError=std::max(abMaxError,delta);if(delta)mismatch++;}
        abDifferent+=mismatch;check(mismatch==0,"five-tap-batched-vs-baseline-byteexact-RGBA8");
        check(legacy::resetForFixture(),"baseline-scratch-cleanup");flush();release(b.raster);reset();abCases++;
    }

    reset();Camera original{raster()},sentinel{raster()};auto before=image();auto sentinelData=image(true);upload(sentinel.raster,sentinelData);flush();
    rasterWillBeDestroyed(sentinel.raster);check(stats().find("\"enabled\":true")!=std::string::npos,"pre-owner-untracked-destroy-does-not-disable-filter");
    auto saved=rw;managerEnter();notify(original);check(queue.size()>0,"native-commands-are-queued");
    upload(original.raster,before); // Simulates final native RasterGradient.
    check(projectedRaster(original.raster)==original.raster,"no-substitution-before-manager-finishes");managerLeave();
    check(rw==saved,"all-RW-state-and-unsupported-sentinels-restored");check(current==nullptr,"native-current-camera-restored");
    Raster* output=static_cast<Raster*>(projectedRaster(original.raster));check(output!=original.raster,"tracked-shadow-projection-substitutes-filtered-raster");
    flush();auto after=read(output);check(read(original.raster)==before,"original-shadow-texels-unchanged");check(read(sentinel.raster)==sentinelData,"unrelated-target-unchanged");
    auto expected=reference(before);uint64_t totalError=0;unsigned maxError=0,changed=0,soft=0;
    for(size_t n=0;n<after.size();n++){unsigned delta=static_cast<unsigned>(std::abs(int(after[n])-int(expected[n])));maxError=std::max(maxError,delta);totalError+=delta;if(after[n]!=before[n])changed++;if(after[n]>0&&after[n]<200)soft++;}
    check(maxError<=4,"GPU-filter-matches-normalized-separable-reference");check(changed>1000&&soft>1000,"nonzero-soft-shadow-edge-output");
    file(prefix+"-before.rgba",before);file(prefix+"-after.rgba",after);
    // Exact two-map resource cap and generic bindings remain original.
    Camera second{raster()},third{raster()};managerEnter();notify(second);notify(third);managerLeave();
    check(projectedRaster(second.raster)!=second.raster,"second-shadow-gets-owned-filter");check(projectedRaster(third.raster)==third.raster,"third-shadow-respects-two-map-cap");flush();
    rasterWillBeDestroyed(original.raster);check(projectedRaster(original.raster)==original.raster,"destroyed-original-invalidates-substitution");
    release(original.raster);release(second.raster);release(third.raster);release(sentinel.raster);reset();
    // The real RasterGradient path ends with a foreign texture still bound.
    // Exercise success and partial draw/set/allocation failure with nondefault
    // sampler sentinels. Both native states AND actual GLES texture parameters
    // must survive; none of those foreign pixels may change.
    for(unsigned failure=0;failure<4;failure++){
        Camera nativeShadow{raster()},boundGradient{raster()};upload(nativeShadow.raster,before);upload(boundGradient.raster,sentinelData);flush();
        glBindTexture(GL_TEXTURE_2D,boundGradient.raster->texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT);
        const auto originalSampler=sampler(boundGradient.raster);rw[1]=reinterpret_cast<uintptr_t>(boundGradient.raster);rw[2]=1;rw[9]=1;shaderFlags=0x30;saved=rw;
        if(failure==1)drawFailureAt=2;if(failure==2)setFailures=1;if(failure==3)createFailureAt=allocations+2;
        managerEnter();notify(nativeShadow);managerLeave();flush();
        check(rw==saved,"bound-gradient-native-states-restored");check(current==nullptr,"bound-gradient-current-camera-restored");check(sampler(boundGradient.raster)==originalSampler,"bound-gradient-nondefault-GLES-sampler-preserved");check(read(boundGradient.raster)==sentinelData,"bound-gradient-pixels-preserved");check(read(nativeShadow.raster)==before,"bound-gradient-original-shadow-pixels-preserved");
        auto filtered=static_cast<Raster*>(projectedRaster(nativeShadow.raster));
        if(!failure){check(filtered!=nativeShadow.raster,"bound-gradient-route-really-substitutes-filtered-raster");auto pixels=read(filtered);unsigned error=0;for(size_t n=0;n<pixels.size();n++)error=std::max(error,static_cast<unsigned>(std::abs(int(pixels[n])-int(expected[n]))));check(error<=4,"bound-gradient-filter-matches-reference");}
        else check(filtered==nativeShadow.raster,"bound-gradient-failure-uses-original-raster");
        release(nativeShadow.raster);release(boundGradient.raster);reset();
    }
    // Capture failure causes no queued draw and no RW state changes.
    Camera capture{raster()};saved=rw;getFailures=1;managerEnter();notify(capture);managerLeave();check(rw==saved,"capture-failure-preserves-RW-state");check(projectedRaster(capture.raster)==capture.raster,"capture-failure-falls-back-original");release(capture.raster);reset();
    Camera allocation{raster()};createFailureAt=allocations+2;saved=rw;managerEnter();notify(allocation);managerLeave();check(rw==saved,"partial-allocation-failure-preserves-state");check(projectedRaster(allocation.raster)==allocation.raster,"allocation-failure-falls-back-original");release(allocation.raster);reset();
    Camera drawFail{raster()};drawFailureAt=2;saved=rw;managerEnter();notify(drawFail);managerLeave();check(rw==saved,"draw-failure-restores-all-state");check(projectedRaster(drawFail.raster)==drawFail.raster,"draw-failure-keeps-original-projection");release(drawFail.raster);reset();
    Camera setFail{raster()};setFailures=1;saved=rw;managerEnter();notify(setFail);managerLeave();check(rw==saved,"setter-failure-restores-all-state");check(projectedRaster(setFail.raster)==setFail.raster,"setter-failure-keeps-original-projection");release(setFail.raster);reset();
    Camera slow{raster()};slowDrawAt=1;managerEnter();notify(slow);managerLeave();check(projectedRaster(slow.raster)==slow.raster,"enqueue-budget-permanently-falls-back");check(stats().find("cpu-enqueue-budget-exceeded")!=std::string::npos,"budget-reason-reported");release(slow.raster);reset();
    Camera invalidDriver{raster()};driver=false;saved=rw;managerEnter();notify(invalidDriver);managerLeave();check(rw==saved,"foreign-driver-does-not-change-state");check(projectedRaster(invalidDriver.raster)==invalidDriver.raster,"foreign-driver-keeps-original");release(invalidDriver.raster);reset();
    Camera otherUnit{raster()};rwUnit=1;saved=rw;managerEnter();notify(otherUnit);managerLeave();check(rw==saved&&rwUnit==1,"nonzero-active-unit-is-not-changed");check(drawCalls==0&&projectedRaster(otherUnit.raster)==otherUnit.raster,"nonzero-active-unit-falls-back-before-allocation");release(otherUnit.raster);reset();
    Camera alphaTest{raster()};shaderFlags=1;saved=rw;managerEnter();notify(alphaTest);managerLeave();check(rw==saved&&shaderFlags==1,"inherited-alpha-test-is-not-changed");check(drawCalls==0&&projectedRaster(alphaTest.raster)==alphaTest.raster,"alpha-test-falls-back-before-allocation");release(alphaTest.raster);reset();
    Camera alphaScale{raster()};alphaModulate=.5f;saved=rw;managerEnter();notify(alphaScale);managerLeave();check(rw==saved&&alphaModulate==.5f,"inherited-alpha-modulation-is-not-changed");check(drawCalls==0&&projectedRaster(alphaScale.raster)==alphaScale.raster,"alpha-modulation-falls-back-before-allocation");release(alphaScale.raster);reset();
    Camera materialFamily{raster()};shaderFlags=0x40;saved=rw;managerEnter();notify(materialFamily);managerLeave();check(rw==saved&&shaderFlags==0x40,"unproven-material-family-is-not-changed");check(drawCalls==0&&projectedRaster(materialFamily.raster)==materialFamily.raster,"unproven-material-family-falls-back-before-allocation");release(materialFamily.raster);reset();

    // Same CPU-only stable-driver selector as the native adapter. An unknown
    // pointer must be rejected before following foreign memory or allocating
    // or changing native filter state. Mutation is rejected as well.
    for(unsigned guardCase=0;guardCase<2;guardCase++){
        Camera guarded{raster()};saved=rw;const auto beforeAllocations=allocations;
        if(guardCase==0)mockGlobals[0x50/sizeof(uintptr_t)]=0xdeadbeef;
        else mockCode[17]^=0x40;
        check(!mockDrawGuard(),"actual-adapter-guard-rejects-foreign-or-mutated-submit");
        managerEnter();notify(guarded);managerLeave();
        check(rw==saved,"foreign-submit-rejected-before-state-change");
        check(drawCalls==0&&allocations==beforeAllocations,"foreign-submit-rejected-before-allocation-or-draw");
        check(projectedRaster(guarded.raster)==guarded.raster,"foreign-submit-preserves-original-projection");
        release(guarded.raster);reset();
    }
    check(mockDrawGuard(),"stable-native-submit-guard-accepts-identical-pointer-and-full-code");

    Camera foreignThread{raster()};managerEnter();notify(foreignThread);managerLeave();check(projectedRaster(foreignThread.raster)!=foreignThread.raster,"owner-thread-filter-established");flush();std::thread other([&]{rasterWillBeDestroyed(foreignThread.raster);});other.join();check(projectedRaster(foreignThread.raster)==foreignThread.raster,"foreign-thread-only-disables-substitution");managerEnter();managerLeave();check(stats().find("\"liveMaps\":0")!=std::string::npos,"native-owner-cleans-after-foreign-thread-signal");release(foreignThread.raster);reset();
    // A raster destroyed after EndUpdate notification must never be sampled.
    Camera doomed{raster()};managerEnter();notify(doomed);rasterWillBeDestroyed(doomed.raster);release(doomed.raster);managerLeave();check(drawCalls==0,"destroyed-pending-raster-is-not-used");reset();
    check(glGetError()==GL_NO_ERROR,"fixture-no-GLES-error");check(successfulCreates==deletions,"all-scratch-cameras-released");
    std::cout<<"{\"passed\":"<<(failed?"false":"true")<<",\"actualGLVersion\":\""<<version<<"\",\"abCases\":"<<abCases<<",\"abMaxPixelError\":"<<abMaxError<<",\"abDifferentComponents\":"<<abDifferent<<",\"nativeDrawsBeforePerMap\":10,\"nativeDrawsAfterPerMap\":2,\"glesRequested\":"<<requested<<",\"glVersion\":\""<<version<<"\",\"checks\":"<<(passed+failed)<<",\"failed\":"<<failed
      <<",\"maxPixelError\":"<<maxError<<",\"totalPixelError\":"<<totalError<<",\"changedComponents\":"<<changed<<",\"queuedNativeRWApiFixture\":true,\"capturedNativeIm2DShaderSourcesExecuted\":true,\"actualGameFrameVerified\":false,\"physicalPhoneVerified\":false,\"failures\":[";
    for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<'"'<<failures[n]<<'"';}
    std::cout<<"],\"images\":[{\"file\":\"before.rgba\",\"path\":\""<<prefix<<"-before.rgba\",\"width\":1024,\"height\":1024,\"lowerLeftOrigin\":true},{\"file\":\"after.rgba\",\"path\":\""<<prefix<<"-after.rgba\",\"width\":1024,\"height\":1024,\"lowerLeftOrigin\":true}],\"coreStats\":"<<stats()<<"}\n";
    eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);return failed?1:0;
}
