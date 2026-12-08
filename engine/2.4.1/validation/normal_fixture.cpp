#include "material_transform.h"
#include "lighting_transform.h"
#include "known_profiles.h"
#include "skin_transform.h"
#include "known_skin_profiles.h"
#include "normal_adapter.h"
#include "OLD_PROFILES_HEADER"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace rrp::materials;
using Vec=std::array<double,3>;using Mat=std::array<Vec,3>;
static unsigned checks=0;static std::vector<std::string> failures;
static void check(bool b,const std::string& n){checks++;if(!b)failures.push_back(n);}
static double dot(const Vec&a,const Vec&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static Vec cross(const Vec&a,const Vec&b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
static Vec unit(Vec a){const double m=std::max({std::abs(a[0]),std::abs(a[1]),std::abs(a[2])});if(!m)return {0,0,0};for(auto&x:a)x/=m;double l=std::sqrt(dot(a,a));for(auto&x:a)x/=l;return a;}
static Vec mul(const Mat&m,const Vec&v){return {dot(m[0],v),dot(m[1],v),dot(m[2],v)};}
// Independent partial-pivot Gauss-Jordan solve M^T*x=n. No shader cofactors.
static bool inverseTranspose(const Mat&m,const Vec&n,Vec&out){double a[3][4]{};for(int r=0;r<3;r++){for(int c=0;c<3;c++)a[r][c]=m[c][r];a[r][3]=n[r];}for(int c=0;c<3;c++){int pivot=c;for(int r=c+1;r<3;r++)if(std::abs(a[r][c])>std::abs(a[pivot][c]))pivot=r;if(a[pivot][c]==0)return false;for(int k=0;k<4;k++)std::swap(a[pivot][k],a[c][k]);const double d=a[c][c];for(int k=0;k<4;k++)a[c][k]/=d;for(int r=0;r<3;r++)if(r!=c){const double f=a[r][c];for(int k=0;k<4;k++)a[r][k]-=f*a[c][k];}}out={a[0][3],a[1][3],a[2][3]};return true;}
static GLuint shader(GLenum t,const std::string&s){GLuint a=glCreateShader(t);const char*p=s.c_str();glShaderSource(a,1,&p,nullptr);glCompileShader(a);GLint ok=0;glGetShaderiv(a,GL_COMPILE_STATUS,&ok);check(ok==GL_TRUE,"actual normal shader compile");if(!ok){char log[4096]{};glGetShaderInfoLog(a,sizeof(log),nullptr,log);std::cerr<<log<<'\n';}return a;}
static GLuint program(const Candidate&c,const char* varying){std::string vertex=c.vertex;const std::string pos="gl_Position = ProjMatrix * ViewPos;";auto at=vertex.find(pos);check(at!=std::string::npos,"fixed-clip math fixture insertion");if(at==std::string::npos)return 0;vertex.replace(at,pos.size(),"gl_Position=vec4(Position.xy,0.,1.);");
 const std::string fragment=std::string("#version 100\nprecision highp float;varying highp vec3 ")+varying+";void main(){highp vec3 n="+varying+";highp float m=max(max(abs(n.x),abs(n.y)),abs(n.z));if(m>0.){n/=m;n*=inversesqrt(dot(n,n));}gl_FragColor=vec4(n*.5+.5,1.);}";
 auto v=shader(GL_VERTEX_SHADER,vertex),f=shader(GL_FRAGMENT_SHADER,fragment),p=glCreateProgram();glAttachShader(p,v);glAttachShader(p,f);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,1,"Normal");glBindAttribLocation(p,4,"BoneWeight");glBindAttribLocation(p,5,"BoneIndices");glLinkProgram(p);GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);check(ok==GL_TRUE,"actual normal shader link");if(!ok){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);std::cerr<<log<<'\n';}glDeleteShader(v);glDeleteShader(f);return p;}
