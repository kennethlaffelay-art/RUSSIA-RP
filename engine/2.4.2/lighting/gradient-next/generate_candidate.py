"""Exact shared untextured vertex-color candidate; OFF pending actual QA."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 capture=OLD/'lighting/sky-research/controlled-shaders'; pairs=[];pins={}
 for q in range(4):
  v=capture/f'flags-00000010-quality{q}.vertex.glsl';f=capture/f'flags-00000010-quality{q}.fragment.glsl';pins[str(v.relative_to(WS))]=sha(v);pins[str(f.relative_to(WS))]=sha(f)
  pair=(v.read_text(),f.read_text())
  if pair not in pairs:pairs.append(pair)
 assert len(pairs)==1
 v,f=pairs[0]
 assert v.count('varying lowp vec4 Out_Color;')==1 and v.count('Out_Color = GlobalColor;')==1
 improvedV=v.replace('varying lowp vec4 Out_Color;','varying lowp vec4 Out_Color;varying highp vec3 rrpG_Color;').replace('Out_Color = GlobalColor;','Out_Color = GlobalColor;rrpG_Color=GlobalColor.rgb;')
 header='#pragma once\nnamespace rrp::materials::gradient_detail {\nstatic const char* originalVertex=R"RRP_G('+v+')RRP_G";\nstatic const char* originalFragment=R"RRP_G('+f+')RRP_G";\nstatic const char* candidateVertex=R"RRP_G('+improvedV+')RRP_G";\n}\n'
 (ROOT/'known_gradient_profile.h').write_text(header,encoding='utf8',newline='\n')
 nativeProof=OLD/'lighting/sky-research/controlled-shader-proof.json'
 report={'schema':'rrp-evening-gradient-source-generation-v1','nativeCaptureProof':{'path':nativeProof.relative_to(WS).as_posix(),'sha256':sha(nativeProof)},'captureInputs':pins,'controlledFlags':'0x10','controlledQualityValues':[0,1,2,3],'uniquePairs':1,'textured0x30Excluded':True,'actualSkyProgramRoleProven':False,'knownProfileSHA256':sha(ROOT/'known_gradient_profile.h'),'productionModified':False}
 (ROOT/'generation-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
