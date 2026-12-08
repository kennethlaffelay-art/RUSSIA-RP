"""Bind isolated gradient producer to independently verified GPU/GL receipts."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];STAGE=ROOT.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 build=json.loads((ROOT/'build-report.json').read_text());arm=json.loads((ROOT/'arm-compile-report.json').read_text())
 for n,h in build['sourceSHA256'].items():assert sha(WS/n)==h
 for n,h in arm['sourceSHA256'].items():assert sha(WS/n)==h
 for row in arm['artifacts'].values():assert sha(ROOT/row['file'])==row['sha256']
 assert sha(ROOT/'build/gradient-fixture')==build['binarySHA256']
 p=STAGE/'validation/qualification/gradient-independent-qualification.json';q=json.loads(p.read_text());assert q['status']=='passed'and q['sourceUnchangedAtSealing']
 for n,h in q['sourceBinding']['producer'].items():assert sha(WS/n)==h
 for row in q['evidence']:
  rp=WS/row['report']['path'];assert sha(rp)==row['report']['sha256'];d=json.loads(rp.read_text());assert d['exitCode']==0 and d['fixture']['passed']and d['fixture']['failures']==[]
 v1=ROOT/'history/v1';a=(v1/'gradient_transform.cpp').read_text();b=(ROOT/'gradient_transform.cpp').read_text()
 def shader(s):return s[s.index('const char* fragment='):s.index(')RRP_G";')+len(')RRP_G";')]
 assert shader(a)==shader(b),'V1 shader formula unexpectedly changed'
 assert a[a.index('bool makeGradientCandidate'):]==b[b.index('bool makeGradientCandidate'):]
 failed=STAGE/'validation/results/fx-gradient-off-v1-16493d52-43d024bf-es2/report.json';d=json.loads(failed.read_text());assert d['exitCode']==1 and len(d['fixture']['failures'])==3
 files=['gradient_transform.cpp','gradient_transform.h','known_gradient_profile.h','gradient_fixture.cpp','generate_candidate.py','generation-proof.json','build_candidate.py','build-report.json','compile_arm.py','arm-compile-report.json','README.ru.txt']
 out={'schema':'rrp-evening-gradient-producer-qualification-v1','status':'qualified-candidate-with-native-context-capability-gate','sourceAndEvidenceSHA256':{n:sha(ROOT/n)for n in files},'independentQualification':pin(p),'measurements':q['measurements'],'historicalV1Failure':pin(failed),'V1ShaderFormulaAndTransformTailUnchanged':True,'V1ToV2Changes':'CPU core-or-exact-extension parser and corrected blend-reference criteria; unchanged shader amplitude/gain thresholds.','canonicalProfileCount':1,'varyingVectors':2,'newUniformNames':0,'textured0x30Excluded':True,'actualNativeSkyRoleProven':False,'runtimeCapabilityPolicy':{'GLES2':'exact OES standard derivatives token required; tested absent -> original fallback','GLES3':'core derivatives, owned clone compile/link still required'},'historicalQualifiedWrapperSHA256':'5c005a008893558e2fc5841825863162e69cdceec6fb80ac7bbeb87ed59de8cb','physicalARMGameFrameTested':False,'productionAPKEditedByThisModule':False,'hooksInstalledByThisModule':0,'scopeLimits':q['limits']}
 (ROOT/'gradient-qualification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'qualified':True,'sealSHA256':sha(ROOT/'gradient-qualification.json'),'physicalGameFrame':False,'actualSkyRoleProven':False}))
if __name__=='__main__':main()
