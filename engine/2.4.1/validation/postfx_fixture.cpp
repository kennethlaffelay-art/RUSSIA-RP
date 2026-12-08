#include "render_core.h"
#include "shaders.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
static int W=128,H=128;
static bool mediump=false;
static unsigned checks=0;
static std::vector<std::string> failures;
static void check(bool b,const std::string& n){++checks;if(!b)failures.push_back(n);}
static GLuint shader(GLenum type,const std::string& src){GLuint s=glCreateShader(type);const char* p=src.c_str();glShaderSource(s,1,&p,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);if(!ok){char log[4096]{};glGetShaderInfoLog(s,sizeof(log),nullptr,log);throw std::runtime_error(log);}return s;}
static GLuint program(const char* body){
 const std::string precision=mediump?"mediump":"highp";
 const std::string vs="#version 100\nprecision highp float;attribute vec2 a_position;varying "+precision+" vec2 v_uv;\n"+std::string(rrprender::kVertexBody);
 const std::string fs="#version 100\nprecision "+precision+" float;varying "+precision+" vec2 v_uv;\n#define SAMPLE texture2D\n#define OUTPUT gl_FragColor\n"+std::string(body);
 GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs),p=glCreateProgram();glAttachShader(p,v);glAttachShader(p,f);glBindAttribLocation(p,0,"a_position");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);if(!ok)throw std::runtime_error("program link");glDeleteShader(v);glDeleteShader(f);return p;
}
static std::vector<unsigned char> read(int w,int h){std::vector<unsigned char> a(size_t(w)*h*4);glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,a.data());return a;}
static GLuint texture(const std::vector<unsigned char>& a,int w,int h){GLuint t;glGenTextures(1,&t);glBindTexture(GL_TEXTURE_2D,t);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,a.empty()?nullptr:a.data());return t;}
static std::vector<unsigned char> pixels(unsigned r,unsigned g,unsigned b,unsigned a=255){std::vector<unsigned char> out(W*H*4);for(size_t i=0;i<out.size();i+=4){out[i]=r;out[i+1]=g;out[i+2]=b;out[i+3]=a;}return out;}
static void save(const std::string& file,const std::vector<unsigned char>& a){std::ofstream f(file,std::ios::binary);f.write(reinterpret_cast<const char*>(a.data()),a.size());check(bool(f),"write owned image");}
static double decode(double v){return v<=.04045?v/12.92:std::pow((v+.055)/1.055,2.4);}
static double extraction(double c){const auto l=decode(c),k=std::clamp(l-.42,0.,.24);return std::max(l-.54,k*k/.4801);}
static GLuint down=0,composite=0,source=0,fbo=0,output=0,vbo=0;
static std::vector<unsigned char> draw(const std::vector<unsigned char>& input,bool bright,bool final=false){
 glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,output,0);check(glCheckFramebufferStatus(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE,"unit output framebuffer complete");
 const int dw=(W+3)/4,dh=(H+3)/4;
 glViewport(0,0,final?W:dw,final?H:dh);glDisable(GL_BLEND);glDisable(GL_SCISSOR_TEST);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);glDisable(GL_STENCIL_TEST);glDisable(GL_CULL_FACE);
 const auto p=final?composite:down;glUseProgram(p);glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,source);glTexSubImage2D(GL_TEXTURE_2D,0,0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,input.data());
 glUniform1i(glGetUniformLocation(p,"u_source"),0);glUniform2f(glGetUniformLocation(p,"u_texel"),1.f/W,1.f/H);glUniform2f(glGetUniformLocation(p,"u_footprint"),float(W)/dw,float(H)/dh);
 if(final){glUniform1f(glGetUniformLocation(p,"u_aa"),0);glUniform1f(glGetUniformLocation(p,"u_detail"),.45f);glUniform1f(glGetUniformLocation(p,"u_bloomStrength"),0);glUniform1f(glGetUniformLocation(p,"u_outputLinear"),0);glUniform1i(glGetUniformLocation(p,"u_bloom"),0);}else glUniform1f(glGetUniformLocation(p,"u_bright"),bright?1:0);
 glBindBuffer(GL_ARRAY_BUFFER,vbo);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,nullptr);glDrawArrays(GL_TRIANGLE_STRIP,0,4);auto a=read(final?W:dw,final?H:dh);check(glGetError()==GL_NO_ERROR,"unit draw GL clean");return a;
}
int main(int argc,char**argv){
 int major=3;std::string out="/data/local/tmp/postfx";for(int i=1;i<argc;i++){std::string a=argv[i];if(a=="--gles"&&i+1<argc)major=std::atoi(argv[++i]);else if(a=="--out"&&i+1<argc)out=argv[++i];else if(a=="--width"&&i+1<argc)W=std::atoi(argv[++i]);else if(a=="--height"&&i+1<argc)H=std::atoi(argv[++i]);else if(a=="--mediump")mediump=true;else return 2;}if(W<32||H<32||W>2048||H>2048)return 2;
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em,en;if(!eglInitialize(d,&em,&en))return 2;const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig cfg{};EGLint n=0;eglChooseConfig(d,attr,&cfg,1,&n);const EGLint pb[]={EGL_WIDTH,W,EGL_HEIGHT,H,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};auto surface=eglCreatePbufferSurface(d,cfg,pb);auto ctx=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ca);if(n!=1||surface==EGL_NO_SURFACE||ctx==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,ctx))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));check(version.find(major==3?"OpenGL ES 3":"OpenGL ES 2")==0,"actual GLES branch");
 try{
 down=program(rrprender::kDownsampleBody);composite=program(rrprender::kCompositeBody);source=texture(pixels(0,0,0),W,H);output=texture({},W,H);glGenFramebuffers(1,&fbo);const GLfloat q[]={-1,-1,1,-1,-1,1,1,1};glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(q),q,GL_STATIC_DRAW);
 double constantMaxError=0;
 for(bool bright:{false,true})for(unsigned c:{0U,32U,128U,204U,255U}){
  auto a=draw(pixels(c,c,c),bright);double e=(bright?extraction(c/255.):c/255.)*255,maxError=0;bool channels=true;for(size_t i=0;i<a.size();i+=4){maxError=std::max(maxError,std::abs(double(a[i])-e));channels&=a[i]==a[i+1]&&a[i]==a[i+2]&&a[i+3]==255;}check(channels,"constant channel and alpha");constantMaxError=std::max(constantMaxError,maxError);check(maxError<=1,"normalized kernel constant energy/bright CPU oracle");
 }
 std::array<double,16> energy{};unsigned nonzero=0;double pixelOracleMaxError=0;
 auto comparePixel=[&](const std::vector<unsigned char>& b,int px,int py){
  const int dw=(W+3)/4,dh=(H+3)/4;const double fw=double(W)/dw,fh=double(H)/dh;double maximum=0;
  for(int y=0;y<dh;y++)for(int x=0;x<dw;x++){
   const double ox=std::max(0.,std::min((x+1)*fw,double(px+1))-std::max(x*fw,double(px)));
   const double oy=std::max(0.,std::min((y+1)*fh,double(py+1))-std::max(y*fh,double(py)));
   const double expected=255*extraction(1)*ox*oy/(fw*fh);
   for(int c=0;c<3;c++)maximum=std::max(maximum,std::abs(double(b[4*(y*dw+x)+c])-expected));
  }
  pixelOracleMaxError=std::max(pixelOracleMaxError,maximum);check(maximum<=1.,"single pixel exact-area CPU oracle all output pixels");
 };
 for(unsigned phase=0;phase<16;phase++){
  auto a=pixels(0,0,0);const int px=W/2+phase%4,py=H/2+phase/4;const size_t at=4*(py*W+px);a[at]=a[at+1]=a[at+2]=255;auto b=draw(a,true);comparePixel(b,px,py);for(size_t i=0;i<b.size();i+=4)energy[phase]+=b[i];if(energy[phase]>0)nonzero++;if(phase==0)save(out+"-single-pixel-downsample.rgba",b);
 }
 check(nonzero==16,"single white pixel contributes bloom at every 4x4 phase");
 for(const auto xy:std::array<std::array<int,2>,8>{{{{0,0}},{{W-1,0}},{{0,H-1}},{{W-1,H-1}},{{W-1,H/2}},{{0,H/2}},{{W/2,0}},{{W/2,H-1}}}}){auto a=pixels(0,0,0);const size_t at=4*(xy[1]*W+xy[0]);a[at]=a[at+1]=a[at+2]=255;auto b=draw(a,true);comparePixel(b,xy[0],xy[1]);unsigned e=0;for(size_t i=0;i<b.size();i+=4)e+=b[i];check(e>0,"single pixel at source edge survives without pad duplication");}
 auto edge=pixels(0,0,0);for(int y=0;y<H;y++)for(int x=W/2;x<W;x++){size_t at=4*(y*W+x);edge[at]=edge[at+1]=edge[at+2]=255;}auto edgeOut=draw(edge,false,true);unsigned edgeExcursion=0;for(int y=0;y<H;y++)for(int x=0;x<W;x++){size_t at=4*(y*W+x);for(int c=0;c<3;c++)edgeExcursion=std::max(edgeExcursion,unsigned(std::abs(int(edgeOut[at+c])-(x<W/2?0:255))));}check(edgeExcursion<=1,"isolated CAS black/white edge has no overshoot or ringing");save(out+"-edge-composite.rgba",edgeOut);
 glBindFramebuffer(GL_FRAMEBUFFER,0);glViewport(0,0,W,H);glDisable(GL_DITHER);glEnable(GL_SCISSOR_TEST);for(int x=0;x<W;x++){glScissor(x,0,1,H);glClearColor(.3f,.4f,.5f,float(x)/float(W-1));glClear(GL_COLOR_BUFFER_BIT);}glDisable(GL_SCISSOR_TEST);auto alphaBefore=read(W,H);rrprender::onContextCreated(900001);check(rrprender::processFrame(900001),"actual runtime alpha fixture processed");auto alphaAfter=read(W,H);unsigned alphaMismatches=0;for(size_t i=3;i<alphaBefore.size();i+=4)alphaMismatches+=alphaBefore[i]!=alphaAfter[i];check(alphaMismatches==0,"actual runtime preserves source alpha byte for byte");const auto stats=rrprender::getStatsJSON(900001);rrprender::requestShutdown(900001);rrprender::processFrame(900001);save(out+"-runtime-alpha.rgba",alphaAfter);check(glGetError()==GL_NO_ERROR,"runtime final GL clean");
 glDeleteBuffers(1,&vbo);glDeleteTextures(1,&source);glDeleteTextures(1,&output);glDeleteFramebuffers(1,&fbo);glDeleteProgram(down);glDeleteProgram(composite);
 std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":\""<<version<<"\",\"checks\":"<<checks<<",\"width\":"<<W<<",\"height\":"<<H<<",\"forcedMediumpDeclarations\":"<<(mediump?"true":"false")<<",\"constantMaxRGBA8Error\":"<<constantMaxError<<",\"pixelExactAreaCPUOracleMaxRGBA8Error\":"<<pixelOracleMaxError<<",\"singlePixelNonzeroPhases\":"<<nonzero<<",\"singlePixelPhaseEnergyRGBA8\":[";for(size_t i=0;i<energy.size();i++){if(i)std::cout<<',';std::cout<<energy[i];}std::cout<<"],\"isolatedEdgeMaxExcursion\":"<<edgeExcursion<<",\"alphaMismatches\":"<<alphaMismatches<<",\"native\":"<<stats<<",\"failures\":[";for(size_t i=0;i<failures.size();i++){if(i)std::cout<<',';std::cout<<'"'<<failures[i]<<'"';}std::cout<<"],\"images\":[{\"file\":\"single-pixel-downsample.rgba\",\"width\":"<<(W+3)/4<<",\"height\":"<<(H+3)/4<<",\"lowerLeftOrigin\":true},{\"file\":\"edge-composite.rgba\",\"width\":"<<W<<",\"height\":"<<H<<",\"lowerLeftOrigin\":true},{\"file\":\"runtime-alpha.rgba\",\"width\":"<<W<<",\"height\":"<<H<<",\"lowerLeftOrigin\":true}],\"syntheticOnly\":true,\"physicalGameFrameVerified\":false}\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 2;}
 eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,ctx);eglDestroySurface(d,surface);eglTerminate(d);return failures.empty()?0:1;
}
