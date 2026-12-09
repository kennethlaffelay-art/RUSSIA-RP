// Standalone EGL intermediates only. No Game/JNI/native hooks/application code.
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#include "sources.h"
static unsigned checks=0,draws=0;
static std::vector<std::string> failures;
static void check(bool p,const char* s){++checks;if(!p)failures.emplace_back(s);}
static std::string escape(const std::string& s){std::string r;for(char c:s){if(c=='"'||c=='\\')r+='\\';if(c=='\n')r+="\\n";else r+=c;}return r;}
static GLuint shader(GLenum kind,const char* text){GLuint s=glCreateShader(kind);glShaderSource(s,1,&text,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);check(ok,"shader compile");if(!ok){char log[4096]{};glGetShaderInfoLog(s,sizeof(log),nullptr,log);failures.emplace_back(log);}return s;}
static GLuint program(const char* v,const char* f){GLuint p=glCreateProgram(),vs=shader(GL_VERTEX_SHADER,v),fs=shader(GL_FRAGMENT_SHADER,f);glAttachShader(p,vs);glAttachShader(p,fs);glBindAttribLocation(p,0,"Position");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);check(ok,"program link");if(!ok){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);failures.emplace_back(log);}glDeleteShader(vs);glDeleteShader(fs);return p;}
static void unit(double* v){const double s=std::max({std::abs(v[0]),std::abs(v[1]),std::abs(v[2])});for(int i=0;i<3;i++)v[i]/=s;const double d=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);for(int i=0;i<3;i++)v[i]/=d;}
static double expected(int x,int y,const SunCase& c,int mode){if(mode<2)return 1.;double r[]={double(1.4f)*(2*(x+.5)/64-1),1.,double(.8f)*(2*(y+.5)/64-1)+double(.25f)},s[]={c.sun[0],c.sun[1],c.sun[2]};unit(r);unit(s);return r[0]*s[0]+r[1]*s[1]+r[2]*s[2];}
static double decode(const unsigned char* p,int mode){const double value=(p[0]+p[1]/255.+p[2]/65025.)/255.;return mode<2?(value-.5)/128.+1.:(value-.5)/.499;}
int main(){
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;check(eglInitialize(d,&em,&en),"EGL initialize");const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig config{};EGLint n=0;eglChooseConfig(d,attr,&config,1,&n);const EGLint pb[]={EGL_WIDTH,64,EGL_HEIGHT,64,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,config,pb);EGLContext context=eglCreateContext(d,config,EGL_NO_CONTEXT,ca);if(n!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION)),renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER));GLint ranges[2]{},precision=0;glGetShaderPrecisionFormat(GL_FRAGMENT_SHADER,GL_HIGH_FLOAT,ranges,&precision);check(version.rfind("OpenGL ES 2.0 ",0)==0,"public ES2");check(precision>=23,"fragment highp23");for(GLenum token:{GL_RED_BITS,GL_GREEN_BITS,GL_BLUE_BITS,GL_ALPHA_BITS}){GLint bits=0;glGetIntegerv(token,&bits);check(bits==8,"RGBA8");}
 glViewport(0,0,64,64);for(GLenum cap:{GL_BLEND,GL_DITHER,GL_DEPTH_TEST,GL_CULL_FACE,GL_SCISSOR_TEST})glDisable(cap);const float vertices[]={-1,-1,1,-1,-1,1,1,1};GLuint vbo=0;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,8,nullptr);const float matrix[]={1.4f,0,0,0,0,0,.8f,0,0,1,.25f,0,0,0,0,1};std::string observations="[";bool first=true;
 for(const auto& variant:variants){GLuint p=program(skyVertex,variant.fragment);glUseProgram(p);glUniformMatrix4fv(glGetUniformLocation(p,"RayMatrix"),1,GL_FALSE,matrix);
  for(const auto& c:cases){for(int mode=0;mode<3;mode++){
   glUniform4fv(glGetUniformLocation(p,"SunDirection"),1,c.sun);const float control[]={float(mode),0,0,0};glUniform4fv(glGetUniformLocation(p,"DiagnosticControl"),1,control);glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLE_STRIP,0,4);++draws;glFinish();std::vector<unsigned char> data(64*64*4);glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE,data.data());check(glGetError()==GL_NO_ERROR,"draw/readback clean");double maximum=0,low=1.e30,high=-1.e30;
   for(int y=0;y<64;y++)for(int x=0;x<64;x++){const auto* a=&data[(y*64+x)*4];check(a[3]==255,"diagnostic alpha255");const double value=decode(a,mode);low=std::min(low,value);high=std::max(high,value);maximum=std::max(maximum,std::abs(value-expected(x,y,c,mode)));}
   char b[2048];std::snprintf(b,sizeof(b),"%s{\"normalization\":\"%s\",\"case\":\"%s\",\"mode\":%d,\"maxAbsoluteError\":%.12g,\"decodedRange\":[%.12g,%.12g],\"centerSamples\":[",first?"":",",variant.name,c.name,mode,maximum,low,high);observations+=b;first=false;
   for(int i=0;i<3;i++){const int x=31+i,y=31+i;const auto* a=&data[(y*64+x)*4];std::snprintf(b,sizeof(b),"%s{\"xy\":[%d,%d],\"decoded\":%.12g,\"expected\":%.12g,\"RGB\":[%u,%u,%u]}",i?",":"",x,y,decode(a,mode),expected(x,y,c,mode),a[0],a[1],a[2]);observations+=b;}observations+="]}";
  }}
  glDeleteProgram(p);
 }observations+="]";check(draws==27,"bounded27draws");glDeleteBuffers(1,&vbo);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
 std::printf("{\"schema\":\"rrp-owned-normalization-Android-intermediates-v1\",\"executionPassed\":%s,\"checks\":%u,\"drawCount\":%u,\"actualGLVersion\":\"%s\",\"renderer\":\"%s\",\"fragmentHighpBits\":%d,\"observations\":%s,\"ownedContextClosed\":true,\"actualGame\":false,\"nativeTransport\":false,\"physicalGPU\":false,\"failures\":[",failures.empty()?"true":"false",checks,draws,escape(version).c_str(),escape(renderer).c_str(),precision,observations.c_str());for(size_t i=0;i<failures.size();i++)std::printf("%s\"%s\"",i?",":"",escape(failures[i]).c_str());std::printf("]}\n");return failures.empty()?0:1;
}
