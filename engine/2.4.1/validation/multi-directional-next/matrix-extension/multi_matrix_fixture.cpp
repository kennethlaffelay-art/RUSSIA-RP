#include "multi_transform.h"
#include "../../normal_math/normal_adapter.h"
#include "known_multi_profiles.h"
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
static unsigned checks{};
static std::vector<std::string> failures;
static void check(bool passed,const std::string& label){++checks;if(!passed)failures.push_back(label);}
static bool near(int a,int b,int tolerance=4){return std::abs(a-b)<=tolerance;}
static std::string jsonString(const std::string& s){std::string r="\"";for(char c:s){if(c=='\"'||c=='\\')r+='\\';if(static_cast<unsigned char>(c)>=32)r+=c;}return r+'\"';}
static GLuint shader(GLenum type,const std::string& source){
    GLuint s=glCreateShader(type);const char* text=source.c_str();glShaderSource(s,1,&text,nullptr);glCompileShader(s);
    GLint good=0;glGetShaderiv(s,GL_COMPILE_STATUS,&good);check(good==GL_TRUE,"actual shader compile");
    if(!good){char log[4096]{};glGetShaderInfoLog(s,sizeof(log),nullptr,log);std::cerr<<log<<'\n';}return s;
}
static GLuint program(const std::string& vertex,const std::string& fragment){
    const GLuint v=shader(GL_VERTEX_SHADER,vertex),f=shader(GL_FRAGMENT_SHADER,fragment),p=glCreateProgram();
    glAttachShader(p,v);glAttachShader(p,f);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,1,"Normal");glBindAttribLocation(p,2,"GlobalColor");glBindAttribLocation(p,3,"TexCoord0");glLinkProgram(p);
    GLint good=0;glGetProgramiv(p,GL_LINK_STATUS,&good);check(good==GL_TRUE,"actual shader link");
    if(!good){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);std::cerr<<log<<'\n';}
    glDetachShader(p,v);glDetachShader(p,f);glDeleteShader(v);glDeleteShader(f);return p;
}
static void u3(GLuint p,const char* name,float x,float y,float z){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform3f(l,x,y,z);}
static void u4(GLuint p,const char* name,float x,float y,float z,float w){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform4f(l,x,y,z,w);}

