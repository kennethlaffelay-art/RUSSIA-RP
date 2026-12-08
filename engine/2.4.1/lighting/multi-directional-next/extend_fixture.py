"""Add independent-channel controls and the existing normal adapter to the lab."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
    p=ROOT/'multi_fixture.cpp';s=p.read_text()
    s=rep(s,'#include "multi_transform.h"','#include "multi_transform.h"\n#include "../../normal_math/normal_adapter.h"')
    s=rep(s,'bool lights=true,bool emissiveOnly=false){','bool lights=true,bool emissiveOnly=false,unsigned mask=7,bool pure=false,bool negativeX=false){')
    for token in ('0:.3f','0:.35f','0:.4f'):s=rep(s,'emissiveOnly?'+token,'(emissiveOnly||pure)?'+token)
    for token in ('?.2f:.025f','?.15f:.02f','?.1f:.015f'):s=rep(s,'emissiveOnly'+token,'pure?0:emissiveOnly'+token)
    for token in ('?.8f:0','?.7f:0','?.6f:0'):s=rep(s,'lights'+token,'(lights&&(mask&1))'+token)
    s=rep(s,'u3(p,"DirLight2Direction",.7071067811865476f,0,.7071067811865476f);','u3(p,"DirLight2Direction",negativeX?1.f:.7071067811865476f,0,negativeX?0.f:.7071067811865476f);')
    s=rep(s,'u3(p,"DirLight2DiffuseColor",lights?.4f:0,lights?.25f:0,lights?.15f:0);','u3(p,"DirLight2DiffuseColor",(lights&&(mask&2))?.4f:0,(lights&&(mask&2))?.25f:0,(lights&&(mask&2))?.15f:0);')
    s=rep(s,'u3(p,"DirLight3DiffuseColor",lights?.15f:0,lights?.35f:0,lights?.25f:0);','u3(p,"DirLight3DiffuseColor",(lights&&(mask&4))?.15f:0,(lights&&(mask&4))?.35f:0,(lights&&(mask&4))?.25f:0);')
    s=rep(s,'        const GLuint original=program(profile.vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);','        check(improveNormalMatrix(candidate),"existing inverse-transpose adapter accepts unchanged rrpL family");\n        const GLuint original=program(profile.vertex,profile.fragment),improved=program(candidate.vertex,candidate.fragment);')
    anchor='        if(profileIndex==0){before=render(original,true,.65f);'
    added='''        // Pure secondary/tertiary channels: no primary, ambient, emissive, environment or specular energy.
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
'''
    s=rep(s,anchor,added+anchor)
    p.write_text(s,encoding='utf8',newline='\n')
if __name__=='__main__':main()
