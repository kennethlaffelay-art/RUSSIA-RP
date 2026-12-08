#include "render_core.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
static unsigned checks=0;static std::vector<std::string> failures;
static void check(bool b,const std::string&s){checks++;if(!b)failures.push_back(s);}
static double decode(double x){return x<=.04045?x/12.92:std::pow((x+.055)/1.055,2.4);}
static double encode(double x){x=std::max(0.,x);return x<=.0031308?12.92*x:1.055*std::pow(x,1/2.4)-.055;}
static std::array<double,3> oracle(const std::array<unsigned,3>& input){std::array<double,3> c{};for(int n=0;n<3;n++)c[n]=decode(input[n]/255.);double l=c[0]*.2126+c[1]*.7152+c[2]*.0722,k=std::clamp(l-.42,0.,.24),bright=std::max(l-.54,k*k/.4801)/std::max(l,.0001);for(auto& x:c){x+=x*bright*.085;const double f=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14)*(3.16/2.54);x=x*.92+f*.08;}l=c[0]*.2126+c[1]*.7152+c[2]*.0722;for(auto&x:c)x=255*std::clamp(encode(std::max(0.,l+(x-l)*1.02)),0.,1.);return c;}
static std::vector<unsigned char> read(){std::vector<unsigned char>a(128*128*4);glReadPixels(0,0,128,128,GL_RGBA,GL_UNSIGNED_BYTE,a.data());return a;}
int main(int argc,char**argv){int major=3;std::string out="/data/local/tmp/colorspace";for(int n=1;n<argc;n++){std::string a=argv[n];if(a=="--gles"&&n+1<argc)major=std::atoi(argv[++n]);else if(a=="--out"&&n+1<argc)out=argv[++n];else return 2;}
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em,en;if(!eglInitialize(d,&em,&en))return 2;const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig cfg{};EGLint count=0;eglChooseConfig(d,attr,&cfg,1,&count);if(count!=1)return 2;const EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};auto context=eglCreateContext(d,cfg,EGL_NO_CONTEXT,ca);if(context==EGL_NO_CONTEXT)return 2;
 const std::string eglExtensions=eglQueryString(d,EGL_EXTENSIONS);const bool srgbAdvertised=eglExtensions.find("EGL_KHR_gl_colorspace")!=std::string::npos;
 std::string version;unsigned cases=0,srgbCases=0;bool srgbUnavailable=!srgbAdvertised;double worst=0,sourceWorst=0,crossWorst=0;std::vector<std::vector<unsigned char>> linear;
 const std::array<std::array<unsigned,3>,6> colors={{{0,0,0},{77,77,77},{128,128,128},{204,204,204},{190,140,75},{255,255,255}}};
 for(int space=0;space<2;space++){
  if(space&&!srgbAdvertised)continue;
  const EGLint pbLinear[]={EGL_WIDTH,128,EGL_HEIGHT,128,EGL_NONE};const EGLint pbSrgb[]={EGL_WIDTH,128,EGL_HEIGHT,128,0x309D,0x3089,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,cfg,space?pbSrgb:pbLinear);
  if(surface==EGL_NO_SURFACE){const auto error=eglGetError();if(space){std::cerr<<"sRGB surface unavailable EGLerror="<<error<<'\n';srgbUnavailable=true;continue;}std::cerr<<"linear surface creation failed EGLerror="<<error<<" ext="<<eglExtensions<<'\n';return 2;}
  check(eglMakeCurrent(d,surface,surface,context),"current colorspace surface");if(version.empty())version=reinterpret_cast<const char*>(glGetString(GL_VERSION));check(version.find(major==3?"OpenGL ES 3":"OpenGL ES 2")==0,"actual GLES branch");if(srgbAdvertised){EGLint actual=0;check(eglQuerySurface(d,surface,0x309D,&actual)&&actual==(space?0x3089:0x308A),"actual EGL surface colorspace");}
  const std::string ext=reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS));const bool writeControl=ext.find("GL_EXT_sRGB_write_control")!=std::string::npos;if(writeControl)glEnable(0x8DB9);
  for(size_t ci=0;ci<colors.size();ci++){
   glBindFramebuffer(GL_FRAMEBUFFER,0);glViewport(0,0,128,128);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glDisable(GL_BLEND);glDisable(GL_SCISSOR_TEST);glDisable(GL_DITHER);
   const auto& c=colors[ci];glClearColor(space?decode(c[0]/255.):c[0]/255.,space?decode(c[1]/255.):c[1]/255.,space?decode(c[2]/255.):c[2]/255.,.37);glClear(GL_COLOR_BUFFER_BIT);auto before=read();double inputError=0;for(int n=0;n<3;n++)inputError=std::max(inputError,std::abs(double(before[4*(64*128+64)+n])-c[n]));sourceWorst=std::max(sourceWorst,inputError);check(inputError<=1,"source sRGB/linear setup actual encoded bytes");
   const std::int64_t token=100001+space*10+ci;rrprender::onContextCreated(token);const bool processed=rrprender::processFrame(token);check(processed,"actual renderer colorspace pass");if(!processed)std::cerr<<rrprender::getStatsJSON(token)<<'\n';auto after=read();auto expected=oracle(c);double error=0;for(int n=0;n<3;n++)error=std::max(error,std::abs(double(after[4*(64*128+64)+n])-expected[n]));worst=std::max(worst,error);check(error<=2,"independent constant-color linear-light/display CPU oracle");bool alpha=true;for(size_t n=3;n<before.size();n+=4)alpha&=before[n]==after[n];check(alpha,"colorspace source alpha byte-exact");check(glGetError()==GL_NO_ERROR,"colorspace pass GL clean");
   if(!space)linear.push_back(after);else{double delta=0;for(size_t n=0;n<after.size();n++)delta=std::max(delta,std::abs(double(after[n])-linear[ci][n]));crossWorst=std::max(crossWorst,delta);check(delta<=2,"equivalent encoded source yields equivalent linear/sRGB final bytes");srgbCases++;}
   rrprender::requestShutdown(token);rrprender::processFrame(token);cases++;
   if(ci==4){std::ofstream f(out+(space?"-srgb.rgba":"-linear.rgba"),std::ios::binary);f.write(reinterpret_cast<const char*>(after.data()),after.size());}
  }
  eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroySurface(d,surface);
 }
 eglDestroyContext(d,context);eglTerminate(d);
 std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":\""<<version<<"\",\"checks\":"<<checks<<",\"colorCases\":"<<cases<<",\"srgbCases\":"<<srgbCases<<",\"srgbSurfaceUnavailable\":"<<(srgbUnavailable?"true":"false")<<",\"maxSourceSetupRGBA8Error\":"<<sourceWorst<<",\"maxCPUOracleRGBA8Error\":"<<worst<<",\"maxCrossColorspaceRGBA8Difference\":"<<crossWorst<<",\"failures\":[";for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<'"'<<failures[n]<<'"';}std::cout<<"],\"images\":[{\"file\":\"linear.rgba\",\"width\":128,\"height\":128,\"lowerLeftOrigin\":true}";if(srgbCases)std::cout<<",{\"file\":\"srgb.rgba\",\"width\":128,\"height\":128,\"lowerLeftOrigin\":true}";std::cout<<"],\"physicalGameFrameVerified\":false}\n";return failures.empty()?0:1;
}
