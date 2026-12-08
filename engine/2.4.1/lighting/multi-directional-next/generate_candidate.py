"""Generate isolated strict multi-directional candidate from frozen single-light code."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;LIGHT=ROOT.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def replace(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def main():
    source=(LIGHT/'lighting_transform.cpp').read_text();assert sha(source.encode())=='66ec3195cd7730bdb2a581deedfdf811229427c1b16880c0cbaeef56f6be6d40'
    source=source.replace('lighting_transform.h','multi_transform.h').replace('known_profiles.h','known_multi_profiles.h')
    source=source.replace('lighting_detail','multi_detail').replace('makeLightingCandidate','makeMultiDirectionalCandidate')
    source=source.replace('unknown-lighting-profile','unknown-multi-directional-profile').replace('lighting-candidate-ready','multi-directional-candidate-ready')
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
        '    std::string secondary="rrpL_D+=max(dot(DirLight2Direction,rrpL_N),0.)*DirLight2DiffuseColor;";\n'
        '    if(three)secondary+="rrpL_D+=max(dot(DirLight3Direction,rrpL_N),0.)*DirLight3DiffuseColor;";\n'
        '    const std::string mainPrefix=')
    source=replace(source,'        "highp vec3 rrpL_D="+diffuseResponse+"*DirLightDiffuseColor*MaterialDiffuse.xyz;"',
        '        "highp vec3 rrpL_D="+diffuseResponse+"*DirLightDiffuseColor;"+secondary+"rrpL_D*=MaterialDiffuse.xyz;"')
    (ROOT/'multi_transform.cpp').write_text(source,encoding='utf8',newline='\n')
    (ROOT/'multi_transform.h').write_text('#pragma once\n#include "../../materials/material_transform.h"\nnamespace rrp::materials {\n// Research only. Uses existing native direction/color uniforms; no positional spotlight.\nbool makeMultiDirectionalCandidate(const std::string&,const std::string&,unsigned,Candidate&,const char*&);\n}\n',encoding='utf8',newline='\n')
    captures=LIGHT/'headlight-energy-research/multi-captured';pairs=[];inputs={}
    for flags in(0x6042,0x6062,0xe042,0xe062,0x6442,0x6462,0xe442,0xe462):
        for quality in range(4):
            folder=ROOT/'multi-captured'if flags&0x400 else captures
            v=folder/f'flags-{flags:08x}-quality{quality}.vertex.glsl';f=v.with_name(v.name.replace('.vertex.','.fragment.'))
            pair=(v.read_text(),f.read_text());inputs[str(v)]=sha(v.read_bytes());inputs[str(f)]=sha(f.read_bytes())
            if pair not in pairs:pairs.append(pair)
    header='#pragma once\nnamespace rrp::materials::multi_detail {\nstruct KnownPair {const char* vertex;const char* fragment;};\nstatic const KnownPair knownPairs[]={\n'
    for v,f in pairs:header+=' {R"RRP_MULTI('+v+')RRP_MULTI",R"RRP_MULTI('+f+')RRP_MULTI"},\n'
    header+='};\n}\n';(ROOT/'known_multi_profiles.h').write_text(header,encoding='utf8',newline='\n')
    fixture=(LIGHT/'lighting_fixture.cpp').read_text().replace('lighting_transform.h','multi_transform.h').replace('known_profiles.h','known_multi_profiles.h').replace('lighting_detail','multi_detail').replace('makeLightingCandidate','makeMultiDirectionalCandidate')
    fixture=replace(fixture,'    u3(p,"FogDistances",-100,0,1);',
        '    u3(p,"DirLight2Direction",.7071067811865476f,0,.7071067811865476f);u3(p,"DirLight2DiffuseColor",lights?.4f:0,lights?.25f:0,lights?.15f:0);\n'
        '    u3(p,"DirLight3Direction",-.6f,0,.8f);u3(p,"DirLight3DiffuseColor",lights?.15f:0,lights?.35f:0,lights?.25f:0);\n'
        '    u3(p,"FogDistances",-100,0,1);')
    fixture=replace(fixture,'static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped){','static std::array<int,4> oracle(int x,int y,bool diffuse,bool fog,bool wrapped,bool three){')
    fixture=replace(fixture,'        double value=ambient[c]*material[c]*.94+emissive[c]+response*light[c]*md[c];',
        '        const V3 l2={.4,.25,.15},l3={.15,.35,.25};\n'
        '        double lighting=response*light[c]+std::max(dot(n,V3{std::sqrt(.5),0,std::sqrt(.5)}),0.)*l2[c];\n'
        '        if(three)lighting+=std::max(dot(n,V3{-.6,0,.8}),0.)*l3[c];\n'
        '        double value=ambient[c]*material[c]*.94+emissive[c]+lighting*md[c];')
    fixture=replace(fixture,'oracle(xy[0],xy[1],hasDiffuse,hasFog,wrapped)','oracle(xy[0],xy[1],hasDiffuse,hasFog,wrapped,std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos)')
    fixture=replace(fixture,'"MaterialEmissive","ObjMatrix","Out_Color"','"MaterialEmissive","ObjMatrix","Out_Color","DirLight2Direction","DirLight2DiffuseColor"')
    fixture=fixture.replace('"per-fragment lighting CPU oracle profile"','"per-fragment multi-directional CPU oracle profile"')
    (ROOT/'multi_fixture.cpp').write_text(fixture,encoding='utf8',newline='\n')
    report={'schema':'rrp-multi-directional-source-generation-v1','baseLightingSourceSHA256':sha((LIGHT/'lighting_transform.cpp').read_bytes()),'baseFixtureSHA256':sha((LIGHT/'lighting_fixture.cpp').read_bytes()),'captureInputs':inputs,'uniquePairs':len(pairs),'productionModified':False,'GLESExecuted':False}
    (ROOT/'generation-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'uniquePairs':len(pairs),'productionModified':False}))
if __name__=='__main__':main()
