"""Derive next isolated skin multi-light transform from exact frozen skin kernel."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent; WS=ROOT.parents[3]; OLD=WS/'work/engine-upgrade-20261208'
BASE_SHA='103507640f2065f415fd9d054bf060b3cf2f86ff400b06a206d6c8b9b9d5119f'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def main():
 base=OLD/'lighting/skin_transform.cpp';assert sha(base)==BASE_SHA
 capture=json.loads((ROOT/'capture-proof.json').read_text('utf8')); pairs=[];pins={}; matrix=[]
 for row in capture['profiles']:
  if row['controlledRQMaxBones']!=32:continue
  vp=ROOT/row['stages']['vertex']['file'];fp=ROOT/row['stages']['fragment']['file'];v=vp.read_text();f=fp.read_text()
  pins[str(vp.relative_to(ROOT))]=sha(vp);pins[str(fp.relative_to(ROOT))]=sha(fp)
  key=(v,f)
  match=next((i for i,p in enumerate(pairs)if p[1:]==key),None)
  if match is None:match=len(pairs);pairs.append((row['flags']+'-quality'+str(row['controlledGameQuality']),v,f))
  matrix.append({'flags':row['flags'],'quality':row['controlledGameQuality'],'uniquePairIndex':match,'directions':row['directionalCount'],'weights':4 if'BlendIndexArray.w'in v else 3,'fog':'Out_FogAmt'in f,'diffuse':'uniform sampler2D Diffuse;'in f,'alphaModulate':'AlphaModulate'in f,'wrapped':'float rrWrap('in v,'varyingVectors':max(v.count('varying '),f.count('varying '))})
 header='#pragma once\n// Generated exact native MP + Game multi-directional skin pairs; Bones[96] canonical bound.\nnamespace rrp::materials::skinned_multi_detail {\nstruct KnownSkinPair {const char* name;const char* vertex;const char* fragment;};\nstatic const KnownSkinPair knownSkinPairs[]={\n'
 for name,v,f in pairs:header+=' {'+json.dumps(name)+',R"RRP_SKIN('+v+')RRP_SKIN",R"RRP_SKIN('+f+')RRP_SKIN"},\n'
 header+='};\n}\n';(ROOT/'known_skinned_multi_profiles.h').write_text(header,encoding='utf8',newline='\n')
 source=base.read_text('utf8').replace('skin_transform.h','skinned_multi_transform.h').replace('known_skin_profiles.h','known_skinned_multi_profiles.h').replace('skin_detail','skinned_multi_detail').replace('makeSkinLightingCandidate','makeSkinnedMultiDirectionalCandidate').replace('unknown-skin-lighting-profile','unknown-skinned-multi-directional-profile').replace('skin-lighting-candidate-ready','skinned-multi-directional-candidate-ready')
 source=replace(source,'    const unsigned required=std::max(varyingCount(v),varyingCount(f));','    const bool three=std::any_of(v.begin(),v.end(),[](const Token& t){return t.text=="DirLight3Direction";});\n    const unsigned required=std::max(varyingCount(v),varyingCount(f));')
 source=replace(source,'    const bool wrapped=vertex.find("float rrWrap(")!=std::string::npos;',
  '    std::string extra="diffColor+=max(dot(DirLight2Direction,WorldNormal),0.0)*DirLight2DiffuseColor;";\n'
  '    if(three)extra+="diffColor+=max(dot(DirLight3Direction,WorldNormal),0.0)*DirLight3DiffuseColor;";\n'
  '    lighting.insert(lighting.find("diffColor*=MaterialDiffuse.xyz;"),extra);\n'
  '    const bool wrapped=vertex.find("float rrWrap(")!=std::string::npos;')
 source=replace(source,'    if(wrapped)uniforms+=',
  '    uniforms+="uniform lowp vec3 DirLight2DiffuseColor;uniform highp vec3 DirLight2Direction;\\n";\n'
  '    if(three)uniforms+="uniform lowp vec3 DirLight3DiffuseColor;uniform highp vec3 DirLight3Direction;\\n";\n'
  '    if(wrapped)uniforms+=')
 source=replace(source,'    const std::string mainPrefix=',
  '    std::string secondary="rrpS_D+=max(dot(DirLight2Direction,rrpS_N),0.)*DirLight2DiffuseColor;";\n'
  '    if(three)secondary+="rrpS_D+=max(dot(DirLight3Direction,rrpS_N),0.)*DirLight3DiffuseColor;";\n'
  '    const std::string mainPrefix=')
 source=replace(source,'        "highp vec3 rrpS_D="+diffuseResponse+"*DirLightDiffuseColor*MaterialDiffuse.xyz;"',
  '        "highp vec3 rrpS_D="+diffuseResponse+"*DirLightDiffuseColor;"+secondary+"rrpS_D*=MaterialDiffuse.xyz;"')
 (ROOT/'skinned_multi_transform.cpp').write_text(source,encoding='utf8',newline='\n')
 (ROOT/'skinned_multi_transform.h').write_text('''#pragma once
#include "material_transform.h"
namespace rrp::materials {
// Exact captured 3/4-weight skin + 2/3 existing directional-light families.
// Bones[N] is the only numeric source parameter: N in [3,768], divisible by3.
// Reuses two existing varying slots; no new light sources or uniforms names.
// The original compiled program and owned clone compile/link remain GPU gates.
bool makeSkinnedMultiDirectionalCandidate(const std::string&,const std::string&,
                                         unsigned maxVaryingVectors,
                                         Candidate&,const char*& reason);
}
''',encoding='utf8',newline='\n')
 report={'schema':'rrp-evening-skinned-multi-generation-v1','baseSkinSHA256':BASE_SHA,'captureProofSHA256':sha(ROOT/'capture-proof.json'),'uniqueParameterizedPairs':len(pairs),'matrix':matrix,'captureInputs':pins,'knownProfilesSHA256':sha(ROOT/'known_skinned_multi_profiles.h'),'transformSHA256':sha(ROOT/'skinned_multi_transform.cpp'),'productionModified':False,'GLESExecuted':False,'boneArrayBoundPolicy':{'minimumVec4':3,'maximumVec4':768,'mustBeMultipleOf':3,'allOtherTokensExact':True}}
 (ROOT/'generation-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items()if k not in('matrix','captureInputs')}))
if __name__=='__main__':main()
