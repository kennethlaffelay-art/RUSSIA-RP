"""Derive isolated skin module from frozen qualified lighting kernel.
The original lighting module is only read and remains byte-identical.
"""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
BASE_SHA='66ec3195cd7730bdb2a581deedfdf811229427c1b16880c0cbaeef56f6be6d40'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def replace(source,old,new):
 assert source.count(old)==1,(old,source.count(old))
 return source.replace(old,new,1)

def main():
 assert sha(ROOT/'lighting_transform.cpp')==BASE_SHA,'frozen directional source changed'
 capture=json.loads((ROOT/'skin-capture-proof.json').read_text('utf8'))
 pairs=[];pins={}
 for row in capture['profiles']:
  if row['controlledRQMaxBones']!=32:continue
  v=ROOT/row['stages']['vertex']['file'];f=ROOT/row['stages']['fragment']['file']
  a,b=v.read_text('utf8'),f.read_text('utf8');pins[str(v.relative_to(ROOT))]=sha(v);pins[str(f.relative_to(ROOT))]=sha(f)
  if'float rrWrap('in a:assert'(d+.30)/1.30'in a,'unexpected skin wrap formula'
  if not any(a==x[1]and b==x[2]for x in pairs):pairs.append((row['flags']+'-quality'+str(row['controlledGameQuality']),a,b))
 header='#pragma once\n// Generated exact skinned Game+MP profiles, RQMaxBones32 -> Bones[96].\nnamespace rrp::materials::skin_detail {\nstruct KnownSkinPair {const char* name;const char* vertex;const char* fragment;};\nstatic const KnownSkinPair knownSkinPairs[]={\n'
 for name,v,f in pairs:header+=' {'+json.dumps(name)+',R"RRP_SKIN('+v+')RRP_SKIN",R"RRP_SKIN('+f+')RRP_SKIN"},\n'
 header+='};\n}\n';(ROOT/'known_skin_profiles.h').write_text(header,encoding='utf8',newline='\n')
 source=(ROOT/'lighting_transform.cpp').read_text('utf8')
 source=source.replace('lighting_transform.h','skin_transform.h').replace('known_profiles.h','known_skin_profiles.h').replace('lighting_detail','skin_detail').replace('knownPairs','knownSkinPairs').replace('makeLightingCandidate','makeSkinLightingCandidate').replace('rrpL_','rrpS_').replace('unknown-lighting-profile','unknown-skin-lighting-profile').replace('lighting-candidate-ready','skin-lighting-candidate-ready')
 old='bool known(const Tokens& v,const Tokens& f) {'
 new='''// Only this one numeric uniform-array bound is parameterized. The compiled
// original shader remains the authoritative GPU budget/validity gate.
bool canonicalBones(Tokens& tokens) {
    unsigned found=0;
    for(size_t n=0;n+8<tokens.size();n++) {
        if(tokens[n].text!="uniform"||tokens[n+1].text!="highp"||tokens[n+2].text!="vec4"||tokens[n+3].text!="Bones"||tokens[n+4].text!="["||tokens[n+6].text!="]"||tokens[n+7].text!=";")continue;
        const auto& text=tokens[n+5].text;
        if(text.empty()||text.size()>3||text.front()=='0'||!std::all_of(text.begin(),text.end(),[](char c){return c>='0'&&c<='9';}))return false;
        unsigned value=0;for(char c:text)value=value*10+unsigned(c-'0');
        if(value<3||value>768||value%3)return false;
        tokens[n+5].text="96";++found;
    }
    return found==1;
}
bool known(const Tokens& input,const Tokens& f) {
    Tokens v=input;if(!canonicalBones(v))return false;'''
 source=replace(source,old,new)
 source=replace(source,'if(!lex(source.vertex,p.v)||!lex(source.fragment,p.f))return std::vector<Pair>{};','if(!lex(source.vertex,p.v)||!lex(source.fragment,p.f)||!canonicalBones(p.v))return std::vector<Pair>{};')
 source=source.replace('mat3(ObjMatrix)*Normal','mat3(ObjMatrix)*(Normal*mat3(Btl))')
 source=replace(source,'(d+.12)/1.12','(d+.30)/1.30')
 source=replace(source,'diffColor+=max(dot(DirLightDirection,WorldNormal),0.0)*DirLightDiffuseColor;','diffColor+=(max(dot(DirLightDirection,WorldNormal),0.0)+max(dot(DirBackLightDirection,WorldNormal),0.0))*DirLightDiffuseColor;')
 source=replace(source,'uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;\\n','uniform lowp vec3 DirLightDiffuseColor;uniform highp vec3 DirLightDirection;uniform highp vec3 DirBackLightDirection;\\n')
 source=replace(source,'const std::string diffuseResponse=wrapped?"rrpS_Wrap(dot(DirLightDirection,rrpS_N))":"max(dot(DirLightDirection,rrpS_N),0.)";',
  'const std::string primaryResponse=wrapped?"rrpS_Wrap(dot(DirLightDirection,rrpS_N))":"max(dot(DirLightDirection,rrpS_N),0.)";\n    const std::string diffuseResponse="("+primaryResponse+"+max(dot(DirBackLightDirection,rrpS_N),0.))";')
 source='// Derived from frozen lighting_transform.cpp '+BASE_SHA+'; isolated skin path.\n'+source
 (ROOT/'skin_transform.cpp').write_text(source,encoding='utf8',newline='\n')
 (ROOT/'skin_transform.h').write_text('''#pragma once
#include "../materials/material_transform.h"
namespace rrp::materials {
// Exact captured 3/4-weight skinned directional+backlight+specular family.
// Only Bones[N] literal may vary: N is a positive multiple3, at most768vec4.
bool makeSkinLightingCandidate(const std::string& vertex,const std::string& fragment,
                               unsigned maxVaryingVectors,Candidate& out,
                               const char*& reason);
}
''',encoding='utf8',newline='\n')
 proof={'schema':'rrp-skin-lighting-transform-generation-v1','frozenDirectionalSHA256':BASE_SHA,'uniqueParameterizedPairs':len(pairs),
  'inputSHA256':pins,'knownProfilesSHA256':sha(ROOT/'known_skin_profiles.h'),'skinTransformSHA256':sha(ROOT/'skin_transform.cpp'),
  'boneArrayBoundPolicy':{'minimumVec4':3,'maximumVec4':768,'mustBeMultipleOf':3,'allOtherTokensExact':True},'nativeOffsetsUsedAtRuntime':False}
 (ROOT/'skin-generation-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 assert sha(ROOT/'lighting_transform.cpp')==BASE_SHA
 print(json.dumps({k:v for k,v in proof.items()if k!='inputSHA256'}))

if __name__=='__main__':main()
