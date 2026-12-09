// Source-bound OFF component fixture. No Game/JNI/hook/network/application code.
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <map>
#include <string>
#include <vector>
#include "sky_sources.h"
using Pixel=std::array<unsigned char,4>;
[[maybe_unused]] static unsigned checks=0,draws=0,comparisons=0,offExact=0,metadataChecks=0;
[[maybe_unused]] static double worst=0.;[[maybe_unused]] static std::vector<std::string> failures;
[[maybe_unused]] static void check(bool v,const std::string& n){++checks;if(!v)failures.push_back(n);}
[[maybe_unused]] static bool token(const std::string& s,const std::string& t){size_t p=0;while((p=s.find(t,p))!=std::string::npos){const size_t e=p+t.size();if((!p||s[p-1]==' ')&&(e==s.size()||s[e]==' '))return true;p=e;}return false;}
[[maybe_unused]] static std::string esc(const std::string& s){std::string o;for(char c:s){if(c=='"'||c=='\\')o+='\\';if(c=='\n')o+="\\n";else o+=c;}return o;}
[[maybe_unused]] static GLuint shader(GLenum t,const char* text){GLuint s=glCreateShader(t);glShaderSource(s,1,&text,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);check(ok==GL_TRUE,"actual shader compile");if(!ok){char log[4096]{};glGetShaderInfoLog(s,sizeof(log),nullptr,log);failures.push_back(log);}return s;}
[[maybe_unused]] static GLuint program(const char* v,const char* f){GLuint p=glCreateProgram(),vs=shader(GL_VERTEX_SHADER,v),fs=shader(GL_FRAGMENT_SHADER,f);glAttachShader(p,vs);glAttachShader(p,fs);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,1,"GlobalColor");glBindAttribLocation(p,2,"TexCoord0");glBindAttribLocation(p,3,"Normal");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);check(ok==GL_TRUE,"actual program link");if(!ok){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);failures.push_back(log);}glDeleteShader(vs);glDeleteShader(fs);return p;}
using Metadata=std::map<std::string,std::pair<GLenum,GLint>>;
[[maybe_unused]] static Metadata meta(GLuint p,bool u){GLint n=0;glGetProgramiv(p,u?GL_ACTIVE_UNIFORMS:GL_ACTIVE_ATTRIBUTES,&n);Metadata m;for(GLint i=0;i<n;++i){char name[256]{};GLsizei len=0;GLint size=0;GLenum type=0;if(u)glGetActiveUniform(p,i,sizeof(name),&len,&size,&type,name);else glGetActiveAttrib(p,i,sizeof(name),&len,&size,&type,name);m[name]={type,size};}return m;}
[[maybe_unused]] static void vec(GLuint p,const char* n,std::initializer_list<float> values){GLint l=glGetUniformLocation(p,n);if(l<0)return;std::vector<float> a(values);if(a.size()==3)glUniform3fv(l,1,a.data());else glUniform4fv(l,1,a.data());}
[[maybe_unused]] static void scalar(GLuint p,const char* n,float v){GLint l=glGetUniformLocation(p,n);if(l>=0)glUniform1f(l,v);}
[[maybe_unused]] static double clamp(double x,double a=0.,double b=1.){return std::max(a,std::min(b,x));}
[[maybe_unused]] static double curve(double v,bool shoulder){return clamp(!shoulder?v:(v<=.75?v:.75+(v-.75)/(1+1.6*(v-.75))));}
static std::vector<Pixel> skyDraw(GLuint p,GLuint vbo,const SkyCase& c){
 glUseProgram(p);const float rays[]={1.4f,0,0,0, 0,0,.8f,0, 0,1,.25f,0, 0,0,0,1};const GLint matrix=glGetUniformLocation(p,"RayMatrix");glUniformMatrix4fv(matrix,1,GL_FALSE,rays);
 vec(p,"SkyTop",{c.top[0],c.top[1],c.top[2],1});vec(p,"SkyBottom",{c.bottom[0],c.bottom[1],c.bottom[2],1});vec(p,"SunCore",{c.core[0],c.core[1],c.core[2],c.core[3]});vec(p,"SunCorona",{c.corona[0],c.corona[1],c.corona[2],1});vec(p,"SunDirection",{c.sun[0],c.sun[1],c.sun[2],c.sun[3]});vec(p,"Atmosphere",{c.atmosphere[0],c.atmosphere[1],c.atmosphere[2],c.atmosphere[3]});
 glDisable(GL_BLEND);glBindBuffer(GL_ARRAY_BUFFER,vbo);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,16,nullptr);glDisableVertexAttribArray(2);glClearColor(.02f,.03f,.04f,0);glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLE_STRIP,0,4);++draws;glFinish();std::vector<Pixel> pixels(4096);glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());check(glGetError()==GL_NO_ERROR,"sky draw/readback clean");return pixels;
}
static std::vector<Pixel> cloudDraw(GLuint p,GLuint vbo,GLuint texture,const CloudCase& c,bool premult){
 const float vertices[]={-1,-1,c.bias[0],c.bias[1], 1,-1,c.bias[0]+c.scale[0],c.bias[1], -1,1,c.bias[0],c.bias[1]+c.scale[1], 1,1,c.bias[0]+c.scale[0],c.bias[1]+c.scale[1]};
 glUseProgram(p);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_DYNAMIC_DRAW);glEnableVertexAttribArray(0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,16,nullptr);glEnableVertexAttribArray(2);glVertexAttribPointer(2,2,GL_FLOAT,GL_FALSE,16,reinterpret_cast<void*>(8));
 vec(p,"TextureSize",{64,64,0,0});vec(p,"CloudTint",{c.tint[0],c.tint[1],c.tint[2],c.tint[3]});glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,premult?GL_NEAREST:GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,premult?GL_NEAREST:GL_LINEAR);glUniform1i(glGetUniformLocation(p,"CloudTexture"),0);
 if(c.blend){glEnable(GL_BLEND);glBlendEquation(GL_FUNC_ADD);glBlendFuncSeparate(GL_ONE,GL_ONE_MINUS_SRC_ALPHA,GL_ONE,GL_ONE_MINUS_SRC_ALPHA);}else glDisable(GL_BLEND);
 glClearColor(c.clear[0],c.clear[1],c.clear[2],c.clear[3]);glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLE_STRIP,0,4);++draws;glFinish();std::vector<Pixel> pixels(4096);glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());check(glGetError()==GL_NO_ERROR,"cloud draw/readback clean");return pixels;
}
int main(){
 const EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;check(eglInitialize(d,&em,&en),"EGL initialize");const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig config{};EGLint count=0;eglChooseConfig(d,attr,&config,1,&count);const EGLint pb[]={EGL_WIDTH,64,EGL_HEIGHT,64,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,config,pb);EGLContext context=eglCreateContext(d,config,EGL_NO_CONTEXT,ca);if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION)),renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER));GLint range[2]{},precision=0,uniformBudget=0;glGetShaderPrecisionFormat(GL_FRAGMENT_SHADER,GL_HIGH_FLOAT,range,&precision);glGetIntegerv(GL_MAX_FRAGMENT_UNIFORM_VECTORS,&uniformBudget);check(version.rfind("OpenGL ES 2.0 ",0)==0,"public actual ES2");check(precision>=23,"fragment highp23");GLint bits[4]{};glGetIntegerv(GL_RED_BITS,&bits[0]);glGetIntegerv(GL_GREEN_BITS,&bits[1]);glGetIntegerv(GL_BLUE_BITS,&bits[2]);glGetIntegerv(GL_ALPHA_BITS,&bits[3]);for(int b:bits)check(b==8,"RGBA8 framebuffer");glViewport(0,0,64,64);for(GLenum cap:{GL_BLEND,GL_DITHER,GL_CULL_FACE,GL_DEPTH_TEST,GL_SCISSOR_TEST})glDisable(cap);
 GLuint sky[2]={program(skyVertex,baseFragment),program(skyVertex,skyFragment)},cloud[2]={program(cloudVertex,straightFragment),program(cloudVertex,cloudFragment)};const auto nativeMeta=meta(sky[0],true),enhancedMeta=meta(sky[1],true);for(const auto& item:nativeMeta)check(enhancedMeta.count(item.first)&&enhancedMeta.at(item.first)==item.second,"shared owned sky uniform metadata");check(enhancedMeta.size()==7,"owned sky seven uniform objects");check(meta(sky[0],false)==meta(sky[1],false),"owned sky attributes exact");const auto cloudMeta=meta(cloud[1],true);check(cloudMeta.size()==3&&cloudMeta.at("TextureSize").first==GL_FLOAT_VEC4&&cloudMeta.at("CloudTexture").first==GL_SAMPLER_2D,"owned cloud uniform metadata");
 GLuint vbo=0;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);const float quad[]={-1,-1,0,0, 1,-1,1,0, -1,1,0,1, 1,1,1,1};glBufferData(GL_ARRAY_BUFFER,sizeof(quad),quad,GL_DYNAMIC_DRAW);
 unsigned skyCasesRun=0,cloudCasesRun=0;double cloudWorst=0.;unsigned haloWitnesses=0;
 for(size_t i=0;i<sizeof(skyCases)/sizeof(SkyCase);i++){
  const auto& c=skyCases[i];auto before=skyDraw(sky[0],vbo,c),after=skyDraw(sky[1],vbo,c);for(const auto& p:after)check(p[3]==255,"entire owned sky alpha255");if(c.atmosphere[0]<=0||c.atmosphere[2]>0){check(before==after,"zero-strength/underwater ownbaseline RGBA byteexact");++offExact;}
  for(unsigned which=0;which<2;which++)for(size_t s=0;s<sizeof(samples)/sizeof(samples[0]);s++){const auto& actual=(which?after:before)[samples[s][1]*64+samples[s][0]];for(unsigned ch=0;ch<4;ch++){const double error=std::abs(actual[ch]-skyExpected[i][which][s][ch]);worst=std::max(worst,error);check(error<=2.5,std::string("sky|")+c.name+"|variant="+std::to_string(which)+"|xy="+std::to_string(samples[s][0])+","+std::to_string(samples[s][1])+"|channel="+std::to_string(ch)+"|actual="+std::to_string(actual[ch])+"|expected="+std::to_string(skyExpected[i][which][s][ch]));++comparisons;}}
  ++skyCasesRun;
 }
 GLuint textures[2]{};glGenTextures(2,textures);const unsigned char* pixels[2]={cloudmaskedPixels,cloudhighPixels};
 for(unsigned texture=0;texture<2;texture++){
  glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,textures[texture]);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,64,64,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels[texture]);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
  for(size_t i=0;i<sizeof(cloudCases)/sizeof(CloudCase);i++){
   const auto& c=cloudCases[i];auto before=cloudDraw(cloud[0],vbo,textures[texture],c,false),after=cloudDraw(cloud[1],vbo,textures[texture],c,true);
   bool alphaNear=true;for(size_t p=0;p<after.size();p++)alphaNear&=std::abs(int(before[p][3])-int(after[p][3]))<=1;check(alphaNear,"entire cloud alpha preserved within1byte");
   if(c.tint[3]==0){bool zero=true;for(const auto& p:after)zero&=p==Pixel{0,0,0,0};check(zero,"zero tint alpha entire premultRGBA zero");++offExact;}
   if(!std::strcmp(c.name,"authored-centres")){bool exact=true;for(size_t p=0;p<after.size();p++)exact&=after[p][3]==pixels[texture][p*4+3];check(exact,"original authored texel-centre alpha byteexact");}
   bool halo=false;for(size_t p=0;p<after.size();p++)if(after[p][3]>4&&after[p][3]<250)for(unsigned ch=0;ch<3;ch++)halo|=int(after[p][ch])-int(before[p][ch])>=2;if(halo)++haloWitnesses;
   for(unsigned which=0;which<2;which++)for(size_t s=0;s<sizeof(samples)/sizeof(samples[0]);s++){const auto& actual=(which?after:before)[samples[s][1]*64+samples[s][0]];for(unsigned ch=0;ch<4;ch++){const double error=std::abs(actual[ch]-cloudExpected[texture][i][which][s][ch]);cloudWorst=std::max(cloudWorst,error);check(error<=2.5,"separate bilinear premult/straight/blend sample");++comparisons;}}
   ++cloudCasesRun;
  }
 }
 check(skyCasesRun==12&&cloudCasesRun==14&&draws==52,"bounded12sky14cloud52drawmatrix");check(haloWitnesses>0,"authored edge premult-filter halo witness");check(glGetError()==GL_NO_ERROR,"final GL clean");glDeleteTextures(2,textures);glDeleteBuffers(1,&vbo);for(GLuint p:sky)glDeleteProgram(p);for(GLuint p:cloud)glDeleteProgram(p);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
 std::cout<<"{\"schema\":\"rrp-owned-sky-cloud-Android-ES2-diagnostic-v2\",\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"skyCases\":"<<skyCasesRun<<",\"cloudCases\":"<<cloudCasesRun<<",\"drawCalls\":"<<draws<<",\"analyticChannelComparisons\":"<<comparisons<<",\"maxSkyChannelErrorByte\":"<<worst<<",\"maxCloudChannelErrorByte\":"<<cloudWorst<<",\"disabledExactChecks\":"<<offExact<<",\"haloWitnessCases\":"<<haloWitnesses<<",\"actualGLVersion\":\""<<esc(version)<<"\",\"renderer\":\""<<esc(renderer)<<"\",\"fragmentHighpBits\":"<<precision<<",\"fragmentUniformVectorBudget\":"<<uniformBudget<<",\"ownedContextClosed\":true,\"actualGame\":false,\"physicalGPU\":false,\"nativeProducer\":false,\"nativeGameSkyComparison\":false,\"failures\":[";for(size_t i=0;i<failures.size();i++){if(i)std::cout<<',';std::cout<<'"'<<esc(failures[i])<<'"';}std::cout<<"]}\n";return failures.empty()?0:1;
}
