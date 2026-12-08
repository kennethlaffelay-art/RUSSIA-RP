// Generated from frozen directional fixture 9e300884f03f4cfb52275fc4789326751537bad43c1ea59e79c64bf43503569f; skin and motion suite.
#include "skinned_multi_transform.h"
#include "known_skinned_multi_profiles.h"
#include "normal_adapter.h"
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
    glAttachShader(p,v);glAttachShader(p,f);glBindAttribLocation(p,0,"Position");glBindAttribLocation(p,1,"Normal");glBindAttribLocation(p,2,"GlobalColor");glBindAttribLocation(p,3,"TexCoord0");glBindAttribLocation(p,4,"BoneWeight");glBindAttribLocation(p,5,"BoneIndices");glLinkProgram(p);
    GLint good=0;glGetProgramiv(p,GL_LINK_STATUS,&good);check(good==GL_TRUE,"actual shader link");
    if(!good){char log[4096]{};glGetProgramInfoLog(p,sizeof(log),nullptr,log);std::cerr<<log<<'\n';}
    glDetachShader(p,v);glDetachShader(p,f);glDeleteShader(v);glDeleteShader(f);return p;
}
static void u3(GLuint p,const char* name,float x,float y,float z){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform3f(l,x,y,z);}
static void u4(GLuint p,const char* name,float x,float y,float z,float w){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform4f(l,x,y,z,w);}
#include "qa_skin_oracle.h"
static void matrix(GLuint p,const char* name){qaMatrix(p,name);}
static void scalar(GLuint p,const char* name,float value){const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniform1f(l,value);}

// Mode0 all;1 L2-only;2 L3-only;3 primary-backlight with primary forward
// facing away;4 negative-dot L2. Modes1/2/4 have zero primary RGB and Env=0.
static int activePose=0;
static int activeLightMode=0;
static unsigned activeBoneBound=96;
static bool activeBoundaryBones=true;
static bool activeFourWeights=false;
struct Pose {double a,b,x,y,z;};
static Pose pose() {
    if(!activePose)return {1,0,0,0,0};
    const double w0=activeFourWeights?.4:.5,w1=.3,w2=.2,w3=activeFourWeights?.1:0;
    return {w0+w1*std::cos(.6)+w2*std::cos(-.3)+w3*std::cos(1.),w1*std::sin(.6)+w2*std::sin(-.3)+w3*std::sin(1.),
            w1*.2-w2*.1+w3*.05,-w1*.12+w2*.15+w3*.08,w1*.06-w2*.04+w3*.08};
}
static std::string withBoneBound(std::string vertex,const std::string& value){const auto b=vertex.find("Bones[");if(b!=std::string::npos){const auto e=vertex.find(']',b);vertex.replace(b+6,e-b-6,value);}return vertex;}

