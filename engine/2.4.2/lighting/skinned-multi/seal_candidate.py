"""Bind frozen producer sources to independent GLES receipts; no GPU reruns."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];STAGE=ROOT.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 build=json.loads((ROOT/'build-report.json').read_text());g=json.loads((ROOT/'generation-proof.json').read_text());assert g['uniqueParameterizedPairs']==56
 for n,h in build['sourceSHA256'].items():assert sha(WS/n)==h
 for abi,row in build['artifacts'].items():assert sha(ROOT/'build'/abi/'skinned_multi_transform.o')==row['objectSHA256']
 fixture=ROOT/build['artifacts']['x86_64']['fixture'];assert sha(fixture)==build['artifacts']['x86_64']['fixtureSHA256']
 quals={};measurements={}
 for kind in('prototype','integration'):
  p=STAGE/'validation/qualification'/f'{kind}-independent-qualification.json';q=json.loads(p.read_text());assert q['status']=='passed'and q['sourceUnchangedAtSealing']
  for r in q['evidence']:
   rp=WS/r['report']['path'];assert sha(rp)==r['report']['sha256'];d=json.loads(rp.read_text());assert d['exitCode']==0 and d['fixture']['passed']and d['fixture']['failures']==[]
  assert set(r['requestedGLES']for r in q['evidence'])=={2,3}
  quals[kind]=pin(p);measurements[kind]=q.get('measurements',{})
 files=['capture_profiles.py','capture-proof.json','generate_candidate.py','generation-proof.json','known_skinned_multi_profiles.h','skinned_multi_transform.cpp','skinned_multi_transform.h','generate_fixture.py','fixture-generation-proof.json','skinned_multi_fixture.cpp','build_candidate.py','build-report.json','audit_baseline.py','baseline-resource-audit.json','README.ru.txt']
 out={'schema':'rrp-evening-skinned-multi-producer-qualification-v1','status':'qualified-isolated-candidate','sourceAndEvidenceSHA256':{n:sha(ROOT/n)for n in files},'independentQualifications':quals,'measurements':measurements,'sourceCapturePairs':240,'canonicalProfiles':56,'varyingVectorsMaximum':5,'fragmentDeclaredUniformConservativeVec4SlotsMaximum':16,'nativeABICompilePassed':['armeabi-v7a','arm64-v8a'],'actualGLESQualified':[2,3],'historicalIntegrationQualifiedWrapperSHA256':'73ecd1e9ff78599a0252cc11d856a994d0e9a503c40214f7248bcfb975c66601','physicalARMGameFrameTested':False,'newNativeLightSources':False,'newHooksInstalledByThisModule':0,'productionAPKEditedByThisModule':False,'scopeLimits':['Synthetic EGL scenes on Android x86_64 host GPU; no FPS or physical-phone benchmark.','Existing primary-only spec/wrap and primary-RGB backlight preserved, secondary/tertiary directions remain native Lambert.','Only world matrix inverse-transpose adapted; bone-normal convention unchanged.','Integration receipt binds the explicitly named historical wrapper; later wrapper changes require their own qualification.']}
 (ROOT/'skinned-multi-qualification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'qualified':True,'sealSHA256':sha(ROOT/'skinned-multi-qualification.json'),'profiles':56,'actualGLES':[2,3]}))
if __name__=='__main__':main()
