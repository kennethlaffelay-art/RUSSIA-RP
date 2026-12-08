"""Actual NEXT wrapper plus unchanged82 legacy and20 new real GL profiles."""
import pathlib,json,hashlib,subprocess,datetime
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;P=E/'lighting/multi-directional-next';B=H/'wrapper';B.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=V/'integrated-normal/integrated_material_fixture.cpp';old_report=json.loads((V/'integrated-normal/build-report.json').read_text());assert sha(old)==old_report['fixtureCopySHA256'];wrapper=E/'next-integration/material_link.cpp';assert sha(wrapper)=='64daf1ecea9d88fe8a3e6404d0a00bc1bf0de106c3b682ba616f5880e51e7d33'
sources=[wrapper,E/'materials/material_transform.cpp',E/'lighting/lighting_transform.cpp',E/'lighting/skin_transform.cpp',E/'normal_math/normal_adapter.cpp',P/'multi_transform.cpp'];inputs=[old,*sources,*P.glob('*.h'),E/'materials/material_link.h',E/'materials/material_transform.h'];pins={str(p):sha(p)for p in inputs};s=old.read_text('utf8')
s=s.replace('#include "material_link.h"','#include "material_link.h"\n#include "'+str(P/'multi_transform.h').replace('\\','/')+'"\n#include "'+str(P/'known_multi_profiles.h').replace('\\','/')+'"',1)
helper=r'''
static GLint qaForcedVaryings=-1;
extern "C" void __real_glGetIntegerv(GLenum,GLint*);
extern "C" void __wrap_glGetIntegerv(GLenum name,GLint*value){if(name==GL_MAX_VARYING_VECTORS&&qaForcedVaryings>=0){*value=qaForcedVaryings;return;}__real_glGetIntegerv(name,value);}
static std::vector<std::string> activeMetadata(GLuint p,bool uniforms){
 GLint count=0;glGetProgramiv(p,uniforms?GL_ACTIVE_UNIFORMS:GL_ACTIVE_ATTRIBUTES,&count);check(count>=0&&count<=256,"bounded active GL metadata");std::vector<std::string> result;
 for(GLint i=0;i<count;i++){char name[256]{};GLsizei n=0;GLint size=0;GLenum type=0;if(uniforms)glGetActiveUniform(p,GLuint(i),sizeof(name),&n,&size,&type,name);else glGetActiveAttrib(p,GLuint(i),sizeof(name),&n,&size,&type,name);result.push_back(std::string(name)+":"+std::to_string(type)+":"+std::to_string(size));}
 std::sort(result.begin(),result.end());return result;
}
'''
needle='static unsigned forcedCalls=0;';assert s.count(needle)==1;s=s.replace(needle,helper+'\n'+needle)
extra=r'''
    unsigned integratedMultiProfiles=0;bool alteredThirdChecked=false;
    for(const auto& pair:multi_detail::knownPairs){
        const std::string name="integrated-multi-"+std::to_string(integratedMultiProfiles++);const Profile profile{name.c_str(),pair.vertex,pair.fragment};
        Candidate candidate;const char* reason=nullptr;check(makeMultiDirectionalCandidate(pair.vertex,pair.fragment,maxVaryings,candidate,reason),name+" standalone match");
        auto p=program(profile);glLinkProgram(p.p);check(linked(p.p),name+" original metadata link");const auto originalUniforms=activeMetadata(p.p,true),originalAttributes=activeMetadata(p.p,false),vs=std::vector<std::string>{source(p.v),source(p.f)};
        check(linkWithMaterialCandidate(p.p,glLinkProgram)==LinkResult::Improved,name+" actual NEXT wrapper improved");check(linked(p.p)&&attachments(p),name+" linked/restored attachments");
        check(source(p.v)==vs[0]&&source(p.f)==vs[1],name+" original shader source ownership unchanged");check(activeMetadata(p.p,true)==originalUniforms&&activeMetadata(p.p,false)==originalAttributes,name+" active uniform/attribute name-type-array metadata preserved");
        check(glGetAttribLocation(p.p,"Position")==0&&glGetAttribLocation(p.p,"Normal")==1&&glGetAttribLocation(p.p,"GlobalColor")==2,name+" explicit attribute bindings preserved");
        check(glGetUniformLocation(p.p,"DirLight2Direction")>=0&&glGetUniformLocation(p.p,"DirLight2DiffuseColor")>=0,name+" existing second-light uniform transport active");
        if(std::string(pair.vertex).find("DirLight3Direction")!=std::string::npos)check(glGetUniformLocation(p.p,"DirLight3Direction")>=0&&glGetUniformLocation(p.p,"DirLight3DiffuseColor")>=0,name+" existing third-light uniforms active");
        GLint current=-1;glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(current==0,name+" current program unchanged");errors(name.c_str());cleanup(p);
        auto budget=program(profile);qaForcedVaryings=GLint(candidate.varyingVectors)-1;const auto budgetResult=linkWithMaterialCandidate(budget.p,glLinkProgram);qaForcedVaryings=-1;
        check(budgetResult==LinkResult::VaryingBudget,name+" actual wrapper forced varying budget fallback");check(linked(budget.p)&&attachments(budget)&&source(budget.v)==pair.vertex,name+" budget fallback preserves original executable/ownership");errors("multi budget query injection");cleanup(budget);
        if(integratedMultiProfiles==1){
            auto rollback=program(profile);forcedCalls=0;check(linkWithMaterialCandidate(rollback.p,forceFirstLinkFailure)==LinkResult::CloneLinkFailed,"multi actual clone link failure rollback");check(forcedCompileStatus==GL_TRUE&&forcedInitialStatus==GL_FALSE&&forcedCalls==2&&linked(rollback.p)&&attachments(rollback),"multi rollback really relinks originals");errors("multi rollback");cleanup(rollback);
            auto pending=program(profile);glDeleteShader(pending.f);check(linkWithMaterialCandidate(pending.p,glLinkProgram)==LinkResult::PendingDelete,"multi pending-delete pass through");check(linked(pending.p)&&attachments(pending),"multi pending-delete ownership");cleanup(pending);
            auto bound=program(profile);glLinkProgram(bound.p);glUseProgram(bound.p);check(linkWithMaterialCandidate(bound.p,glLinkProgram)==LinkResult::CurrentProgram,"multi current program pass through");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==bound.p&&linked(bound.p)&&attachments(bound),"multi bound program remains current");glUseProgram(0);cleanup(bound);
            auto shared=program(profile);auto peer=glCreateProgram();glAttachShader(peer,shared.v);glAttachShader(peer,shared.f);glLinkProgram(peer);const auto peerMetadata=activeMetadata(peer,true);check(linked(peer),"multi shared peer initially linked");glUseProgram(peer);check(linkWithMaterialCandidate(shared.p,glLinkProgram)==LinkResult::Improved,"multi shared owned program improved");glGetIntegerv(GL_CURRENT_PROGRAM,&current);check(GLuint(current)==peer&&linked(peer)&&attachments(shared)&&activeMetadata(peer,true)==peerMetadata,"multi shared shader/current-peer metadata preserved");glUseProgram(0);glDeleteProgram(peer);cleanup(shared);errors("multi shared ownership");
            std::string altered=pair.vertex;const auto at=altered.find(".94");check(at!=std::string::npos,"altered multi literal present");altered.replace(at,3,".95");const Profile unknown{"altered-multi",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"altered multi original fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"altered multi source ownership preserved");cleanup(u);errors("multi unknown fallback");
        }
        if(!alteredThirdChecked&&std::string(pair.vertex).find("DirLight3Direction")!=std::string::npos){
            alteredThirdChecked=true;std::string altered=pair.vertex;const std::string old="DirLight3Direction",replacement="DirLight4Direction";for(size_t at=0;(at=altered.find(old,at))!=std::string::npos;at+=replacement.size())altered.replace(at,old.size(),replacement);
            const Profile unknown{"altered-third",altered.c_str(),pair.fragment};auto u=program(unknown);check(linkWithMaterialCandidate(u.p,glLinkProgram)==LinkResult::Unknown,"changed third-light uniform valid original fallback");check(linked(u.p)&&attachments(u)&&source(u.v)==altered,"third-light original ownership preserved");cleanup(u);errors("third light unknown fallback");
        }
    }
    check(integratedMultiProfiles==20&&alteredThirdChecked,"all20 new profiles and third-light negative covered");
'''
needle='    const Profile* chosen=nullptr;';assert s.count(needle)==1;s=s.replace(needle,extra+needle)
needle='\\"positiveProfiles\\":45'.replace('\\\\','\\');assert s.count(needle)==1;s=s.replace(needle,'\\"positiveProfiles\\":102,\\"oldPositiveProfiles\\":82,\\"newMultiProfiles\\":20'.replace('\\\\','\\'))
source=B/'next_wrapper_fixture.cpp';source.write_text(s,encoding='utf8');binary=B/'next-wrapper-fixture';compiler='C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe';args=[compiler,'--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I'+str(E/'materials'),str(source),*map(str,sources),'-Wl,--wrap=glGetIntegerv','-lEGL','-lGLESv2','-o',str(binary)]
r=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(B/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace');assert pins=={str(p):sha(p)for p in inputs}
report={'schema':'rrp-next-wrapper-independent-fixture-build-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourcePins':pins,'ownFixtureSourceSHA256':sha(source),'builderSHA256':sha(pathlib.Path(__file__)),'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'positiveProfiles':102,'oldPositiveProfiles':82,'newMultiProfiles':20,'knownInvalidOriginalProfiles':5,'forcedBudgetMechanism':'QA-only linker --wrap glGetIntegerv; onlyGL_MAX_VARYING_VECTORS overridden during20 explicit budget calls, every other query forwards real driver. Exact NEXT wrapper source unmodified.','productionOrProducerModified':False};(B/'build-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps({'binarySHA256':report['binarySHA256'],'binaryBytes':report['binaryBytes'],'positiveProfiles':102,'buildReport':str(B/'build-report.json')}))