struct Family {const char* name;Candidate candidate;const char* varying;bool skin;bool four;};
struct MatrixCase{const char* name;Mat matrix;bool singular;};
int main(int argc,char**argv){int major=3;std::string out="/data/local/tmp/normals";for(int i=1;i<argc;i++){std::string a=argv[i];if(a=="--gles"&&i+1<argc)major=std::atoi(argv[++i]);else if(a=="--out"&&i+1<argc)out=argv[++i];else return 2;}
 auto display=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em,en;if(!eglInitialize(display,&em,&en))return 2;const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};EGLConfig cfg{};EGLint count=0;eglChooseConfig(display,attr,&cfg,1,&count);const EGLint pb[]={EGL_WIDTH,64,EGL_HEIGHT,64,EGL_NONE},ca[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};auto surface=eglCreatePbufferSurface(display,cfg,pb);auto context=eglCreateContext(display,cfg,EGL_NO_CONTEXT,ca);if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(display,surface,surface,context))return 2;
 const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));check(version.find(major==3?"OpenGL ES 3":"OpenGL ES 2")==0,"actual GLES branch");
 std::vector<Family> families;const char* reason=nullptr;Candidate c;
 for(const auto&p:profiles)if(std::string(p.name)=="actual-00000042.vertex"){check(makeCandidate(p.vertex,p.fragment,31,c,reason),"env source candidate");families.push_back({"env",c,"vE",false,false});break;}
 const auto& light=lighting_detail::knownPairs[0];check(makeLightingCandidate(light.vertex,light.fragment,31,c,reason),"directional source candidate");families.push_back({"directional",c,"rrpL_Normal",false,false});
 for(bool four:{false,true})for(const auto&p:skin_detail::knownSkinPairs)if((std::string(p.vertex).find("BlendIndexArray.w")!=std::string::npos)==four){check(makeSkinLightingCandidate(p.vertex,p.fragment,31,c,reason),"skin source candidate");families.push_back({four?"skin4":"skin3",c,"rrpS_Normal",true,four});break;}
 const double a=.6,b=.4;const Mat rotation={Vec{std::cos(a)*std::cos(b),-std::sin(a)*std::cos(b),std::sin(b)},Vec{std::sin(a),std::cos(a),0},Vec{-std::cos(a)*std::sin(b),std::sin(a)*std::sin(b),std::cos(b)}};
 std::vector<MatrixCase> matrices={{"identity",{Vec{1,0,0},Vec{0,1,0},Vec{0,0,1}},false},{"rotation",rotation,false},{"uniform",{Vec{3,0,0},Vec{0,3,0},Vec{0,0,3}},false},{"nonuniform",{Vec{2,0,0},Vec{0,.5,0},Vec{0,0,1.3}},false},{"mirror",{Vec{-2,0,0},Vec{0,.7,0},Vec{0,0,1.4}},false},{"shear",{Vec{1,.7,.2},Vec{0,1,.4},Vec{0,0,1}},false},{"singular",{Vec{1,0,0},Vec{0,1,0},Vec{0,0,0}},true},{"zero",{},true},{"near-singular",{Vec{1,0,0},Vec{0,1e-8,0},Vec{0,0,2}},false},{"tiny-uniform",{Vec{2e-30,0,0},Vec{0,.5e-30,0},Vec{0,0,1.3e-30}},false},{"large-uniform",{Vec{2e30,0,0},Vec{0,.5e30,0},Vec{0,0,1.3e30}},false}};
 const GLfloat quad[]={-1,-1,0,1,-1,0,-1,1,0,1,1,0};GLuint buffer=0;glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(quad),quad,GL_STATIC_DRAW);glEnableVertexAttribArray(0);glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,0,nullptr);glDisableVertexAttribArray(1);glDisableVertexAttribArray(4);glDisableVertexAttribArray(5);glVertexAttrib4f(5,0,1,2,3);glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_CULL_FACE);glDisable(GL_DEPTH_TEST);glViewport(0,0,64,64);
 double maximumError=0,maximumOrthogonality=0;unsigned renders=0;std::vector<unsigned char> image;
 for(auto family:families){check(improveNormalMatrix(family.candidate),std::string(family.name)+" adapter applies");const auto p=program(family.candidate,family.varying);glUseProgram(p);const Vec input=unit({.25,.72,.64});glVertexAttrib3f(1,input[0],input[1],input[2]);
  for(int pose=0;pose<(family.skin?2:1);pose++){
   GLfloat bones[48]{};const double angles[]={0,.6,-.3,1.};const double weights[]={family.four?.4:.5,.3,.2,family.four?.1:0};Vec deform{};
   for(int n=0;n<4;n++){const double t=pose?angles[n]:0,co=std::cos(t),si=std::sin(t);float*z=bones+n*12;z[0]=co;z[1]=-si;z[3]=pose?n*.03:0;z[4]=si;z[5]=co;z[7]=pose?-n*.02:0;z[10]=1;deform[0]+=weights[n]*(co*input[0]-si*input[1]);deform[1]+=weights[n]*(si*input[0]+co*input[1]);deform[2]+=weights[n]*input[2];}
   if(!family.skin)deform=input;
   glVertexAttrib4f(4,weights[0],weights[1],weights[2],weights[3]);const auto loc=glGetUniformLocation(p,"Bones[0]");if(loc>=0)glUniform4fv(loc,12,bones);
   for(const auto& item:matrices){GLfloat object[16]{};object[15]=1;for(int r=0;r<3;r++)for(int col=0;col<3;col++)object[col*4+r]=item.matrix[r][col];glUniformMatrix4fv(glGetUniformLocation(p,"ObjMatrix"),1,GL_FALSE,object);glDrawArrays(GL_TRIANGLE_STRIP,0,4);image.resize(64*64*4);glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE,image.data());renders++;
    Vec expected{};const bool invertible=inverseTranspose(item.matrix,deform,expected);check(invertible!=item.singular,std::string(item.name)+" independent inverse classification");if(!invertible)expected=mul(item.matrix,deform);expected=unit(expected);
    Vec observed{};double error=0;for(int ch=0;ch<3;ch++){const double value=(expected[ch]*.5+.5)*255;error=std::max(error,std::abs(double(image[4*(32*64+32)+ch])-value));observed[ch]=2.*image[4*(32*64+32)+ch]/255.-1.;}maximumError=std::max(maximumError,error);check(error<=2,std::string(family.name)+" "+item.name+" pose"+std::to_string(pose)+" independent inverse normal RGBA8 oracle");check(image[4*(32*64+32)+3]==255,"normal probe alpha preserved");
    if(invertible){Vec t1=unit(cross(deform,std::abs(unit(deform)[2])<.9?Vec{0,0,1}:Vec{0,1,0})),t2=unit(cross(deform,t1));observed=unit(observed);double orth=std::max(std::abs(dot(observed,unit(mul(item.matrix,t1)))),std::abs(dot(observed,unit(mul(item.matrix,t2)))));maximumOrthogonality=std::max(maximumOrthogonality,orth);check(orth<=.025,std::string(family.name)+" "+item.name+" independent transformed tangent orthogonality");}
    check(glGetError()==GL_NO_ERROR,"normal probe GL clean");
   }
  }glDeleteProgram(p);
 }
 std::ofstream file(out+"-normal.rgba",std::ios::binary);file.write(reinterpret_cast<const char*>(image.data()),image.size());check(bool(file),"normal image written");glDeleteBuffers(1,&buffer);
 std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":\""<<version<<"\",\"checks\":"<<checks<<",\"families\":"<<families.size()<<",\"matrixCases\":"<<matrices.size()<<",\"renders\":"<<renders<<",\"maxRGBA8OracleError\":"<<maximumError<<",\"maxTransformedTangentDot\":"<<maximumOrthogonality<<",\"clipPositionOverriddenOnlyInMathFixture\":true,\"failures\":[";for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<'"'<<failures[n]<<'"';}std::cout<<"],\"images\":[{\"file\":\"normal.rgba\",\"width\":64,\"height\":64,\"lowerLeftOrigin\":true}],\"physicalGameFrameVerified\":false}\n";
 eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);return failures.empty()?0:1;}
