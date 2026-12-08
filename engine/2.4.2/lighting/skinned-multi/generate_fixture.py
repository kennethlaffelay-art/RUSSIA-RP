"""Extend frozen skin motion fixture; all outputs stay isolated evening-only."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def main():
 base=OLD/'lighting/skin_fixture.cpp';s=base.read_text()
 s=s.replace('skin_transform.h','skinned_multi_transform.h').replace('known_skin_profiles.h','known_skinned_multi_profiles.h').replace('skin_detail','skinned_multi_detail').replace('makeSkinLightingCandidate','makeSkinnedMultiDirectionalCandidate')
 s=replace(s,'static int activePose=0;', '''// Mode0 all;1 L2-only;2 L3-only;3 primary-backlight with primary forward
// facing away;4 negative-dot L2. Modes1/2/4 have zero primary RGB and Env=0.
static int activePose=0;
static int activeLightMode=0;
static unsigned activeBoneBound=96;
static bool activeBoundaryBones=true;''')
 s=replace(s,'    u3(p,"DirLightDirection",0,0,1);u3(p,"DirBackLightDirection",.4f,.1f,.6f);u3(p,"DirLightDiffuseColor",lights?.8f:0,lights?.7f:0,lights?.6f:0);scalar(p,"AlphaModulate",.73f);', '''    const bool primary=lights&&(activeLightMode==0||activeLightMode==3);
    const bool secondary=lights&&(activeLightMode==0||activeLightMode==1||activeLightMode==4);
    const bool tertiary=lights&&(activeLightMode==0||activeLightMode==2);
    u3(p,"DirLightDirection",0,0,activeLightMode==3?-1:1);u3(p,"DirBackLightDirection",.4f,.1f,.6f);
    u3(p,"DirLightDiffuseColor",primary?.8f:0,primary?.7f:0,primary?.6f:0);
    u3(p,"DirLight2Direction",.7071067811865476f,0,activeLightMode==4?-.7071067811865476f:.7071067811865476f);
    u3(p,"DirLight2DiffuseColor",secondary?.4f:0,secondary?.25f:0,secondary?.15f:0);
    u3(p,"DirLight3Direction",-.6f,0,.8f);u3(p,"DirLight3DiffuseColor",tertiary?.15f:0,tertiary?.35f:0,tertiary?.25f:0);
    scalar(p,"AlphaModulate",.73f);''')
 s=replace(s,'    glVertexAttrib4f(5,0,1,2,3);\n    GLfloat bones[48]{};', '''    const unsigned start=activeBoundaryBones?activeBoneBound/3-4:0;
    glVertexAttrib4f(5,float(start),float(start+1),float(start+2),float(start+3));
    std::vector<GLfloat> bones(activeBoneBound*4,0);
    for(unsigned n=0;n<activeBoneBound/3;n++){bones[n*12]=1;bones[n*12+5]=1;bones[n*12+10]=1;}''')
 s=replace(s,'float* b=bones+n*12;', 'float* b=bones.data()+(start+n)*12;')
 s=replace(s,'glUniform4fv(boneLocation,12,bones);','glUniform4fv(boneLocation,GLsizei(activeBoneBound),bones.data());')
 s=replace(s,'static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool alphaModulate){','static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool alphaModulate,bool three,double coefficient=.65){')
 s=replace(s,'const double px=2.*(x+.5)/width-1.,py=2.*(y+.5)/height-1.,coefficient=.65;','const double px=2.*(x+.5)/width-1.,py=2.*(y+.5)/height-1.;')
 s=replace(s,'        const double response=(wrapped?std::max((n[2]+.30)/1.30,0.):std::max(n[2],0.))+std::max(.4*n[0]+.1*n[1]+.6*n[2],0.);\n        double value=ambient[c]*material[c]*.94+emissive[c]+response*light[c]*md[c];', '''        const bool primary=activeLightMode==0||activeLightMode==3;
        const bool secondary=activeLightMode==0||activeLightMode==1||activeLightMode==4;
        const bool tertiary=activeLightMode==0||activeLightMode==2;
        const double primaryDot=n[2]*(activeLightMode==3?-1:1);
        const double response=(wrapped?std::max((primaryDot+.30)/1.30,0.):std::max(primaryDot,0.))+std::max(.4*n[0]+.1*n[1]+.6*n[2],0.);
        const V3 l2={.4,.25,.15},l3={.15,.35,.25};
        double energy=primary?response*light[c]:0;
        if(secondary)energy+=std::max(dot(n,V3{std::sqrt(.5),0,activeLightMode==4?-std::sqrt(.5):std::sqrt(.5)}),0.)*l2[c];
        if(three&&tertiary)energy+=std::max(dot(n,V3{-.6,0,.8}),0.)*l3[c];
        double value=ambient[c]*material[c]*.94+emissive[c]+energy*md[c];''')
 s=replace(s,'value=value*(1-coefficient*f)+env[c]*coefficient*f+light[c]*s/(.72+s);','value=value*(1-coefficient*f)+env[c]*coefficient*f+(primary?light[c]:0)*s/(.72+s);')
 s=replace(s,'      for(unsigned bound:{48u,96u,192u}) {','      for(unsigned bound:{48u,96u,192u}) {\n        activeBoneBound=bound;activeBoundaryBones=true;activeLightMode=0;')
 s=replace(s,'        const GLuint original=program(vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);', '''        const GLuint original=program(vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);
        const bool three=std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos;
        check(glGetUniformLocation(improved,"DirLight2Direction")>=0&&glGetUniformLocation(improved,"DirLight2DiffuseColor")>=0,"secondary native uniform channel active");
        check((glGetUniformLocation(improved,"DirLight3Direction")>=0)==three,"tertiary native uniform channel matches exact profile");''')
 s=replace(s,'oracle(xy[0],xy[1],diffuse,fog,wrapped,alpha)','oracle(xy[0],xy[1],diffuse,fog,wrapped,alpha,three)')
 s=replace(s,'          if(!activePose)identity=emissiveImproved;', '''          if(bound==96&&activePose==1){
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
          if(!activePose)identity=emissiveImproved;''')
 s=replace(s,'"MaterialEmissive","ObjMatrix","Out_Color"','"MaterialEmissive","ObjMatrix","Out_Color","DirLight2Direction","DirLight2DiffuseColor","DirBackLightDirection"')
 # A three-light source must reject altered direction/color tokens as well.
 s=replace(s,'    Candidate comment;const char* reason=nullptr;', '''    for(const auto& profile:skinned_multi_detail::knownSkinPairs)if(std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos){
      for(const std::string token:{"DirLight3Direction","DirLight3DiffuseColor"}){std::string v=profile.vertex;const auto pos=v.find(token);v.replace(pos,token.size(),"UNKNOWN_TOKEN");reject(v,profile.fragment,"altered tertiary native light rejected");}break;
    }
    Candidate comment;const char* reason=nullptr;''')
 s=s.replace('"skin CPU oracle "','"skinned multi CPU oracle "')
 (ROOT/'skinned_multi_fixture.cpp').write_text(s,encoding='utf8',newline='\n')
 report={'schema':'rrp-evening-skinned-multi-fixture-generation-v1','baseFixtureSHA256':sha(base),'fixtureSHA256':sha(ROOT/'skinned_multi_fixture.cpp'),'boneBounds':[48,96,192],'weights3':[.5,.3,.2,0],'weights4':[.4,.3,.2,.1],'indices':'final four valid bones at each bound; low-index bit-identical control at bound96','poses':['identity','weighted four affine transforms from original fixture'],'additionalLightModes':['all','Dir2-only-primaryRGB0-env0','Dir3-only-primaryRGB0-env0','primary-away-with-sameRGB-backlight-env0','Dir2-negative-dot-env0'],'RGBByteTolerance':5,'alphaByteTolerance':2,'productionModified':False}
 (ROOT/'fixture-generation-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
