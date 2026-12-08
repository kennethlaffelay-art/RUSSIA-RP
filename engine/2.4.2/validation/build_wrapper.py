import pathlib,json,hashlib,subprocess,datetime
V=pathlib.Path(__file__).resolve().parent;E=V.parent;W=E.parent.parent;O=W/'work/engine-upgrade-20261208/validation/multi-directional-next/wrapper';B=V/'wrapper';B.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=O/'next_wrapper_fixture.cpp';receipt=json.loads((O/'build-report.json').read_text());assert sha(old)==receipt['ownFixtureSourceSHA256']
sources=[E/'materials/material_link.cpp',E/'materials/material_transform.cpp',E/'lighting/lighting_transform.cpp',E/'lighting/skin_transform.cpp',E/'normal_math/normal_adapter.cpp',E/'lighting/multi-directional-next/multi_transform.cpp',E/'lighting/skinned-multi/skinned_multi_transform.cpp']
inputs=[old,*sources,*E.glob('lighting/*.h'),*E.glob('lighting/multi-directional-next/*.h'),*E.glob('lighting/skinned-multi/*.h'),*E.glob('materials/*.h'),*E.glob('normal_math/*.h')];pins={str(p.relative_to(W)):sha(p)for p in inputs};s=old.read_text()
s=s.replace('work/engine-upgrade-20261208/','work/engine-evening-20261208/')
s=s.replace('#include "material_link.h"','#include "material_link.h"\n#include "skinned_multi_transform.h"\n#include "known_skinned_multi_profiles.h"',1)
s=s.replace('glBindAttribLocation(x.p,2,"GlobalColor");','glBindAttribLocation(x.p,2,"GlobalColor");glBindAttribLocation(x.p,3,"TexCoord0");glBindAttribLocation(x.p,4,"BoneWeight");glBindAttribLocation(x.p,5,"BoneIndices");',1)
extra=r'''
    unsigned integratedSkinnedMulti=0;unsigned integratedSkinVariants=0;
    for(const auto& pair:skinned_multi_detail::knownSkinPairs){
      for(unsigned bound:{48u,96u,192u}){
        std::string vertex=pair.vertex;const auto begin=vertex.find("Bones[");const auto end=vertex.find(']',begin);vertex.replace(begin+6,end-begin-6,std::to_string(bound));
        const std::string name="integrated-skinned-multi-"+std::to_string(integratedSkinnedMulti)+"-"+std::to_string(bound);const Profile profile{name.c_str(),vertex.c_str(),pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeSkinnedMultiDirectionalCandidate(vertex,pair.fragment,maxVaryings,candidate,reason),name+" frozen prototype accepts");
        auto p=program(profile);glLinkProgram(p.p);check(linked(p.p),name+" original links");const auto uniforms=activeMetadata(p.p,true),attributes=activeMetadata(p.p,false);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual final wrapper improves");check(linked(p.p)&&attachments(p),name+" restored ownership and linked executable");
        check(source(p.v)==vertex&&source(p.f)==pair.fragment,name+" original sources unchanged");check(activeMetadata(p.p,true)==uniforms&&activeMetadata(p.p,false)==attributes,name+" active uniform/attribute names types and array bounds unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");check(glGetAttribLocation(p.p,"Position")==0&&glGetAttribLocation(p.p,"Normal")==1&&glGetAttribLocation(p.p,"GlobalColor")==2&&glGetAttribLocation(p.p,"BoneWeight")==4&&glGetAttribLocation(p.p,"BoneIndices")==5,name+" explicit weighted skin attribute bindings preserved");
        check(glGetUniformLocation(p.p,"DirLight2Direction")>=0&&glGetUniformLocation(p.p,"DirLight2DiffuseColor")>=0,name+" native second-light transport remains active");cleanup(p);errors("skinned multi metadata/ownership");
        auto budget=program(profile);qaForcedVaryings=GLint(candidate.varyingVectors)-1;const auto result=linkWithMaterialCandidate(budget.p,glLinkProgram);qaForcedVaryings=-1;
        check(result==LinkResult::VaryingBudget,name+" actual wrapper budget fallback");check(linked(budget.p)&&attachments(budget)&&source(budget.v)==vertex,name+" budget fallback preserves original executable/source");cleanup(budget);errors("skinned multi budget");
        if(integratedSkinnedMulti==0&&bound==96){
          auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"skinned multi real clone-link failure");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"skinned multi original executable rollback");cleanup(rollback);errors("skinned multi rollback");
          auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"skinned multi pending-delete fallback");check(linked(pending.p)&&attachments(pending),"skinned multi pending-delete ownership");cleanup(pending);
          auto currentProgram=program(profile);glLinkProgram(currentProgram.p);glUseProgram(currentProgram.p);check(linkWithMaterialCandidate(currentProgram.p,glLinkProgram)==LinkResult::CurrentProgram,"skinned multi current executable fallback");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==currentProgram.p&&linked(currentProgram.p)&&attachments(currentProgram),"skinned multi current ownership");glUseProgram(0);cleanup(currentProgram);
          for(const auto mutation:std::array<std::array<const char*,2>,2>{{{{"Bones[96]","Bones[96+0]"}},{{"BoneWeight.x","BoneWeight.y"}}}}){std::string changed=vertex;const auto at=changed.find(mutation[0]);check(at!=std::string::npos,"skin negative source token exists");changed.replace(at,std::strlen(mutation[0]),mutation[1]);const Profile unknown{"altered-skinned-multi",changed.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"valid altered weighted/bone source fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==changed,"altered source ownership preserved");cleanup(u);errors("skinned multi altered source");}
        }
        ++integratedSkinVariants;
      }
      ++integratedSkinnedMulti;
    }
    check(integratedSkinnedMulti==56&&integratedSkinVariants==168,"all56 weighted multi-light templates and3 bone bounds integrated");
'''
needle='    const Profile* chosen=nullptr;';assert s.count(needle)==1;s=s.replace(needle,extra+needle)
s=s.replace('\\"positiveProfiles\\":102,','\\"positiveProfiles\\":158,\\"newSkinnedMultiProfiles\\":56,\\"newSkinVariants\\":168,')
source=B/'evening_wrapper_fixture.cpp';source.write_text(s);binary=B/'evening-wrapper-fixture'
cc='C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe'
args=[cc,'--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I'+str(E/'materials'),'-I'+str(E/'lighting/skinned-multi'),str(source),*map(str,sources),'-Wl,--wrap=glGetIntegerv','-lEGL','-lGLESv2','-o',str(binary)]
r=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(B/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace');assert pins=={str(p.relative_to(W)):sha(p)for p in inputs}
report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourcePins':pins,'ownFixtureSourceSHA256':sha(source),'builderSHA256':sha(pathlib.Path(__file__)),'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'profileTemplates':158,'oldProfileTemplates':102,'newProfileTemplates':56,'newBoneBoundVariants':168,'knownInvalidOriginalProfiles':5,'productionSourceModified':False};(B/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
