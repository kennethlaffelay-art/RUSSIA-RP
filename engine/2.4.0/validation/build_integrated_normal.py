"""Compile an isolated fixture against the actual, unchanged integrated wrapper."""
import pathlib,json,hashlib,subprocess,datetime
V=pathlib.Path(__file__).resolve().parent;ROOT=V.parent;WS=V.parents[2]
B=V/'integrated-normal';B.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
sources=[ROOT/'materials/material_transform.cpp',ROOT/'materials/material_link.cpp',ROOT/'lighting/lighting_transform.cpp',ROOT/'lighting/skin_transform.cpp',ROOT/'normal_math/normal_adapter.cpp']
fixture=ROOT/'materials/material_fixture.cpp'
profiles=WS/'work/render-upgrade-20261207/materials/fixtures/profiles.h'
inputs=[*sources,fixture,*sorted((ROOT/'materials').glob('*.h')),*sorted((ROOT/'lighting').glob('*.h')),*sorted((ROOT/'normal_math').glob('*.h')),profiles]
pins={str(p):sha(p)for p in inputs}
assert sha(ROOT/'materials/material_link.cpp')=='8810cae0e42c8c3fd238ed8923f7a484ee45605c8a13f846443365c7e0435af5'
s=fixture.read_text().replace('#include "fixtures/profiles.h"','#include "'+str(profiles).replace('\\','/')+'"')
s=s.replace('#include "material_link.h"','#include "material_link.h"\n#include "'+str(ROOT/'lighting/lighting_transform.h').replace('\\','/')+'"\n#include "'+str(ROOT/'lighting/known_profiles.h').replace('\\','/')+'"')
extra=r'''
    unsigned integratedLightingProfiles=0;
    for(const auto& pair:lighting_detail::knownPairs){
        const std::string name="integrated-lighting-"+std::to_string(integratedLightingProfiles++);
        const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeLightingCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);const auto vs=source(p.v),fs=source(p.f);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual wrapper improved");
        check(linked(p.p)&&attachments(p),name+" linked and restored attachments");
        check(source(p.v)==vs&&source(p.f)==fs,name+" source ownership unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        if(integratedLightingProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"lighting candidate failure rollback");
            check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"lighting rollback really relinks original");errors("lighting rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"lighting pending-delete pass through");check(linked(pending.p)&&attachments(pending),"lighting pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"lighting current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"lighting bound program preserved");glUseProgram(0);cleanup(bound);
            std::string altered=pair.vertex;const auto where=altered.find(".94");check(where!=std::string::npos,"altered lighting literal fixture");altered.replace(where,3,".95");const Profile unknown{"altered-lighting",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered authored lighting original pass through");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"altered source original ownership");cleanup(u);errors("lighting negative branch");
        }
    }
'''
s=s.replace('#include "material_link.h"','#include "material_link.h"\n#include "'+str(ROOT/'lighting/skin_transform.h').replace('\\','/')+'"\n#include "'+str(ROOT/'lighting/known_skin_profiles.h').replace('\\','/')+'"')
skinExtra=r'''
    unsigned integratedSkinProfiles=0;
    for(const auto& pair:skin_detail::knownSkinPairs){
        const std::string name="integrated-skin-"+std::to_string(integratedSkinProfiles++);
        const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeSkinLightingCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);const auto vs=source(p.v),fs=source(p.f);
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual wrapper improved");
        check(linked(p.p)&&attachments(p),name+" linked and restored attachments");
        check(source(p.v)==vs&&source(p.f)==fs,name+" source ownership unchanged");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        if(integratedSkinProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"skin candidate failure rollback");
            check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"skin rollback really relinks original");errors("skin rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"skin pending-delete pass through");check(linked(pending.p)&&attachments(pending),"skin pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"skin current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"skin bound program preserved");glUseProgram(0);cleanup(bound);
            auto shared=program(profile);auto peer=glCreateProgram();glAttachShader(peer,shared.v);glAttachShader(peer,shared.f);glLinkProgram(peer);check(linked(peer),"skin shared peer initially linked");glUseProgram(peer);check(linkWithMaterialCandidate(shared.p,glLinkProgram)==LinkResult::Improved,"skin shared program improved");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==peer&&linked(peer)&&attachments(shared),"skin shared ownership and current peer preserved");glUseProgram(0);glDeleteProgram(peer);cleanup(shared);errors("skin shared shader ownership");
            for(const auto field:std::array<std::array<const char*,2>,2>{{{{"Bones[96]","Bones[96+0]"}},{{"BoneWeight.x","BoneWeight.y"}}}}){
                std::string changed=pair.vertex;const auto where=changed.find(field[0]);check(where!=std::string::npos,"altered skin fixture literal exists");changed.replace(where,std::strlen(field[0]),field[1]);const Profile unknown{"altered-skin",changed.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered authored bones/weights original pass through");check(linked(u.p)&&attachments(u)&&source(u.v)==changed,"altered skin source and attachment ownership");cleanup(u);errors("skin negative branch");
            }
        }
    }
'''
extra+=skinExtra
needle='    const Profile* chosen=nullptr;' ;assert s.count(needle)==1;s=s.replace(needle,extra+needle)
copy=B/'integrated_material_fixture.cpp';copy.write_text(s)
compiler=pathlib.Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');exe=B/'integrated-material-fixture'
cmd=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I'+str(ROOT/'materials'),str(copy),*map(str,sources),'-lEGL','-lGLESv2','-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(B/'build.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode()
assert pins=={str(p):sha(p)for p in inputs}
report={'schema':'rrp-integrated-material-qa-build-v1','sourcePins':pins,'fixtureCopySHA256':sha(copy),'binarySHA256':sha(exe),'binaryBytes':exe.stat().st_size,'addedLightingProfileCount':9,'addedSkinProfileCount':28,'originalSourcesModified':False,'GLRuntimeTested':False,'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(B/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