static unsigned qaMatrixCase{};static bool qaZeroNormal{};static double qaMaxTangentError{};
using QV=std::array<double,3>;using QM=std::array<double,9>;
static const std::array<QM,4> qaMatrices={QM{1,0,0,0,1,0,0,0,1},QM{2,0,0,0,1,0,0,0,.5},QM{-2,0,0,0,1,0,0,0,.5},QM{1,.7,0,.2,1,0,0,0,.8}};
static QV qaSolve(QM m,QV b){
 double a[3][4]{};for(unsigned r=0;r<3;r++){for(unsigned c=0;c<3;c++)a[r][c]=m[r*3+c];a[r][3]=b[r];}
 for(unsigned c=0;c<3;c++){unsigned p=c;for(unsigned r=c+1;r<3;r++)if(std::abs(a[r][c])>std::abs(a[p][c]))p=r;
  if(std::abs(a[p][c])<1e-12){check(false,"independent selected matrix invertible");return QV{0,0,0};}
  for(unsigned j=0;j<4;j++)std::swap(a[c][j],a[p][j]);const double d=a[c][c];for(unsigned j=c;j<4;j++)a[c][j]/=d;
  for(unsigned r=0;r<3;r++)if(r!=c){const double f=a[r][c];for(unsigned j=c;j<4;j++)a[r][j]-=f*a[c][j];}
 }return QV{a[0][3],a[1][3],a[2][3]};
}
static QV qaUnit(QV v){const double l=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);if(l>0)for(double& n:v)n/=l;return v;}
static QV qaMul(const QM&m,const QV&v){QV r{};for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)r[i]+=m[i*3+j]*v[j];return r;}
static double qaDot(const QV&a,const QV&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static QV qaInterpolatedInverseNormal(double px,double py){
 const QM&m=qaMatrices[qaMatrixCase];QM trans{};for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)trans[i*3+j]=m[j*3+i];
 const std::array<QV,4> objectNormals={QV{-.5,-.35,.8},QV{.5,-.35,.8},QV{.5,.35,.8},QV{-.5,.35,.8}};std::array<QV,4> n{};
 for(unsigned i=0;i<4;i++){n[i]=qaUnit(qaSolve(trans,objectNormals[i]));const QV t1={1,0,-objectNormals[i][0]/.8},t2={0,1,-objectNormals[i][1]/.8};qaMaxTangentError=std::max({qaMaxTangentError,std::abs(qaDot(n[i],qaMul(m,t1))),std::abs(qaDot(n[i],qaMul(m,t2)))});}
 std::array<double,4>w{};if(py<=px)w={(1-px)/2,(px-py)/2,(1+py)/2,0};else w={(1-py)/2,0,(1+px)/2,(py-px)/2};QV out{};
 for(unsigned i=0;i<4;i++)for(unsigned c=0;c<3;c++)out[c]+=w[i]*n[i][c];return qaUnit(out);
}
static void qaMatrixUniform(GLuint p,const char*name){
 GLfloat out[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
 if(qaMatrixCase&&(std::string(name)=="ObjMatrix"||std::string(name)=="ProjMatrix")){
  const auto&m=qaMatrices[qaMatrixCase];for(unsigned c=0;c<3;c++){QV col{};if(std::string(name)=="ObjMatrix")for(unsigned r=0;r<3;r++)col[r]=m[r*3+c];else{QV e{};e[c]=1;col=qaSolve(m,e);}for(unsigned r=0;r<3;r++)out[c*4+r]=static_cast<GLfloat>(col[r]);}
 }const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,out);
}

static void matrix(GLuint p,const char*name){qaMatrixUniform(p,name);}

