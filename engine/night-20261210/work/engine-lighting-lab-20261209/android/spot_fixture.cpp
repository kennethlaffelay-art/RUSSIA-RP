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
#include "spot_sources.h"
using Pixel=std::array<unsigned char,4>;
static unsigned checks=0,draws=0,comparisons=0,offExact=0,metadataChecks=0,pointExact=0;
static double worst=0.;static std::vector<std::string> failures;
static void check(bool v,const std::string& n){++checks;if(!v)failures.push_back(n);}
static bool token(const std::string& s,const std::string& t){size_t p=0;while((p=s.find(t,p))!=std::string::npos){const size_t e=p+t.size();if((!p||s[p-1]==' ')&&(e==s.size()||s[e]==' '))return true;p=e;}return false;}
static std::string esc(const std::string& s){std::string o;for(char c:s){if(c=='"'||c=='\\')o+='\\';if(c=='\n')o+="\\n";else o+=c;}return o;}
static GLuint shader(GLenum t,const char* text){GLuint s=glCreateShader(t);glShaderSource(s,1,&text,nullptr);glCompileShader(s);GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);check(ok==GL_TRUE,"actual shader compile");if(!ok){char log[4096]{};glGetShaderInfoLog(s,sizeof(log),nullptr,log);failures.push_back(log);}return s;}
static GLuint program(const char* v,const char* f){GLuint p=glCreateProgram(),vs=shader(GL_VERTEX_SHADER,v),fs=shader(GL_FRAGMENT_SHADER,f);glAttachShader(p,vs);glAttachShader(p,fs);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,1,"GlobalColor");glBindAttribLocation(p,2,"TexCoord0");glBindAttribLocation(p,3,"Normal");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);check(ok==GL_TRUE,"actual program link");if(!ok){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);failures.push_back(log);}glDeleteShader(vs);glDeleteShader(fs);return p;}
using Metadata=std::map<std::string,std::pair<GLenum,GLint>>;
static Metadata meta(GLuint p,bool u){GLint n=0;glGetProgramiv(p,u?GL_ACTIVE_UNIFORMS:GL_ACTIVE_ATTRIBUTES,&n);Metadata m;for(GLint i=0;i<n;++i){char name[256]{};GLsizei len=0;GLint size=0;GLenum type=0;if(u)glGetActiveUniform(p,i,sizeof(name),&len,&size,&type,name);else glGetActiveAttrib(p,i,sizeof(name),&len,&size,&type,name);m[name]={type,size};}return m;}
static void vec(GLuint p,const char* n,std::initializer_list<float> values){GLint l=glGetUniformLocation(p,n);if(l<0)return;std::vector<float> a(values);if(a.size()==3)glUniform3fv(l,1,a.data());else glUniform4fv(l,1,a.data());}
static void scalar(GLuint p,const char* n,float v){GLint l=glGetUniformLocation(p,n);if(l>=0)glUniform1f(l,v);}
static double clamp(double x,double a=0.,double b=1.){return std::max(a,std::min(b,x));}
static double curve(double v,bool shoulder){return clamp(!shoulder?v:(v<=.75?v:.75+(v-.75)/(1+1.6*(v-.75))));}
// New fixture cases and double analytic oracle. Shared EGL helpers retain provenance.
struct Case{const char* name;float tag,spotMask,inner,outer,axisScale,yaw;bool zeroRGB,zeroAlpha;};
static constexpr Case cases[]={
 {"point-three",-.5f,0,.96f,.7f,1,0,false,false},
 {"spot-three",-.5f,7,.96f,.7f,1,0,false,false},
 {"spot-left",-.5f,7,.96f,.7f,1,-.35f,false,false},
 {"spot-right",-.5f,7,.96f,.7f,1,.35f,false,false},
 {"mixed-point-spot",-.5f,2,.96f,.7f,1,0,false,false},
 {"two-headlight-slots",-28.f/128,3,.98f,.8f,1,0,false,false},
 {"native-zero-tag",0,7,.96f,.7f,1,0,false,false},
 {"zero-RGB",-.5f,7,.96f,.7f,1,0,true,false},
 {"zero-alpha",-.5f,7,.96f,.7f,1,0,false,true},
 {"bad-mask-high",-.5f,8,.96f,.7f,1,0,false,false},
 {"bad-mask-negative",-.5f,-1,.96f,.7f,1,0,false,false},
 {"bad-mask-fraction",-.5f,.2f,.96f,.7f,1,0,false,false},
 {"zero-axis",-.5f,7,.96f,.7f,0,0,false,false},
 {"tiny-axis",-.5f,7,.96f,.7f,1.e-14f,0,false,false},
 {"huge-axis",-.5f,7,.96f,.7f,1.e14f,0,false,false},
 {"reversed-cone",-.5f,7,.6f,.7f,1,0,false,false},
 {"zero-width",-.5f,7,.7f,.7f,1,0,false,false},
 {"small-width",-.5f,7,.70001f,.7f,1,0,false,false},
 {"outer-out-of-range",-.5f,7,.96f,-1.1f,1,0,false,false},
 {"inner-out-of-range",-.5f,7,1.1f,.7f,1,0,false,false},
 {"valid-small-axis",-.5f,7,.96f,.7f,1.e-10f,0,false,false},
 {"valid-large-axis",-.5f,7,.96f,.7f,1.e10f,0,false,false},
 {"unused-invalid-cone-point",-.5f,0,.6f,.7f,0,0,false,false}
};
static constexpr double points[3][3]={{-.4,0,.45},{.4,.1,.7},{-.3,.25,.9}};
static constexpr double radii[3]={.85,1.3,1.5};
static constexpr double colors[3][3]={{1.1,.7,.4},{.25,.7,.9},{.8,.3,.15}};
static bool maskOK(const Case& c){const double m=std::floor(c.spotMask+.5);return m>=0&&m<=7&&std::abs(c.spotMask-m)<.001;}
static double cone(unsigned i,double px,double py,double pz,const Case& c){
 if(!maskOK(c))return 0.;const unsigned m=static_cast<unsigned>(std::floor(c.spotMask+.5));if(!(m&(1u<<i)))return 1.;
 double a[3]={(-points[i][0]+c.yaw)*c.axisScale,-points[i][1]*c.axisScale,-points[i][2]*c.axisScale};
 const double scale=std::max({std::abs(a[0]),std::abs(a[1]),std::abs(a[2])});
 if(!(scale>1.e-12&&scale<=1.e12&&c.outer>=-1&&c.inner<=1&&c.inner-c.outer>=1.e-4))return 0.;
 for(double& x:a)x/=scale;const double norm=std::sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2]);
 const double dx=px-points[i][0],dy=py-points[i][1],dz=pz-points[i][2],dist=std::sqrt(dx*dx+dy*dy+dz*dz);
 const double cost=(dx*a[0]+dy*a[1]+dz*a[2])/(dist*norm),t=clamp((cost-c.outer)/(c.inner-c.outer));return t*t*(3-2*t);
}
static std::vector<Pixel> draw(GLuint p,GLuint vbo,GLuint texture,const Case& c){
 const float id[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};glUseProgram(p);
 for(const char* n:{"ObjMatrix","ViewMatrix","ProjMatrix"}){const GLint l=glGetUniformLocation(p,n);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,id);}
 vec(p,"AmbientLightColor",{.15f,.16f,.17f});vec(p,"MaterialAmbient",{.4f,.3f,.2f,.85f});vec(p,"MaterialDiffuse",{.8f,.7f,.6f,1});vec(p,"MaterialEmissive",{.85f,1.3f,1.5f,c.tag});
 scalar(p,"AlphaModulate",.7f);vec(p,"CameraPosition",{0,0,3});vec(p,"FogDistances",{0,0,.2f});vec(p,"FogColor",{.12f,.16f,.2f});
 vec(p,"rrpH_Cone",{c.inner,c.inner,c.inner,c.spotMask});
 for(unsigned i=0;i<3;i++){const std::string prefix="DirLight"+std::string(i?std::to_string(i+1):"");vec(p,(prefix+"Direction").c_str(),{static_cast<float>(points[i][0]),static_cast<float>(points[i][1]),static_cast<float>(points[i][2])});vec(p,(prefix+"DiffuseColor").c_str(),{c.zeroRGB?0.f:static_cast<float>(colors[i][0]),c.zeroRGB?0.f:static_cast<float>(colors[i][1]),c.zeroRGB?0.f:static_cast<float>(colors[i][2])});vec(p,("rrpH_Spot"+std::to_string(i+1)).c_str(),{static_cast<float>((-points[i][0]+c.yaw)*c.axisScale),static_cast<float>(-points[i][1]*c.axisScale),static_cast<float>(-points[i][2]*c.axisScale),c.outer});}
 glActiveTexture(GL_TEXTURE0);glBindTexture(GL_TEXTURE_2D,texture);const unsigned char tex[]={170,140,110,static_cast<unsigned char>(c.zeroAlpha?0:171)};glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,tex);const GLint sampler=glGetUniformLocation(p,"Diffuse");if(sampler>=0)glUniform1i(sampler,0);
 glBindBuffer(GL_ARRAY_BUFFER,vbo);for(const auto a:std::array<std::array<unsigned,3>,3>{{{0,3,0},{1,4,12},{2,2,28}}}){glEnableVertexAttribArray(a[0]);glVertexAttribPointer(a[0],a[1],GL_FLOAT,GL_FALSE,36,reinterpret_cast<void*>(static_cast<size_t>(a[2])));}glDisableVertexAttribArray(3);glVertexAttrib4f(3,0,0,1,1);
 glClearColor(.04f,.05f,.06f,.25f);glClear(GL_COLOR_BUFFER_BIT);glDrawArrays(GL_TRIANGLES,0,3);++draws;glFinish();std::vector<Pixel> pixels(64*64);glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());check(glGetError()==GL_NO_ERROR,"draw/readback errors");return pixels;
}
static std::array<double,4> oracle(int x,int y,const Source& s,const Case& c,unsigned which){
 const double px=2*(x+.5)/64-1,py=2*(y+.5)/64-1,w2=(py+.7)/1.5,w1=(px+.8-.8*w2)/1.6,w0=1-w1-w2;
 const double base[]={.15*.4+.2,.16*.3+.25,.17*.2+.3},tint[]={.8,.7,.6};double light[3]{};unsigned mask=0;
 if(c.tag<0){const double code=-128*c.tag,r=std::floor(code+.5);if(r>=1&&r<=64&&std::abs(code-r)<.001){const unsigned packed=static_cast<unsigned>(r)-1,valid=packed/8,dyn=packed%8;if(!(dyn&~valid))mask=dyn;}}
 for(unsigned i=0;i<3;i++)if(which&&(mask&(1u<<i))&&!c.zeroRGB){const double dx=points[i][0]-px,dy=points[i][1]-py,dz=points[i][2],d2=dx*dx+dy*dy+dz*dz,r2=radii[i]*radii[i];if(d2>1.e-8&&d2<r2){const double response=(dz/std::sqrt(d2))*std::pow(1-d2/r2,2)*(which==2?cone(i,px,py,0,c):1.);for(unsigned ch=0;ch<3;ch++)light[ch]+=response*colors[i][ch]*tint[ch];}}
 const double alpha=(c.zeroAlpha?0.:171./255)*.85*.8,am=s.alphaModulate?.7:1.,coverage=alpha*am,texture[]={170./255,140./255,110./255};std::array<double,4> out{};
 const double fogs[]={std::sqrt(.8*.8+.7*.7+9)*.2,std::sqrt(.8*.8+.7*.7+9)*.2,std::sqrt(.8*.8+9)*.2},fog=(w0*fogs[0]+w1*fogs[1]+w2*fogs[2])*.92,fc[]={.12,.16,.2};
 for(unsigned ch=0;ch<3;ch++){const double native=curve(base[ch],s.quality!=0),changed=clamp(native+(curve(base[ch]+light[ch],s.quality!=0)-curve(base[ch],s.quality!=0))*coverage);out[ch]=texture[ch]*changed;if(s.fog)out[ch]=out[ch]*(1-fog)+fc[ch]*fog;out[ch]*=255;}out[3]=alpha*am*255;return out;
}
int main(){
 const EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;check(eglInitialize(d,&em,&en),"EGL initialize");
 const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig config{};EGLint count=0;eglChooseConfig(d,attr,&config,1,&count);
 const EGLint pb[]={EGL_WIDTH,64,EGL_HEIGHT,64,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};EGLSurface surface=eglCreatePbufferSurface(d,config,pb);EGLContext context=eglCreateContext(d,config,EGL_NO_CONTEXT,ca);if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(d,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION)),renderer=reinterpret_cast<const char*>(glGetString(GL_RENDERER)),extensions=reinterpret_cast<const char*>(glGetString(GL_EXTENSIONS));const bool derivatives=token(extensions,"GL_OES_standard_derivatives");GLint range[2]{},precision=0,uniformBudget=0;glGetShaderPrecisionFormat(GL_FRAGMENT_SHADER,GL_HIGH_FLOAT,range,&precision);glGetIntegerv(GL_MAX_FRAGMENT_UNIFORM_VECTORS,&uniformBudget);check(version.rfind("OpenGL ES 2.0 ",0)==0,"public actual ES2");check(derivatives,"actual OES derivatives");check(precision>=23,"fragment highp23");
 GLint bits[4]{};glGetIntegerv(GL_RED_BITS,&bits[0]);glGetIntegerv(GL_GREEN_BITS,&bits[1]);glGetIntegerv(GL_BLUE_BITS,&bits[2]);glGetIntegerv(GL_ALPHA_BITS,&bits[3]);for(int b:bits)check(b==8,"RGBA8 framebuffer");glViewport(0,0,64,64);for(GLenum cap:{GL_BLEND,GL_DITHER,GL_CULL_FACE,GL_DEPTH_TEST,GL_SCISSOR_TEST})glDisable(cap);glFrontFace(GL_CCW);
 const float vertices[]={-.8f,-.7f,0,.2f,.25f,.3f,.8f,.5f,.5f, .8f,-.7f,0,.2f,.25f,.3f,.8f,.5f,.5f, 0,.8f,0,.2f,.25f,.3f,.8f,.5f,.5f};GLuint vbo=0,texture=0;glGenBuffers(1,&vbo);glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);glGenTextures(1,&texture);glBindTexture(GL_TEXTURE_2D,texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
 unsigned profileCount=0,drawProfiles=0;
 if(derivatives&&precision>=23)for(const auto& s:sources){
  GLuint p[3]={program(s.nativeVertex,s.nativeFragment),program(s.pointVertex,s.pointFragment),program(s.candidateVertex,s.candidateFragment)};const auto before=meta(p[0],true);auto after=meta(p[2],true);for(const auto& entry:before){check(after.count(entry.first)&&after.at(entry.first)==entry.second,"native uniform metadata");after.erase(entry.first);}
  Metadata expected={{"MaterialEmissive",{GL_FLOAT_VEC4,1}},{"MaterialDiffuse",{GL_FLOAT_VEC4,1}},{"rrpH_Spot1",{GL_FLOAT_VEC4,1}},{"rrpH_Spot2",{GL_FLOAT_VEC4,1}},{"rrpH_Spot3",{GL_FLOAT_VEC4,1}},{"rrpH_Cone",{GL_FLOAT_VEC4,1}}};for(const char* suffix:{"","2","3"}){expected["DirLight"+std::string(suffix)+"Direction"]={GL_FLOAT_VEC3,1};expected["DirLight"+std::string(suffix)+"DiffuseColor"]={GL_FLOAT_VEC3,1};}check(after==expected,"exact twelve added uniforms including four LAB vec4");check(meta(p[0],false)==meta(p[2],false),"native attribute metadata");++metadataChecks;++profileCount;
  if(s.quality==0||s.quality==3){++drawProfiles;std::vector<Pixel> left,right,point,spot,ordinary,small,large;
   for(const auto& c:cases){auto native=draw(p[0],vbo,texture,c),v3=draw(p[1],vbo,texture,c),candidate=draw(p[2],vbo,texture,c);bool exactAlpha=true;for(size_t i=0;i<native.size();i++)exactAlpha&=native[i][3]==candidate[i][3];check(exactAlpha,"entire alpha image exact");
    if(c.spotMask==0){check(v3==candidate,"zero spot mask point V3 RGBA byteexact");++pointExact;}
    const bool off=c.tag==0||c.zeroRGB||c.zeroAlpha||!maskOK(c)||(c.spotMask==7&&cone(0,0,0,0,c)==0&&cone(1,0,0,0,c)==0&&cone(2,0,0,0,c)==0&&(c.axisScale==0||c.axisScale<1.e-12f||c.axisScale>1.e12f||c.inner-c.outer<1.e-4f||c.inner>1||c.outer<-1));if(off){check(native==candidate,"disabled native RGBA byteexact");++offExact;}
    for(const auto xy:std::array<std::array<int,2>,5>{{{24,24},{32,24},{39,24},{28,32},{34,37}}})for(unsigned which=0;which<3;which++){const auto expectedPixel=oracle(xy[0],xy[1],s,c,which);const auto& actual=(which==2?candidate:which==1?v3:native)[xy[1]*64+xy[0]];for(unsigned ch=0;ch<4;ch++){const double error=std::abs(actual[ch]-expectedPixel[ch]);worst=std::max(worst,error);check(error<=(ch==3?1.1:3.),"double analytic spot/point/native pixel");++comparisons;}}
    if(!std::strcmp(c.name,"spot-left"))left=candidate;if(!std::strcmp(c.name,"spot-right"))right=candidate;if(!std::strcmp(c.name,"point-three"))point=candidate;if(!std::strcmp(c.name,"spot-three")){spot=candidate;ordinary=candidate;}if(!std::strcmp(c.name,"valid-small-axis"))small=candidate;if(!std::strcmp(c.name,"valid-large-axis"))large=candidate;
   }
   check(left!=right,"cone yaw spatial witness");check(point!=spot,"point versus spotlight spatial witness");check(ordinary==small&&ordinary==large,"scale robust cone axis byteexact");
  }
  for(GLuint object:p)glDeleteProgram(object);
 }
 check(profileCount==12&&metadataChecks==12,"all12 exact profiles");check(drawProfiles==6&&draws==414,"six profiles23cases3variants414draws");check(glGetError()==GL_NO_ERROR,"final GL clean");glDeleteBuffers(1,&vbo);glDeleteTextures(1,&texture);eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,context);eglDestroySurface(d,surface);eglTerminate(d);
 std::cout<<"{\"schema\":\"rrp-OFF-spot-v4-Android-ES2-fixture-v1\",\"passed\":"<<(failures.empty()?"true":"false")<<",\"checks\":"<<checks<<",\"sourceProfiles\":"<<profileCount<<",\"drawProfiles\":"<<drawProfiles<<",\"drawCalls\":"<<draws<<",\"analyticChannelComparisons\":"<<comparisons<<",\"maxChannelErrorByte\":"<<worst<<",\"disabledExactChecks\":"<<offExact<<",\"pointV3ExactChecks\":"<<pointExact<<",\"actualGLVersion\":\""<<esc(version)<<"\",\"renderer\":\""<<esc(renderer)<<"\",\"derivativesExtension\":"<<(derivatives?"true":"false")<<",\"fragmentHighpBits\":"<<precision<<",\"fragmentUniformVectorBudget\":"<<uniformBudget<<",\"ownedContextClosed\":true,\"actualGame\":false,\"physicalGPU\":false,\"nativeProducer\":false,\"failures\":[";
 for(size_t i=0;i<failures.size();i++){if(i)std::cout<<',';std::cout<<'"'<<esc(failures[i])<<'"';}std::cout<<"]}\n";return failures.empty()?0:1;
}
