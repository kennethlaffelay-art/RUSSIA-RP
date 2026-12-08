from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[4];OLD=WS/'work/engine-upgrade-20261208'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 native=json.loads((ROOT/'sky-role-vm.json').read_text());source=json.loads((ROOT/'observed-source-proof.json').read_text());assert native['passed']and native['cases']==8 and native['sourceSHA256']==sha(ROOT/'probe_sky_role.py');assert source['nativeRoleReportSHA256']==sha(ROOT/'sky-role-vm.json')and len(source['profiles'])==4
 for abi,row in native['ABIs'].items():assert row['completed']and len(row['cases'])==4 and all(c['shaderFlags']=='0x10'for c in row['cases'])
 for row in source['profiles']:
  for stage in row['stages'].values():assert stage['byteEqualQualifiedOriginalProfile']and sha(ROOT/stage['file'])==stage['sha256']
 files=['audit_role.py','role-static-proof.json','probe_sky_role.py','sky-role-vm.json','capture_role_sources.py','observed-source-proof.json','README.ru.txt']
 old=['lighting/sky-research/native-sky-proof.json','lighting/sky-research/immediate-pipeline-proof.json','lighting/sky-research/sky-abi-verification.json','lighting/sky-research/timecycle-field-verification.json','lighting/sky-research/controlled-shader-proof.json']
 report={'schema':'rrp-evening-sky-role-producer-qualification-v1','status':'positive-native-role-flags-source-identity-in-bounded-model','sourceAndEvidenceSHA256':{n:sha(ROOT/n)for n in files},'historicalEvidence':[pin(OLD/n)for n in old],'nativeRoleCases':8,'nativeRoleABIs':['armeabi-v7a','arm64-v8a'],'observedShaderFlags':'0x10','nativeMPGameSourceQualityPairs':4,'allStagesByteEqualQualifiedOriginal':True,'qualifiedGradientHeaderSHA256':sha(ROOT.parent/'known_gradient_profile.h'),'sharedFamilyNotSkyOnly':True,'actualRuntimeSkyProgramObserved':False,'physicalARMGameFrameTested':False,'runtimeOrAPKModified':False,'installedHooks':0,'explicitModelAndLimits':native['limits']+['ARM32 string builder and full MP startup/device selection/patch closure are not executed.'],'runtimeInputsRemainFrozen':{'gradientCPP':sha(ROOT.parent/'gradient_transform.cpp'),'gradientHeader':sha(ROOT.parent/'gradient_transform.h'),'gradientKnown':sha(ROOT.parent/'known_gradient_profile.h')}}
 (ROOT/'sky-role-qualification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'sealSHA256':sha(ROOT/'sky-role-qualification.json'),'nativeCases':8,'sourceQualityPairs':4,'observedFlags':'0x10','realGameFrameObserved':False}))
if __name__=='__main__':main()
