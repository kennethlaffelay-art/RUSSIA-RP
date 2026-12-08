from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
BASE_SHA='9e300884f03f4cfb52275fc4789326751537bad43c1ea59e79c64bf43503569f'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(source,old,new):
 assert source.count(old)==1,(old,source.count(old))
 return source.replace(old,new,1)

def main():
 assert sha(ROOT/'lighting_fixture.cpp')==BASE_SHA
 source=(ROOT/'lighting_fixture.cpp').read_text('utf8')
 source=source.replace('lighting_transform.h','skin_transform.h').replace('known_profiles.h','known_skin_profiles.h').replace('lighting_detail::knownPairs','skin_detail::knownSkinPairs').replace('makeLightingCandidate','makeSkinLightingCandidate').replace('/data/local/tmp/lighting','/data/local/tmp/skin-lighting')
 source=replace(source,'glBindAttribLocation(p,3,"TexCoord0");glLinkProgram(p);','glBindAttribLocation(p,3,"TexCoord0");glBindAttribLocation(p,4,"BoneWeight");glBindAttribLocation(p,5,"BoneIndices");glLinkProgram(p);')
 helpers='''
static int activePose=0;
static bool activeFourWeights=false;
struct Pose {double a,b,x,y,z;};
static Pose pose() {
    if(!activePose)return {1,0,0,0,0};
    const double w0=activeFourWeights?.4:.5,w1=.3,w2=.2,w3=activeFourWeights?.1:0;
    return {w0+w1*std::cos(.6)+w2*std::cos(-.3)+w3*std::cos(1.),w1*std::sin(.6)+w2*std::sin(-.3)+w3*std::sin(1.),
            w1*.2-w2*.1+w3*.05,-w1*.12+w2*.15+w3*.08,w1*.06-w2*.04+w3*.08};
}
static std::string withBoneBound(std::string vertex,const std::string& value){const auto b=vertex.find("Bones[");if(b!=std::string::npos){const auto e=vertex.find(']',b);vertex.replace(b+6,e-b-6,value);}return vertex;}
'''
 source=replace(source,'static constexpr int width=192,height=192;',helpers+'\nstatic constexpr int width=192,height=192;')
 source=replace(source,'u3(p,"DirLightDirection",0,0,1);u3(p,"DirLightDiffuseColor",lights?.8f:0,lights?.7f:0,lights?.6f:0);',
  'u3(p,"DirLightDirection",0,0,1);u3(p,"DirBackLightDirection",.4f,.1f,.6f);u3(p,"DirLightDiffuseColor",lights?.8f:0,lights?.7f:0,lights?.6f:0);scalar(p,"AlphaModulate",.73f);')
 anchor='    glDrawArrays(GL_TRIANGLES,0,6);'
 boneUpload='''    glDisableVertexAttribArray(4);glDisableVertexAttribArray(5);
    glVertexAttrib4f(4,activeFourWeights?.4f:.5f,.3f,.2f,activeFourWeights?.1f:0.f);
    glVertexAttrib4f(5,0,1,2,3);
    GLfloat bones[48]{};
    const float angles[]={0,.6f,-.3f,1.f},tx[]={0,.2f,-.1f,.05f},ty[]={0,-.12f,.15f,.08f},tz[]={0,.06f,-.04f,.08f};
    for(unsigned n=0;n<4;n++){const float angle=activePose?angles[n]:0;const float c=std::cos(angle),s=std::sin(angle);float* b=bones+n*12;
        b[0]=c;b[1]=-s;b[3]=activePose?tx[n]:0;b[4]=s;b[5]=c;b[7]=activePose?ty[n]:0;b[10]=1;b[11]=activePose?tz[n]:0;}
    const GLint boneLocation=glGetUniformLocation(p,"Bones[0]");if(boneLocation>=0)glUniform4fv(boneLocation,12,bones);
'''
 source=replace(source,anchor,boneUpload+anchor)
 source=replace(source,'static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped){','static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool alphaModulate){')
 source=replace(source,'const V3 n=normalized({.5*px,.35*py,.8}),v=normalized({px,py,-3});const double nv=dot(n,v);',
 '''const auto transform=pose();const double det=transform.a*transform.a+transform.b*transform.b;
    const double sx=(transform.a*(px-transform.x)+transform.b*(py-transform.y))/det,sy=(-transform.b*(px-transform.x)+transform.a*(py-transform.y))/det;
    const V3 n=normalized({transform.a*.5*sx-transform.b*.35*sy,transform.b*.5*sx+transform.a*.35*sy,.8}),v=normalized({px,py,transform.z-3});const double nv=dot(n,v);''')
 source=replace(source,'const double response=wrapped?std::max((n[2]+.12)/1.12,0.):std::max(n[2],0.);',
  'const double response=(wrapped?std::max((n[2]+.30)/1.30,0.):std::max(n[2],0.))+std::max(.4*n[0]+.1*n[1]+.6*n[2],0.);')
 source=replace(source,'result[3]=int(std::lround(.42*.6*(diffuse?191./255:1.)*255));return result;',
  'result[3]=int(std::lround(.42*.6*(diffuse?191./255:1.)*(alphaModulate?.73:1.)*255));return result;')
 start=source.index('    unsigned profileIndex=0;std::vector<unsigned char> before,after;')
 end=source.index('    const auto& base=skin_detail::knownSkinPairs[0];',start)
 loop='''    unsigned profileIndex=0;std::vector<unsigned char> before,after;
    for(const auto& profile:skin_detail::knownSkinPairs){
      activeFourWeights=std::string(profile.vertex).find("BlendIndexArray.w")!=std::string::npos;
      for(unsigned bound:{48u,96u,192u}) {
        const auto vertex=withBoneBound(profile.vertex,std::to_string(bound));
        Candidate candidate;const char* reason=nullptr;const bool accepted=makeSkinLightingCandidate(vertex,profile.fragment,unsigned(maximum),candidate,reason);
        check(accepted,std::string("captured skin profile ")+profile.name+" Bones["+std::to_string(bound)+"] reason:"+(reason?reason:"null"));
        if(!accepted)continue;
        check(candidate.varyingVectors<=unsigned(maximum),"skin varying budget bounded");
        Candidate sentinel;sentinel.vertex="unchanged";const char* rejected=nullptr;
        check(!makeSkinLightingCandidate(vertex,profile.fragment,candidate.varyingVectors-1,sentinel,rejected)&&sentinel.vertex=="unchanged"&&std::string(rejected)=="varying-budget","skin low varying safe fallback");
        check(candidate.vertex.find("uniform highp vec4 Bones["+std::to_string(bound)+"]")!=std::string::npos,"original bone array bound retained");
        const GLuint original=program(vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);
        const bool diffuse=std::string(profile.fragment).find("uniform sampler2D Diffuse;")!=std::string::npos,fog=std::string(profile.fragment).find("Out_FogAmt")!=std::string::npos,wrapped=std::string(profile.vertex).find("float rrWrap(")!=std::string::npos,alpha=std::string(profile.fragment).find("AlphaModulate")!=std::string::npos;
        std::vector<unsigned char> identity;
        for(activePose=0;activePose<2;activePose++) {
          const auto flatOriginal=render(original,false,0),flatImproved=render(improved,false,0);
          check(pixelsNear(flatOriginal,flatImproved,2),"original weighted bone geometry/coverage/alpha and flat diffuse preserved");
          const auto emissiveOriginal=render(original,false,0,false,true),emissiveImproved=render(improved,false,0,false,true);
          check(pixelsNear(emissiveOriginal,emissiveImproved,2),"emissive-only posed bones preserve original coverage and alpha");
          const auto pixels=render(improved,true,.65f);
          for(const auto& xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}) {
            const auto expected=oracle(xy[0],xy[1],diffuse,fog,wrapped,alpha);const size_t index=4*(xy[1]*width+xy[0]);
            for(unsigned c=0;c<4;c++)check(near(pixels[index+c],expected[c],c==3?2:5),std::string("skin CPU oracle ")+profile.name+" pose"+std::to_string(activePose)+" pixel"+std::to_string(xy[0])+","+std::to_string(xy[1])+" channel"+std::to_string(c));
          }
          if(!activePose)identity=emissiveImproved;
          else check(!pixelsNear(identity,emissiveImproved,2),"real bone pose changes rasterized geometry");
          if(profileIndex==0&&bound==96&&activePose==1){before=render(original,true,.65f);after=pixels;}
        }
        glDeleteProgram(original);glDeleteProgram(improved);
      }
      ++profileIndex;
    }
'''
 source=source[:start]+loop+source[end:]
 source=replace(source,'    Candidate comment;const char* reason=nullptr;',
 '''    for(const std::string bound:{"0","4","769","999999999","-3","96+0","003","3.0"})reject(withBoneBound(base.vertex,bound),base.fragment,"invalid/dynamic bone bound rejected");
    {std::string v=base.vertex;const auto p=v.find("BoneWeight.x");if(p!=std::string::npos)v.replace(p,12,"BoneWeight.y");reject(v,base.fragment,"changed authored bone weights rejected");}
    Candidate comment;const char* reason=nullptr;''')
 source=source.replace('"profiles\\\":"<<profileIndex','"profiles\\\":"<<profileIndex')
 # Existing metadata remains truthful: this is a synthetic geometry fixture.
 source='// Generated from frozen directional fixture '+BASE_SHA+'; skin and motion suite.\n'+source
 (ROOT/'skin_fixture.cpp').write_text(source,encoding='utf8',newline='\n')
 (ROOT/'skin-fixture-generation-proof.json').write_text(json.dumps({'schema':'rrp-skin-fixture-generation-v1','baseFixtureSHA256':BASE_SHA,'fixtureSourceSHA256':sha(ROOT/'skin_fixture.cpp'),'boneVectorBounds':[48,96,192],'poses':2,'allThreeOrFourWeightsNonzero':True,'CPUReferenceIncludesBackLight':True},indent=2)+'\n')
 print(json.dumps({'fixtureSourceSHA256':sha(ROOT/'skin_fixture.cpp')}))

if __name__=='__main__':main()
