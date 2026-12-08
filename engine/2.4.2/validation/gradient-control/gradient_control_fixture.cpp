#include "gradient_transform.h"
#include "known_gradient_profile.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using namespace rrp::materials;
static unsigned checks{};static std::vector<std::string> failures;
static void check(bool b,const std::string&s){++checks;if(!b)failures.push_back(s);}
static std::string js(const std::string&s){std::string r="\"";for(char c:s){if(c=='\"'||c=='\\')r+='\\';if(static_cast<unsigned char>(c)>=32)r+=c;}return r+'\"';}
static GLuint shader(GLenum t,const std::string&s){GLuint o=glCreateShader(t);const char*p=s.c_str();glShaderSource(o,1,&p,nullptr);glCompileShader(o);GLint good=0;glGetShaderiv(o,GL_COMPILE_STATUS,&good);check(good==GL_TRUE,"actual shader compile");if(!good){char b[4096]{};glGetShaderInfoLog(o,sizeof(b),nullptr,b);std::cerr<<b<<'\n';}return o;}
static GLuint program(const std::string&v,const std::string&f){const GLuint a=shader(GL_VERTEX_SHADER,v),b=shader(GL_FRAGMENT_SHADER,f),p=glCreateProgram();glAttachShader(p,a);glAttachShader(p,b);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,2,"GlobalColor");glLinkProgram(p);GLint good=0;glGetProgramiv(p,GL_LINK_STATUS,&good);check(good==GL_TRUE,"actual shader link");if(!good){char s[4096]{};glGetProgramInfoLog(p,sizeof(s),nullptr,s);std::cerr<<s<<'\n';}glDetachShader(p,a);glDetachShader(p,b);glDeleteShader(a);glDeleteShader(b);return p;}
static constexpr int width=256,height=128;
using Color=std::array<double,4>;
struct Scene {const char* name;Color left,right;bool vertical=false;bool blend=false;double xmin=-1,xmax=1;};
static std::array<unsigned char,4> qaClear{};
static unsigned qaBlendPixels=0,qaMaxControlDelta=0;static unsigned qaBlendMode=0;static GLenum qaPrimitive=GL_TRIANGLES;
static std::vector<unsigned char> render(GLuint p,const Scene&s){
    std::vector<GLfloat> data;const std::array<std::array<float,2>,6> positions={{{-1,-1},{1,-1},{1,1},{-1,-1},{1,1},{-1,1}}};
    for(const auto&v:positions){data.insert(data.end(),{GLfloat(v[0]<0?s.xmin:s.xmax),v[1],0.f});const double t=(s.vertical?v[1]:v[0])*.5+.5;for(unsigned c=0;c<4;c++)data.push_back(GLfloat((s.left[c]*(1-t)+s.right[c]*t)/255.));}
    GLuint buffer=0;glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,GLsizeiptr(data.size()*sizeof(GLfloat)),data.data(),GL_STATIC_DRAW);
    glViewport(0,0,width,height);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);if(s.blend){glEnable(GL_BLEND);glBlendFunc(qaBlendMode==1||qaBlendMode==3?GL_ONE:GL_SRC_ALPHA,qaBlendMode>=2?GL_ONE:GL_ONE_MINUS_SRC_ALPHA);}else glDisable(GL_BLEND);glClearColor(.15f,.2f,.3f,.4f);glClear(GL_COLOR_BUFFER_BIT);glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,qaClear.data());glUseProgram(p);
    const GLfloat identity[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};for(const char*name:{"ObjMatrix","ViewMatrix","ProjMatrix"}){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,identity);}
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(2);glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,7*sizeof(GLfloat),nullptr);glVertexAttribPointer(2,4,GL_FLOAT,GL_FALSE,7*sizeof(GLfloat),reinterpret_cast<void*>(3*sizeof(GLfloat)));
    glDrawArrays(qaPrimitive,0,6);glFinish();std::vector<unsigned char> pixels(width*height*4);glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());glUseProgram(0);glBindBuffer(GL_ARRAY_BUFFER,0);glDeleteBuffers(1,&buffer);check(glGetError()==GL_NO_ERROR,"render GL errors");return pixels;
}
static double ideal(const Scene&s,int x,int y,unsigned c){const double t=(s.vertical?(y+.5)/height:(2.*(x+.5)/width-1-s.xmin)/(s.xmax-s.xmin));double value=std::clamp(s.left[c]*(1-t)+s.right[c]*t,0.,255.);if(s.blend&&c<3){const double a=std::clamp(s.left[3]*(1-t)+s.right[3]*t,0.,255.)/255.;const double background[]={.15,.2,.3};value=value*a+background[c]*255*(1-a);}return value;}
struct Metric {double blockMeanError=0,maxBlockError=0,bias=0;};
static Metric metric(const Scene&s,const std::vector<unsigned char>&p){Metric m;unsigned n=0;for(int y=0;y<height;y+=4)for(int x=0;x<width;x+=4)for(unsigned c=0;c<3;c++){double average=0,target=0;for(int j=0;j<4;j++)for(int i=0;i<4;i++){average+=p[4*((y+j)*width+x+i)+c]/16.;target+=ideal(s,x+i,y+j,c)/16.;}const double error=average-target;m.blockMeanError+=std::abs(error);m.maxBlockError=std::max(m.maxBlockError,std::abs(error));m.bias+=error;++n;}m.blockMeanError/=n;m.bias/=n;return m;}
static void write(const std::string&f,const std::vector<unsigned char>&p){std::ofstream o(f,std::ios::binary);o.write(reinterpret_cast<const char*>(p.data()),p.size());check(bool(o),"write laboratory RGBA image");}
int main(int argc,char**argv){
 int major=2;std::string out="/data/local/tmp/gradient";for(int n=1;n<argc;n++){const std::string a=argv[n];if(a=="--gles"&&n+1<argc)major=std::atoi(argv[++n]);else if(a=="--out"&&n+1<argc)out=argv[++n];else return 2;}if(major!=2&&major!=3)return 2;
 EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;if(d==EGL_NO_DISPLAY||!eglInitialize(d,&em,&en)){std::cout<<"{\"passed\":false,\"error\":\"eglInitialize\"}\n";return 2;}
 const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig cfg{};EGLint count=0;eglChooseConfig(d,ca,&cfg,1,&count);const EGLint sa[]={EGL_WIDTH,width,EGL_HEIGHT,height,EGL_NONE},aa[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,cfg,sa);EGLContext context=eglCreateContext(d,cfg,EGL_NO_CONTEXT,aa);if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));const std::string extensions=reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS));check(version.find(major==3?"OpenGL ES 3":"OpenGL ES 2")!=std::string::npos,"requested actual GL major");
 const bool derivatives=extensions.find("GL_OES_standard_derivatives")!=std::string::npos;
 const bool runtimeCapability=gradientDerivativesSupported(version,extensions);
 check(runtimeCapability==(major>=3||derivatives),"explicit core-or-advertised runtime capability gate");
 check(gradientDerivativesSupported("OpenGL ES 3.1 NVIDIA","")&&gradientDerivativesSupported("OpenGL ES 3.0","")&&gradientDerivativesSupported("OpenGL ES 2.0","GL_A GL_OES_standard_derivatives GL_B"),"core and exact extension tokens accepted");
 check(!gradientDerivativesSupported("OpenGL ES 2.0","")&&!gradientDerivativesSupported("OpenGL ES 2.0","GL_OES_standard_derivatives_fake")&&!gradientDerivativesSupported("OpenGL 3.1","")&&!gradientDerivativesSupported("OpenGL ES 3broken","")&&!gradientDerivativesSupported("OpenGL ES 2.0","prefixGL_OES_standard_derivatives"),"unsupported and false-positive capabilities rejected");
 // Lab-only transform execution below may measure behavior when capability is
 // absent. A runtime caller MUST skip it in that case, even if compile succeeds.
 GLint bits[4]{};for(unsigned c=0;c<4;c++)glGetIntegerv(GL_RED_BITS+c,&bits[c]);check(bits[0]==8&&bits[1]==8&&bits[2]==8&&bits[3]==8,"actual RGBA8 framebuffer");
 Candidate candidate;const char* reason=nullptr;check(makeGradientCandidate(gradient_detail::originalVertex,gradient_detail::originalFragment,8,candidate,reason),"exact shared untextured profile accepted");check(candidate.varyingVectors==2,"two declared varying vectors");
 const GLuint original=program(gradient_detail::originalVertex,gradient_detail::originalFragment),improved=program(candidate.vertex,candidate.fragment);
 for(const unsigned value:{0u,1u,16u,32u,64u,96u,127u,128u,160u,192u,224u,240u,254u,255u})for(const bool blend:{false,true}){const Scene s={"flat",{double(value),double(value),double(value),127},{double(value),double(value),double(value),127},false,blend};check(render(original,s)==render(improved,s),"flat RGBA byte-identical including native-style blend");}
 const std::array<Scene,8> scenes={{{"narrow-horizontal",{32,64,96,127},{34,66,98,191}}, {"narrow-vertical",{64,96,128,64},{66,98,130,224},true}, {"single-channel",{0,100,255,255},{0,102,255,255}}, {"wide-range",{8,8,8,100},{248,248,248,200}}, {"clipped-anchors",{-16,-16,-16,255},{271,271,271,255}}, {"alpha-blend",{32,64,96,64},{34,66,98,224},false,true}, {"alpha-only",{64,96,128,0},{64,96,128,255}}, {"alpha-only-blend",{64,96,128,0},{64,96,128,255},false,true}}};
 std::vector<Metric> beforeMetrics,afterMetrics;std::vector<unsigned char> witnessBefore,witnessAfter;
 for(unsigned index=0;index<scenes.size();index++){const auto&s=scenes[index];const auto a=render(original,s),b=render(improved,s);bool alphaEqual=true,constantEqual=true;int maxRGBDelta=0;for(size_t n=0;n<a.size();n+=4){alphaEqual&=a[n+3]==b[n+3];for(unsigned c=0;c<3;c++){maxRGBDelta=std::max(maxRGBDelta,std::abs(int(a[n+c])-int(b[n+c])));if(s.left[c]==s.right[c])constantEqual&=a[n+c]==b[n+c];}}check(alphaEqual,std::string(s.name)+" alpha byte-identical");check(constantEqual,std::string(s.name)+" constant RGB channels byte-identical");check(maxRGBDelta<=2,std::string(s.name)+" bounded RGB readback delta");const auto ma=metric(s,a),mb=metric(s,b);beforeMetrics.push_back(ma);afterMetrics.push_back(mb);if(index<2)check(mb.blockMeanError<=ma.blockMeanError*.5+.01,std::string(s.name)+" 4x4 mean error at least halved");if(!s.blend)check(std::abs(mb.bias)<.12,std::string(s.name)+" opaque unbiased linear target");else check(maxRGBDelta<=1,std::string(s.name)+" blended paired RGB change at most one byte");if(index>=6)check(a==b,std::string(s.name)+" alpha-only original RGBA path byte-identical");if(index==0){witnessBefore=a;witnessAfter=b;}
 }
 // Both fields use authored byte endpoints100/101. Different offscreen quad
 // positions place visible values within the same quantization bin. A later
 // deterministic postpass receives identical original RGBA8 and cannot tell
 // these two fields apart, whereas pre-quantization dither can retain the mean.
 const Scene lossA={"loss-A",{100,100,100,255},{101,101,101,255},false,false,-3,17};
 const Scene lossB={"loss-B",{100,100,100,255},{101,101,101,255},false,false,-7,13};
 const auto originalA=render(original,lossA),originalB=render(original,lossB),improvedA=render(improved,lossA),improvedB=render(improved,lossB);
 const bool identicalOriginal=originalA==originalB,differentImproved=improvedA!=improvedB;
 check(identicalOriginal,"two distinct byte-endpoint gradients collapse to identical actual RGBA8 before postprocessing");
 check(differentImproved,"pre-quantization gradient dither distinguishes lost fractional means");
 const auto lossBeforeA=metric(lossA,originalA),lossBeforeB=metric(lossB,originalB),lossAfterA=metric(lossA,improvedA),lossAfterB=metric(lossB,improvedB);
 check(lossAfterA.blockMeanError<lossBeforeA.blockMeanError&&lossAfterB.blockMeanError<lossBeforeB.blockMeanError,"both lost-field means recover closer to exact clipped interpolation");
 auto reject=[&](const std::string&v,const std::string&f,const char*label){Candidate c;c.vertex="unchanged";const char*r=nullptr;check(!makeGradientCandidate(v,f,8,c,r)&&c.vertex=="unchanged",label);};
 reject(std::string(gradient_detail::originalVertex)+"\n#define UNKNOWN 1",gradient_detail::originalFragment,"unknown directives rejected");reject(std::string(gradient_detail::originalVertex)+"\n/*",gradient_detail::originalFragment,"unterminated comment rejected");reject(std::string(gradient_detail::originalVertex)+std::string(1,'\0'),gradient_detail::originalFragment,"NUL rejected");reject(std::string(65537,' '),gradient_detail::originalFragment,"oversized source rejected");reject(candidate.vertex,candidate.fragment,"repeat transform rejected");
 {Candidate c;c.vertex="unchanged";const char*r=nullptr;check(!makeGradientCandidate(gradient_detail::originalVertex,gradient_detail::originalFragment,1,c,r)&&c.vertex=="unchanged"&&std::string(r)=="varying-budget","low varying safe fallback");}
 for(const std::string token:{"GlobalColor","ProjMatrix","Out_Color"}){std::string v=gradient_detail::originalVertex;const size_t at=v.find(token);v.replace(at,token.size(),"UNKNOWN_TOKEN");reject(v,gradient_detail::originalFragment,"altered source rejected");}

 // Independent GPU highp-RGB/no-dither control retains the original lowp alpha.
 const std::string controlFragment="#version 100\nprecision mediump float;varying lowp vec4 Out_Color;varying highp vec3 rrpG_Color;void main(){gl_FragColor=vec4(rrpG_Color,Out_Color.a);}";
 const GLuint control=program(candidate.vertex,controlFragment);
 for(qaBlendMode=0;qaBlendMode<4;qaBlendMode++){
 for(const GLenum primitive:{GLenum(GL_TRIANGLES),GLenum(GL_LINES),GLenum(GL_POINTS)}){qaPrimitive=primitive;for(const unsigned value:{0u,1u,16u,32u,64u,96u,127u,128u,160u,192u,224u,240u,254u,255u}){const Scene flat={"independent-flat",{double(value),double(value),double(value),127},{double(value),double(value),double(value),127},false,true};check(render(original,flat)==render(improved,flat),"flat triangles/lines/points four blend modes byte exact");}}qaPrimitive=GL_TRIANGLES;
 for(const Scene& scene:std::array<Scene,4>{{{"independent-alpha-ramp",{32,64,96,0},{34,66,98,255},false,true},{"independent-narrow",{100,100,100,127},{101,101,101,127},false,true},{"independent-alpha-only",{64,96,128,0},{64,96,128,255},false,true},{"independent-anchors",{0,0,0,32},{255,255,255,224},false,true}}}){
  for(const GLuint tested:{original,improved,control}){
   Scene opaque=scene;opaque.blend=false;const auto source=render(tested,opaque),blended=render(tested,scene);const auto background=qaClear;bool intervalValid=true;
   for(size_t n=0;n<source.size();n+=4)for(unsigned c=0;c<4;c++){
    const double s0=std::max(0.,source[n+c]-.5),s1=std::min(255.,source[n+c]+.5),a0=std::max(0.,source[n+3]-.5)/255.,a1=std::min(255.,source[n+3]+.5)/255.;
    auto blend=[&](double color,double alpha){const double sf=qaBlendMode==1||qaBlendMode==3?1:alpha,df=qaBlendMode>=2?1:1-alpha;return std::clamp(color*sf+background[c]*df,0.,255.);};
    const std::array<double,4> corners={blend(s0,a0),blend(s1,a0),blend(s0,a1),blend(s1,a1)};
    const double lo=*std::min_element(corners.begin(),corners.end())-.5001,hi=*std::max_element(corners.begin(),corners.end())+.5001;
    intervalValid&=blended[n+c]>=lo&&blended[n+c]<=hi;
   }
   check(intervalValid,std::string(scene.name)+" independent RGBA8 interval blend model from measured source and clear");qaBlendPixels+=width*height;
  }
  const auto baseline=render(original,scene),improvedBlend=render(improved,scene),controlBlend=render(control,scene);bool alpha=true;unsigned delta=0;
  for(size_t n=0;n<baseline.size();n+=4){alpha&=baseline[n+3]==improvedBlend[n+3]&&baseline[n+3]==controlBlend[n+3];for(unsigned c=0;c<3;c++)delta=std::max(delta,unsigned(std::abs(int(improvedBlend[n+c])-int(controlBlend[n+c]))));}
  qaMaxControlDelta=std::max(qaMaxControlDelta,delta);check(alpha,std::string(scene.name)+" original/control/candidate alpha exact");check(delta<=1,std::string(scene.name)+" paired highp RGB control within one output byte");
 }}qaBlendMode=0;
 glDeleteProgram(control);
 Candidate shadowSentinel;shadowSentinel.vertex="unchanged";const char* shadowReason=nullptr;
 check(!makeGradientCandidate(R"QAS(#version 100
precision highp float;
uniform mat4 ProjMatrix;
uniform mat4 ViewMatrix;
uniform mat4 ObjMatrix;
attribute vec3 Position;
attribute vec3 Normal;
attribute vec2 TexCoord0;
attribute vec4 GlobalColor;
varying mediump vec2 Out_Tex0;
varying lowp vec4 Out_Color;void main() {	vec4 WorldPos = ObjMatrix * vec4(Position,1.0);	vec4 ViewPos = ViewMatrix * WorldPos;	gl_Position = ProjMatrix * ViewPos;Out_Tex0 = TexCoord0;Out_Color = GlobalColor;})QAS",R"QAS(#version 100
precision mediump float;uniform sampler2D Diffuse;varying mediump vec2 Out_Tex0;varying lowp vec4 Out_Color;void main() {lowp vec4 fcolor;lowp vec4 diffuseColor=texture2D(Diffuse,Out_Tex0,-.18);    fcolor = diffuseColor;fcolor *= Out_Color;gl_FragColor = fcolor;})QAS",8,shadowSentinel,shadowReason)&&shadowSentinel.vertex=="unchanged","exact production textured0x30 shadow family excluded unchanged");
 write(out+"-before.rgba",witnessBefore);write(out+"-after.rgba",witnessAfter);check(glGetError()==GL_NO_ERROR,"final GL errors");glDeleteProgram(original);glDeleteProgram(improved);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
 std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":"<<js(version)<<",\"requestedGLES\":"<<major<<",\"derivativesExtension\":"<<(derivatives?"true":"false")<<",\"runtimeCapability\":"<<(runtimeCapability?"true":"false")<<",\"labCapabilityOverrideOnly\":"<<(!runtimeCapability?"true":"false")<<",\"runtimeEnabled\":false,\"checks\":"<<checks<<",\"independentBlendPixels\":"<<qaBlendPixels<<",\"maxIndependentControlDelta\":"<<qaMaxControlDelta<<",\"profiles\":1,\"metrics\":[";
 for(unsigned i=0;i<scenes.size();i++){if(i)std::cout<<',';std::cout<<"{\"scene\":"<<js(scenes[i].name)<<",\"beforeBlockMeanError\":"<<beforeMetrics[i].blockMeanError<<",\"afterBlockMeanError\":"<<afterMetrics[i].blockMeanError<<",\"afterMaxBlockError\":"<<afterMetrics[i].maxBlockError<<",\"beforeBias\":"<<beforeMetrics[i].bias<<",\"afterBias\":"<<afterMetrics[i].bias<<'}';}
 std::cout<<"],\"actualQuantizationWitness\":{\"originalDistinctFieldsBecomeIdenticalRGBA8\":"<<(identicalOriginal?"true":"false")<<",\"improvedFieldsDiffer\":"<<(differentImproved?"true":"false")<<",\"beforeErrors\":["<<lossBeforeA.blockMeanError<<','<<lossBeforeB.blockMeanError<<"],\"afterErrors\":["<<lossAfterA.blockMeanError<<','<<lossAfterB.blockMeanError<<"]},\"failures\":[";for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<js(failures[n]);}std::cout<<"],\"images\":[{\"file\":"<<js(out+"-before.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true},{\"file\":"<<js(out+"-after.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true}],\"syntheticSceneOnly\":true,\"physicalGameFrameVerified\":false}\n";return failures.empty()?0:1;
}