static void scalar(GLuint p,const char* name,float value){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform1f(l,value);}
static constexpr int width=192,height=192;
static std::vector<unsigned char> render(GLuint p,bool curved,float coefficient,bool lights=true,bool emissiveOnly=false,unsigned mask=7,bool pure=false,bool negativeX=false){
    const float z=qaZeroNormal?0.f:curved?.8f:1.f,nx=qaZeroNormal?0.f:curved?.5f:0.f,ny=qaZeroNormal?0.f:curved?.35f:0.f;
    const GLfloat vertices[]={-1,-1,0,-nx,-ny,z, 1,-1,0,nx,-ny,z, 1,1,0,nx,ny,z, -1,-1,0,-nx,-ny,z, 1,1,0,nx,ny,z, -1,1,0,-nx,ny,z};
    GLuint buffer=0,textures[2]{};glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glGenTextures(2,textures);const unsigned char env[]={31,46,61,255},diffuse[]={153,179,204,191};
    for(unsigned n=0;n<2;n++){glActiveTexture(GL_TEXTURE0+n);glBindTexture(GL_TEXTURE_2D,textures[n]);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,n?diffuse:env);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);}
    glViewport(0,0,width,height);glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT);glUseProgram(p);
    matrix(p,"ProjMatrix");matrix(p,"ViewMatrix");matrix(p,"ObjMatrix");u3(p,"CameraPosition",0,0,3);
    u3(p,"AmbientLightColor",(emissiveOnly||pure)?0:.3f,(emissiveOnly||pure)?0:.35f,(emissiveOnly||pure)?0:.4f);
    u4(p,"MaterialAmbient",.35f,.25f,.2f,.42f);u4(p,"MaterialDiffuse",.55f,.65f,.75f,1);
    u4(p,"MaterialEmissive",pure?0:emissiveOnly?.2f:.025f,pure?0:emissiveOnly?.15f:.02f,pure?0:emissiveOnly?.1f:.015f,1);
    u3(p,"DirLightDirection",0,0,1);u3(p,"DirLightDiffuseColor",(lights&&(mask&1))?.8f:0,(lights&&(mask&1))?.7f:0,(lights&&(mask&1))?.6f:0);
    u3(p,"DirLight2Direction",negativeX?1.f:.7071067811865476f,0,negativeX?0.f:.7071067811865476f);u3(p,"DirLight2DiffuseColor",(lights&&(mask&2))?.4f:0,(lights&&(mask&2))?.25f:0,(lights&&(mask&2))?.15f:0);
    u3(p,"DirLight3Direction",-.6f,0,.8f);u3(p,"DirLight3DiffuseColor",(lights&&(mask&4))?.15f:0,(lights&&(mask&4))?.35f:0,(lights&&(mask&4))?.25f:0);
    u3(p,"FogDistances",-100,0,1);u3(p,"FogColor",.15f,.2f,.3f);scalar(p,"EnvMapCoefficient",coefficient);
    GLint l=glGetUniformLocation(p,"EnvMap");if(l>=0)glUniform1i(l,0);l=glGetUniformLocation(p,"Diffuse");if(l>=0)glUniform1i(l,1);
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);glDisableVertexAttribArray(2);glDisableVertexAttribArray(3);glVertexAttrib4f(2,1,1,1,.6f);glVertexAttrib2f(3,.5f,.5f);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,6*sizeof(float),nullptr);glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,6*sizeof(float),reinterpret_cast<void*>(3*sizeof(float)));
    glDrawArrays(GL_TRIANGLES,0,6);glFinish();std::vector<unsigned char> pixels(width*height*4);glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    glUseProgram(0);glBindBuffer(GL_ARRAY_BUFFER,0);glDeleteBuffers(1,&buffer);glDeleteTextures(2,textures);check(glGetError()==GL_NO_ERROR,"render GL errors");return pixels;
}
using V3=std::array<double,3>;
static V3 normalized(V3 v){const double l=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);for(double& n:v)n/=l;return v;}
static double dot(const V3&a,const V3&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool three){
    const double px=2.*(x+.5)/width-1.,py=2.*(y+.5)/height-1.,coefficient=.65;
    const V3 n=normalized({.5*px,.35*py,.8}),v=normalized({px,py,-3});const double nv=dot(n,v);
    V3 r{};for(unsigned c=0;c<3;c++)r[c]=v[c]-2.*nv*n[c];
    const double f=.31+.69*std::pow(1.-std::abs(nv),2),s=std::pow(std::max(r[2],0.),10)*coefficient*2;
    const V3 ambient={.3,.35,.4},material={.35,.25,.2},emissive={.025,.02,.015},light={.8,.7,.6},md={.55,.65,.75},env={31./255,46./255,61./255},diff={153./255,179./255,204./255},fogColor={.15,.2,.3};
    std::array<int,4> result{};
    for(unsigned c=0;c<3;c++){
        const double response=wrapped?std::max((n[2]+.12)/1.12,0.):std::max(n[2],0.);
        const V3 l2={.4,.25,.15},l3={.15,.35,.25};
        double lighting=response*light[c]+std::max(dot(n,V3{std::sqrt(.5),0,std::sqrt(.5)}),0.)*l2[c];
        if(three)lighting+=std::max(dot(n,V3{-.6,0,.8}),0.)*l3[c];
        double value=ambient[c]*material[c]*.94+emissive[c]+lighting*md[c];
        if(wrapped){const double h=std::max(value-.75,0.);value=std::min(value,.75)+h/(1+1.6*h);}
        value=std::clamp(value,0.,1.);
        if(diffuse)value*=diff[c];value=value*(1-coefficient*f)+env[c]*coefficient*f+light[c]*s/(.72+s);
        if(fog)value=value*.08+fogColor[c]*.92;
        result[c]=int(std::lround(std::clamp(value,0.,1.)*255));
    }
    result[3]=int(std::lround(.42*.6*(diffuse?191./255:1.)*255));return result;
}
static bool pixelsNear(const std::vector<unsigned char>&a,const std::vector<unsigned char>&b,int tolerance){
    if(a.size()!=b.size())return false;for(size_t n=0;n<a.size();n++)if(!near(a[n],b[n],tolerance))return false;return true;
}
static void write(const std::string& path,const std::vector<unsigned char>& data){std::ofstream f(path,std::ios::binary);f.write(reinterpret_cast<const char*>(data.data()),data.size());check(bool(f),"write laboratory RGBA image");}
int main(int argc,char** argv){
    int major=2;std::string out="/data/local/tmp/lighting";
    for(int n=1;n<argc;n++){const std::string arg=argv[n];if(arg=="--gles"&&n+1<argc)major=std::atoi(argv[++n]);else if(arg=="--out"&&n+1<argc)out=argv[++n];else {std::cerr<<"unknown argument\n";return 2;}}
    if(major!=2&&major!=3)return 2;
    EGLDisplay display=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint em=0,en=0;
    if(display==EGL_NO_DISPLAY||!eglInitialize(display,&em,&en)){std::cout<<"{\"passed\":false,\"error\":\"eglInitialize\"}\n";return 2;}
    const EGLint attrs[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,major==3?0x40:EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg{};EGLint count=0;eglChooseConfig(display,attrs,&cfg,1,&count);
    const EGLint surfaceAttrs[]={EGL_WIDTH,width,EGL_HEIGHT,height,EGL_NONE},contextAttrs[]={EGL_CONTEXT_CLIENT_VERSION,major,EGL_NONE};
    EGLSurface surface=eglCreatePbufferSurface(display,cfg,surfaceAttrs);EGLContext context=eglCreateContext(display,cfg,EGL_NO_CONTEXT,contextAttrs);
    if(count!=1||surface==EGL_NO_SURFACE||context==EGL_NO_CONTEXT||!eglMakeCurrent(display,surface,surface,context)){std::cout<<"{\"passed\":false,\"error\":\"eglContext\"}\n";return 2;}
    const std::string version=reinterpret_cast<const char*>(glGetString(GL_VERSION));check(version.find(major==3?"OpenGL ES 3":"OpenGL ES 2")!=std::string::npos,"requested actual GL major");
    GLint maximum=0;glGetIntegerv(GL_MAX_VARYING_VECTORS,&maximum);
    unsigned profileIndex=0;std::vector<unsigned char> before,after;
    for(const auto& profile:multi_detail::knownPairs){
        Candidate candidate;const char* reason=nullptr;const bool accepted=makeMultiDirectionalCandidate(profile.vertex,profile.fragment,unsigned(maximum),candidate,reason);check(accepted,"captured exact lighting candidate profile"+std::to_string(profileIndex)+" reason:"+(reason?reason:"null"));
        if(!accepted){++profileIndex;continue;}
        check(candidate.varyingVectors<=unsigned(maximum),"varying budget remains bounded");
        Candidate unchanged;unchanged.vertex="sentinel";const char* rejected=nullptr;check(!makeMultiDirectionalCandidate(profile.vertex,profile.fragment,candidate.varyingVectors-1,unchanged,rejected)&&unchanged.vertex=="sentinel"&&std::string(rejected)=="varying-budget","low varying fallback leaves output untouched");
        check(improveNormalMatrix(candidate),"existing inverse-transpose adapter accepts unchanged rrpL family");
        const GLuint original=program(profile.vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);
        const auto flatOriginal=render(original,false,0),flatImproved=render(improved,false,0);check(pixelsNear(flatOriginal,flatImproved,2),"constant normal zero-env authored diffuse and alpha match");
        const auto emissiveOriginal=render(original,false,0,false,true),emissiveImproved=render(improved,false,0,false,true);check(pixelsNear(emissiveOriginal,emissiveImproved,2),"authored emissive color and alpha preserved without new light");
        const auto pixels=render(improved,true,.65f);const bool hasDiffuse=std::string(profile.fragment).find("uniform sampler2D Diffuse;")!=std::string::npos,hasFog=std::string(profile.fragment).find("Out_FogAmt")!=std::string::npos,wrapped=std::string(profile.vertex).find("float rrWrap(")!=std::string::npos;
        for(const auto& xy:std::array<std::array<int,2>,5>{{{96,96},{24,24},{167,24},{24,167},{167,167}}}){
            const auto expected=oracle(xy[0],xy[1],hasDiffuse,hasFog,wrapped,std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos);const size_t index=4*(xy[1]*width+xy[0]);
            for(unsigned c=0;c<4;c++)check(near(pixels[index+c],expected[c],c==3?2:5),"per-fragment multi-directional CPU oracle profile"+std::to_string(profileIndex)+" channel"+std::to_string(c));
        }
        // Pure secondary/tertiary channels: no primary, ambient, emissive, environment or specular energy.
        for(unsigned mode=0;mode<4;mode++){
            const unsigned mask=mode==0?2u:mode==1?4u:mode==2?6u:2u;const bool negative=mode==3;
            const auto isolated=render(improved,true,0,true,false,mask,true,negative);
            const bool third=std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos;
            for(const auto& xy:std::array<std::array<int,2>,5>{{{96,96},{24,24},{167,24},{24,167},{167,167}}}){
                const double px=2.*(xy[0]+.5)/width-1.,py=2.*(xy[1]+.5)/height-1.;const V3 normal=normalized({.5*px,.35*py,.8});
                const V3 direction2=negative?V3{1,0,0}:V3{std::sqrt(.5),0,std::sqrt(.5)};
                const double d2=(mask&2)?std::max(dot(normal,direction2),0.):0.,d3=(mask&4)&&third?std::max(dot(normal,V3{-.6,0,.8}),0.):0.;
                const V3 c2={.4,.25,.15},c3={.15,.35,.25},material={.55,.65,.75},texture={153./255,179./255,204./255};
                const size_t index=4*(xy[1]*width+xy[0]);
                for(unsigned channel=0;channel<3;channel++){
                    double value=(d2*c2[channel]+d3*c3[channel])*material[channel];if(hasDiffuse)value*=texture[channel];
                    if(hasFog)value=value*.08+V3{.15,.2,.3}[channel]*.92;
                    const int expected=int(std::lround(std::clamp(value,0.,1.)*255));
                    check(near(isolated[index+channel],expected,5),"isolated extra directional channel CPU oracle");
                }
                check(near(isolated[index+3],int(std::lround(.42*.6*(hasDiffuse?191./255:1.)*255)),2),"isolated directional alpha preserved");
                if(negative&&xy[0]<96&&!hasFog)check(isolated[index]<=1&&isolated[index+1]<=1&&isolated[index+2]<=1,"negative secondary dot contributes zero");
            }
        }
        if(profileIndex==0){before=render(original,true,.65f);after=pixels;const size_t center=4*(96*width+96);check(int(after[center])-int(before[center])>10,"large curved triangle receives recovered center highlight");}

        // Independent inverse transpose solve, per-corner normalization, barycentric interpolation.
        for(qaMatrixCase=1;qaMatrixCase<=3;qaMatrixCase++){
            const auto matrixPixels=render(improved,true,0,true,false,6,true,false);const bool third=std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos;
            for(const auto&xy:std::array<std::array<int,2>,5>{{{96,96},{24,24},{167,24},{24,167},{167,167}}}){
                const double px=2.*(xy[0]+.5)/width-1.,py=2.*(xy[1]+.5)/height-1.;const QV normal=qaInterpolatedInverseNormal(px,py);
                const double d2=std::max(qaDot(normal,QV{std::sqrt(.5),0,std::sqrt(.5)}),0.),d3=third?std::max(qaDot(normal,QV{-.6,0,.8}),0.):0.;
                const QV c2={.4,.25,.15},c3={.15,.35,.25},material={.55,.65,.75},texture={153./255,179./255,204./255},fog={.15,.2,.3};const size_t index=4*(xy[1]*width+xy[0]);
                for(unsigned channel=0;channel<3;channel++){double value=(d2*c2[channel]+d3*c3[channel])*material[channel];if(hasDiffuse)value*=texture[channel];if(hasFog)value=value*.08+fog[channel]*.92;
                    check(near(matrixPixels[index+channel],int(std::lround(std::clamp(value,0.,1.)*255)),5),"independent Gaussian inverse transpose multi-light oracle");}
                check(near(matrixPixels[index+3],int(std::lround(.42*.6*(hasDiffuse?191./255:1.)*255)),2),"matrix-case alpha preserved");
            }
        }
        qaMatrixCase=0;qaZeroNormal=true;const auto zeroPixels=render(improved,true,0,true,false,6,true,false);qaZeroNormal=false;
        for(const auto&xy:std::array<std::array<int,2>,3>{{{96,96},{24,24},{167,167}}}){
            const size_t index=4*(xy[1]*width+xy[0]);for(unsigned c=0;c<3;c++){const double expected=hasFog?QV{.15,.2,.3}[c]*.92*255:0;
                check(near(zeroPixels[index+c],int(std::lround(expected)),2),"zero-normal has finite secondary output/fog");}
            check(near(zeroPixels[index+3],int(std::lround(.42*.6*(hasDiffuse?191./255:1.)*255)),2),"zero-normal alpha preserved");
        }

        glDeleteProgram(original);glDeleteProgram(improved);++profileIndex;
    }
    const auto& base=multi_detail::knownPairs[0];
    auto reject=[&](std::string v,std::string f,const char* label){Candidate c;c.vertex="unchanged";const char*r=nullptr;check(!makeMultiDirectionalCandidate(v,f,unsigned(maximum),c,r)&&c.vertex=="unchanged",label);};
    reject(std::string(base.vertex)+"\n#define UNKNOWN 1\n",base.fragment,"unknown preprocessor rejected");
    reject(std::string(base.vertex)+"\n/*",base.fragment,"unterminated comment rejected");
    reject(std::string(base.vertex)+std::string(1,'\0'),base.fragment,"embedded NUL rejected");
    reject(std::string(65537,' '),base.fragment,"oversized source rejected");
    for(const std::string token:{".94","10.0",".72","DirLightDirection","MaterialEmissive","ObjMatrix","Out_Color","DirLight2Direction","DirLight2DiffuseColor"}){
        std::string v=base.vertex;const auto p=v.find(token);check(p!=std::string::npos,"negative token exists");if(p!=std::string::npos)v.replace(p,token.size(),"UNKNOWN_TOKEN");reject(v,base.fragment,"altered authored lighting rejected");
    }
    Candidate comment;const char* reason=nullptr;check(makeMultiDirectionalCandidate(std::string("/* valid comment */\n")+base.vertex,std::string("// valid comment\n")+base.fragment,unsigned(maximum),comment,reason),"format/comment equivalent exact profile accepted");
    Candidate repeated;check(!makeMultiDirectionalCandidate(comment.vertex,comment.fragment,unsigned(maximum),repeated,reason),"second transform rejected without duplicate declarations");
    write(out+"-before.rgba",before);write(out+"-after.rgba",after);
    check(qaMaxTangentError<1e-10,"independent inverse-transpose tangent orthogonality");
    check(glGetError()==GL_NO_ERROR,"final GL errors");eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);
    std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":"<<jsonString(version)<<",\"requestedGLES\":"<<major<<",\"checks\":"<<checks<<",\"profiles\":"<<profileIndex<<",\"failures\":[";
    for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<jsonString(failures[n]);}
    std::cout<<"],\"images\":[{\"file\":"<<jsonString(out+"-before.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true},{\"file\":"<<jsonString(out+"-after.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true}],\"syntheticSceneOnly\":true,\"physicalGameFrameVerified\":false}\n";
    return failures.empty()?0:1;
}