static constexpr int width=192,height=192;
static std::vector<unsigned char> render(GLuint p,bool curved,float coefficient,bool lights=true,bool emissiveOnly=false){
    const float z=curved?.8f:1.f,nx=curved?.5f:0.f,ny=curved?.35f:0.f;
    const GLfloat vertices[]={-1,-1,0,-nx,-ny,z, 1,-1,0,nx,-ny,z, 1,1,0,nx,ny,z, -1,-1,0,-nx,-ny,z, 1,1,0,nx,ny,z, -1,1,0,-nx,ny,z};
    GLuint buffer=0,textures[2]{};glGenBuffers(1,&buffer);glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(vertices),vertices,GL_STATIC_DRAW);
    glGenTextures(2,textures);const unsigned char env[]={31,46,61,255},diffuse[]={153,179,204,191};
    for(unsigned n=0;n<2;n++){glActiveTexture(GL_TEXTURE0+n);glBindTexture(GL_TEXTURE_2D,textures[n]);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,n?diffuse:env);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);}
    glViewport(0,0,width,height);glDisable(GL_BLEND);glDisable(GL_DITHER);glDisable(GL_DEPTH_TEST);glDisable(GL_CULL_FACE);glClearColor(0,0,0,0);glClear(GL_COLOR_BUFFER_BIT);glUseProgram(p);
    matrix(p,"ProjMatrix");matrix(p,"ViewMatrix");matrix(p,"ObjMatrix");u3(p,"CameraPosition",0,0,3);
    u3(p,"AmbientLightColor",(emissiveOnly||qaVaried)?0:.3f,(emissiveOnly||qaVaried)?0:.35f,(emissiveOnly||qaVaried)?0:.4f);
    u4(p,"MaterialAmbient",.35f,.25f,.2f,.42f);u4(p,"MaterialDiffuse",.55f,.65f,.75f,1);
    u4(p,"MaterialEmissive",qaVaried?0:emissiveOnly?.2f:.025f,qaVaried?0:emissiveOnly?.15f:.02f,qaVaried?0:emissiveOnly?.1f:.015f,1);
    const bool primary=lights&&(activeLightMode==0||activeLightMode==3);
    const bool secondary=lights&&(activeLightMode==0||activeLightMode==1||activeLightMode==4);
    const bool tertiary=lights&&(activeLightMode==0||activeLightMode==2);
    u3(p,"DirLightDirection",0,0,activeLightMode==3?-1:1);u3(p,"DirBackLightDirection",.4f,.1f,.6f);
    u3(p,"DirLightDiffuseColor",primary?.8f:0,primary?.7f:0,primary?.6f:0);
    u3(p,"DirLight2Direction",.7071067811865476f,0,activeLightMode==4?-.7071067811865476f:.7071067811865476f);
    u3(p,"DirLight2DiffuseColor",secondary?.4f:0,secondary?.25f:0,secondary?.15f:0);
    u3(p,"DirLight3Direction",-.6f,0,.8f);u3(p,"DirLight3DiffuseColor",tertiary?.15f:0,tertiary?.35f:0,tertiary?.25f:0);
    scalar(p,"AlphaModulate",.73f);
    u3(p,"FogDistances",-100,0,1);u3(p,"FogColor",.15f,.2f,.3f);scalar(p,"EnvMapCoefficient",coefficient);
    GLint l=glGetUniformLocation(p,"EnvMap");if(l>=0)glUniform1i(l,0);l=glGetUniformLocation(p,"Diffuse");if(l>=0)glUniform1i(l,1);
    glEnableVertexAttribArray(0);glEnableVertexAttribArray(1);glDisableVertexAttribArray(2);glDisableVertexAttribArray(3);glVertexAttrib4f(2,1,1,1,.6f);glVertexAttrib2f(3,.5f,.5f);
    glVertexAttribPointer(0,3,GL_FLOAT,GL_FALSE,6*sizeof(float),nullptr);glVertexAttribPointer(1,3,GL_FLOAT,GL_FALSE,6*sizeof(float),reinterpret_cast<void*>(3*sizeof(float)));
    glDisableVertexAttribArray(4);glDisableVertexAttribArray(5);
    glVertexAttrib4f(4,activeFourWeights?.4f:.5f,.3f,.2f,activeFourWeights?.1f:0.f);
    const unsigned start=activeBoundaryBones?activeBoneBound/3-4:0;
    glVertexAttrib4f(5,float(start),float(start+1),float(start+2),float(start+3));
    std::vector<GLfloat> bones(activeBoneBound*4,0);
    for(unsigned n=0;n<activeBoneBound/3;n++){bones[n*12]=1;bones[n*12+5]=1;bones[n*12+10]=1;}
    const float angles[]={0,.6f,-.3f,1.f},tx[]={0,.2f,-.1f,.05f},ty[]={0,-.12f,.15f,.08f},tz[]={0,.06f,-.04f,.08f};
    for(unsigned n=0;n<4;n++){const float angle=activePose?angles[n]:0;const float c=std::cos(angle),s=std::sin(angle);float* b=bones.data()+(start+n)*12;
        b[0]=c;b[1]=-s;b[3]=activePose?tx[n]:0;b[4]=s;b[5]=c;b[7]=activePose?ty[n]:0;b[10]=1;b[11]=activePose?tz[n]:0;}
    const GLint boneLocation=glGetUniformLocation(p,"Bones[0]");if(boneLocation>=0)glUniform4fv(boneLocation,GLsizei(activeBoneBound),bones.data());
    if(qaVaried)qaInstallVariedMesh(buffer,activeFourWeights,activeBoneBound);
    glDrawArrays(GL_TRIANGLES,0,6);glFinish();std::vector<unsigned char> pixels(width*height*4);glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    if(qaVaried){glDisableVertexAttribArray(2);glDisableVertexAttribArray(4);glDisableVertexAttribArray(5);}
    glUseProgram(0);glBindBuffer(GL_ARRAY_BUFFER,0);glDeleteBuffers(1,&buffer);glDeleteTextures(2,textures);check(glGetError()==GL_NO_ERROR,"render GL errors");return pixels;
}
using V3=std::array<double,3>;
static V3 normalized(V3 v){const double l=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);for(double& n:v)n/=l;return v;}
static double dot(const V3&a,const V3&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool alphaModulate,bool three,double coefficient=.65){
    const double px=2.*(x+.5)/width-1.,py=2.*(y+.5)/height-1.;
    const auto transform=pose();const double det=transform.a*transform.a+transform.b*transform.b;
    const double sx=(transform.a*(px-transform.x)+transform.b*(py-transform.y))/det,sy=(-transform.b*(px-transform.x)+transform.a*(py-transform.y))/det;
    const V3 n=normalized({transform.a*.5*sx-transform.b*.35*sy,transform.b*.5*sx+transform.a*.35*sy,.8}),v=normalized({px,py,transform.z-3});const double nv=dot(n,v);
    V3 r{};for(unsigned c=0;c<3;c++)r[c]=v[c]-2.*nv*n[c];
    const double f=.31+.69*std::pow(1.-std::abs(nv),2),s=std::pow(std::max(r[2],0.),10)*coefficient*2;
    const V3 ambient={.3,.35,.4},material={.35,.25,.2},emissive={.025,.02,.015},light={.8,.7,.6},md={.55,.65,.75},env={31./255,46./255,61./255},diff={153./255,179./255,204./255},fogColor={.15,.2,.3};
    std::array<int,4> result{};
    for(unsigned c=0;c<3;c++){
        const bool primary=activeLightMode==0||activeLightMode==3;
        const bool secondary=activeLightMode==0||activeLightMode==1||activeLightMode==4;
        const bool tertiary=activeLightMode==0||activeLightMode==2;
        const double primaryDot=n[2]*(activeLightMode==3?-1:1);
        const double response=(wrapped?std::max((primaryDot+.30)/1.30,0.):std::max(primaryDot,0.))+std::max(.4*n[0]+.1*n[1]+.6*n[2],0.);
        const V3 l2={.4,.25,.15},l3={.15,.35,.25};
        double energy=primary?response*light[c]:0;
        if(secondary)energy+=std::max(dot(n,V3{std::sqrt(.5),0,activeLightMode==4?-std::sqrt(.5):std::sqrt(.5)}),0.)*l2[c];
        if(three&&tertiary)energy+=std::max(dot(n,V3{-.6,0,.8}),0.)*l3[c];
        double value=ambient[c]*material[c]*.94+emissive[c]+energy*md[c];
        if(wrapped){const double h=std::max(value-.75,0.);value=std::min(value,.75)+h/(1+1.6*h);}
        value=std::clamp(value,0.,1.);
        if(diffuse)value*=diff[c];value=value*(1-coefficient*f)+env[c]*coefficient*f+(primary?light[c]:0)*s/(.72+s);
        if(fog)value=value*.08+fogColor[c]*.92;
        result[c]=int(std::lround(std::clamp(value,0.,1.)*255));
    }
    result[3]=int(std::lround(.42*.6*(diffuse?191./255:1.)*(alphaModulate?.73:1.)*255));return result;
}
static bool pixelsNear(const std::vector<unsigned char>&a,const std::vector<unsigned char>&b,int tolerance){
    if(a.size()!=b.size())return false;for(size_t n=0;n<a.size();n++)if(!near(a[n],b[n],tolerance))return false;return true;
}
static void write(const std::string& path,const std::vector<unsigned char>& data){std::ofstream f(path,std::ios::binary);f.write(reinterpret_cast<const char*>(data.data()),data.size());check(bool(f),"write laboratory RGBA image");}
int main(int argc,char** argv){
    int major=2;std::string out="/data/local/tmp/skin-lighting";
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
    for(const auto& profile:skinned_multi_detail::knownSkinPairs){
      activeFourWeights=std::string(profile.vertex).find("BlendIndexArray.w")!=std::string::npos;
      for(unsigned bound:{48u,96u,192u}) {
        activeBoneBound=bound;activeBoundaryBones=true;activeLightMode=0;
        const auto vertex=withBoneBound(profile.vertex,std::to_string(bound));
        Candidate candidate;const char* reason=nullptr;const bool accepted=makeSkinnedMultiDirectionalCandidate(vertex,profile.fragment,unsigned(maximum),candidate,reason);
        check(accepted,std::string("captured skin profile ")+profile.name+" Bones["+std::to_string(bound)+"] reason:"+(reason?reason:"null"));
        if(!accepted)continue;
        check(candidate.varyingVectors<=unsigned(maximum),"skin varying budget bounded");
        Candidate sentinel;sentinel.vertex="unchanged";const char* rejected=nullptr;
        check(!makeSkinnedMultiDirectionalCandidate(vertex,profile.fragment,candidate.varyingVectors-1,sentinel,rejected)&&sentinel.vertex=="unchanged"&&std::string(rejected)=="varying-budget","skin low varying safe fallback");
        check(candidate.vertex.find("uniform highp vec4 Bones["+std::to_string(bound)+"]")!=std::string::npos,"original bone array bound retained");
        const GLuint original=program(vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);
        const bool three=std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos;
        check(glGetUniformLocation(improved,"DirLight2Direction")>=0&&glGetUniformLocation(improved,"DirLight2DiffuseColor")>=0,"secondary native uniform channel active");
        check((glGetUniformLocation(improved,"DirLight3Direction")>=0)==three,"tertiary native uniform channel matches exact profile");
        const bool diffuse=std::string(profile.fragment).find("uniform sampler2D Diffuse;")!=std::string::npos,fog=std::string(profile.fragment).find("Out_FogAmt")!=std::string::npos,wrapped=std::string(profile.vertex).find("float rrWrap(")!=std::string::npos,alpha=std::string(profile.fragment).find("AlphaModulate")!=std::string::npos;
        std::vector<unsigned char> identity;
        for(activePose=0;activePose<2;activePose++) {
          const auto flatOriginal=render(original,false,0),flatImproved=render(improved,false,0);
          check(pixelsNear(flatOriginal,flatImproved,2),"original weighted bone geometry/coverage/alpha and flat diffuse preserved");
          const auto emissiveOriginal=render(original,false,0,false,true),emissiveImproved=render(improved,false,0,false,true);
          check(pixelsNear(emissiveOriginal,emissiveImproved,2),"emissive-only posed bones preserve original coverage and alpha");
          const auto pixels=render(improved,true,.65f);
          for(const auto& xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}) {
            const auto expected=oracle(xy[0],xy[1],diffuse,fog,wrapped,alpha,three);const size_t index=4*(xy[1]*width+xy[0]);
            for(unsigned c=0;c<4;c++)check(near(pixels[index+c],expected[c],c==3?2:5),std::string("skinned multi CPU oracle ")+profile.name+" pose"+std::to_string(activePose)+" pixel"+std::to_string(xy[0])+","+std::to_string(xy[1])+" channel"+std::to_string(c));
          }
          if(bound==96&&activePose==1){
            for(activeLightMode=1;activeLightMode<=4;activeLightMode++){
              const auto isolated=render(improved,true,0);
              for(const auto& xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}){
                const auto expected=oracle(xy[0],xy[1],diffuse,fog,wrapped,alpha,three,0);const size_t index=4*(xy[1]*width+xy[0]);
                for(unsigned c=0;c<4;c++)check(near(isolated[index+c],expected[c],c==3?2:5),std::string("isolated native light CPU oracle mode")+std::to_string(activeLightMode)+" "+profile.name+" channel"+std::to_string(c));
              }
            }
            activeLightMode=0;
            activeBoundaryBones=false;const auto lowIndices=render(improved,true,.65f);activeBoundaryBones=true;
            check(pixelsNear(lowIndices,pixels,0),"same packed bone transforms at low and final valid indices are bit-identical");
          }
          if(!activePose)identity=emissiveImproved;
          else check(!pixelsNear(identity,emissiveImproved,2),"real bone pose changes rasterized geometry");
          if(profileIndex==0&&bound==96&&activePose==1){before=render(original,true,.65f);after=pixels;}
        }

        if(bound==96){
          Candidate corrected=candidate;check(improveNormalMatrix(corrected),"actual frozen normal adapter matches new skinned family");
          const GLuint correctedProgram=program(corrected.vertex,corrected.fragment);qaVaried=true;activePose=1;
          for(qaWorldCase=0;qaWorldCase<4;qaWorldCase++)for(activeLightMode=1;activeLightMode<=3;activeLightMode++){
            const auto pixels=render(correctedProgram,true,0);
            for(const auto xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}){
              const auto expected=qaPixel(xy[0],xy[1],activeFourWeights,activePose,activeLightMode,three,diffuse,fog,wrapped,alpha);const size_t index=4*(xy[1]*width+xy[0]);
              for(unsigned c=0;c<4;c++){const unsigned error=unsigned(std::abs(int(pixels[index+c])-expected[c]));if(c==3)qaMaxAlphaError=std::max(qaMaxAlphaError,error);else qaMaxRGBError=std::max(qaMaxRGBError,error);
                check(error<=unsigned(c==3?2:5),std::string("independent varied-weights/world/barycentric oracle ")+profile.name+" world"+std::to_string(qaWorldCase)+" light"+std::to_string(activeLightMode)+" channel"+std::to_string(c));}
            }
          }
          qaWorldCase=0;qaZeroNormal=true;activeLightMode=1;const auto zero=render(correctedProgram,true,0);
          for(const auto xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}){const auto expected=qaPixel(xy[0],xy[1],activeFourWeights,1,1,three,diffuse,fog,wrapped,alpha);const size_t index=4*(xy[1]*width+xy[0]);for(unsigned c=0;c<4;c++)check(near(zero[index+c],expected[c],c==3?2:5),"zero-normal final RGBA oracle");}
          qaZeroNormal=false;qaVaried=false;qaWorldCase=0;activeLightMode=0;glDeleteProgram(correctedProgram);
        }
        glDeleteProgram(original);glDeleteProgram(improved);
      }
      ++profileIndex;
    }
    const auto& base=skinned_multi_detail::knownSkinPairs[0];
    auto reject=[&](std::string v,std::string f,const char* label){Candidate c;c.vertex="unchanged";const char*r=nullptr;check(!makeSkinnedMultiDirectionalCandidate(v,f,unsigned(maximum),c,r)&&c.vertex=="unchanged",label);};
    reject(std::string(base.vertex)+"\n#define UNKNOWN 1\n",base.fragment,"unknown preprocessor rejected");
    reject(std::string(base.vertex)+"\n/*",base.fragment,"unterminated comment rejected");
    reject(std::string(base.vertex)+std::string(1,'\0'),base.fragment,"embedded NUL rejected");
    reject(std::string(65537,' '),base.fragment,"oversized source rejected");
    for(const std::string token:{".94","10.0",".72","DirLightDirection","MaterialEmissive","ObjMatrix","Out_Color","DirLight2Direction","DirLight2DiffuseColor","DirBackLightDirection"}){
        std::string v=base.vertex;const auto p=v.find(token);check(p!=std::string::npos,"negative token exists");if(p!=std::string::npos)v.replace(p,token.size(),"UNKNOWN_TOKEN");reject(v,base.fragment,"altered authored lighting rejected");
    }
    for(const std::string bound:{"0","4","769","999999999","-3","96+0","003","3.0"})reject(withBoneBound(base.vertex,bound),base.fragment,"invalid/dynamic bone bound rejected");
    {std::string v=base.vertex;const auto p=v.find("BoneWeight.x");if(p!=std::string::npos)v.replace(p,12,"BoneWeight.y");reject(v,base.fragment,"changed authored bone weights rejected");}
    for(const auto& profile:skinned_multi_detail::knownSkinPairs)if(std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos){
      for(const std::string token:{"DirLight3Direction","DirLight3DiffuseColor"}){std::string v=profile.vertex;const auto pos=v.find(token);v.replace(pos,token.size(),"UNKNOWN_TOKEN");reject(v,profile.fragment,"altered tertiary native light rejected");}break;
    }
    Candidate comment;const char* reason=nullptr;check(makeSkinnedMultiDirectionalCandidate(std::string("/* valid comment */\n")+base.vertex,std::string("// valid comment\n")+base.fragment,unsigned(maximum),comment,reason),"format/comment equivalent exact profile accepted");
    Candidate repeated;check(!makeSkinnedMultiDirectionalCandidate(comment.vertex,comment.fragment,unsigned(maximum),repeated,reason),"second transform rejected without duplicate declarations");
    check(qaMaxTangentError<1e-10,"independent inverse-transpose tangent orthogonality");
    write(out+"-before.rgba",before);write(out+"-after.rgba",after);
    check(glGetError()==GL_NO_ERROR,"final GL errors");eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(display,context);eglDestroySurface(display,surface);eglTerminate(display);
    std::cout<<"{\"passed\":"<<(failures.empty()?"true":"false")<<",\"actualGLVersion\":"<<jsonString(version)<<",\"requestedGLES\":"<<major<<",\"checks\":"<<checks<<",\"profiles\":"<<profileIndex<<",\"independentVariedWeights\":true,\"worldCases\":4,\"maxIndependentRGBError\":"<<qaMaxRGBError<<",\"maxIndependentAlphaError\":"<<qaMaxAlphaError<<",\"maxTangentOrthogonalityError\":"<<qaMaxTangentError<<",\"failures\":[";
    for(size_t n=0;n<failures.size();n++){if(n)std::cout<<',';std::cout<<jsonString(failures[n]);}
    std::cout<<"],\"images\":[{\"file\":"<<jsonString(out+"-before.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true},{\"file\":"<<jsonString(out+"-after.rgba")<<",\"width\":"<<width<<",\"height\":"<<height<<",\"lowerLeftOrigin\":true}],\"syntheticSceneOnly\":true,\"physicalGameFrameVerified\":false}\n";
    return failures.empty()?0:1;
}
