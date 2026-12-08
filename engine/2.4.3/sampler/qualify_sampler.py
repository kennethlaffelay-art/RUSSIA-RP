from pathlib import Path
import hashlib,json,shutil,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 build=json.loads((ROOT/'build-report.json').read_text());cpu=json.loads((ROOT/'core-test-report.json').read_text());gpu=json.loads((ROOT/'host-gl-report-es3.json').read_text())
 assert build['passed']and cpu['passed']and gpu['passed']
 for n,h in build['sourcePins'].items():assert sha(ROOT/n)==h
 for n,entry in build['artifacts'].items():assert sha(ROOT/n)==entry['sha256']
 assert cpu['DLL_SHA256']==gpu['coreDLL_SHA256']==sha(ROOT/'sampler_test.dll')
 assert gpu['coreBuildReportSHA256']==sha(ROOT/'build-report.json')
 assert gpu['sourceSHA256']==sha(ROOT/'test_host_gl.py')and gpu['hostEGLSourceSHA256']==sha(ROOT/'host_egl.py')
 assert cpu['sourceSHA256']==sha(ROOT/'test_core.py')
 images=[]
 for view in gpu['views']:
  assert view['afterRMSEByte']<view['beforeRMSEByte']
  for info in view['files'].values():assert sha(ROOT/info['path'])==info['sha256'];images.append(info['path'])
 files=['sampler_core.cpp','sampler_core.h','build_core.py','test_exports.cpp','core_ffi.py','test_core.py','test_host_gl.py','host_egl.py','build-report.json','core-test-report.json','host-gl-report-es3.json','requested-es2-attempt.json','README.ru.txt','qualify_sampler.py',*images]
 pins={n:sha(ROOT/n)for n in files};out={'schema':'rrp-late-sampler-producer-qualification-v1','passed':True,'frozen':True,'sourcePins':pins,'hostDLL_SHA256':sha(ROOT/'sampler_test.dll'),'coreLogicCases':cpu['caseCount'],'coreLogicChecks':cpu['checks'],'actualHostGLChecks':gpu['checks'],'actualGLVersion':gpu['actualGLVersion'],'ownRequestedMaximum':4,'preserveHigherExisting':True,'mipTriggerPersistentTextureState':True,'boundES3SamplerSkip':True,'cachedGLuintIdentities':False,'GLerrorDrainCalls':0,'nativeHooksInstalledByThisModule':0,'GameFrameVerified':False,'actualES2DriverQualified':False,'phoneFPSMeasured':False,'productionAPKModified':False,'ownerScope':'sampler core and tests only; native bridge/independent QA separate','outputFolderBytes':sum(p.stat().st_size for p in ROOT.rglob('*')if p.is_file()),'hostReserveBytes':shutil.disk_usage(ROOT).free}
 assert out['outputFolderBytes']<=20*1024*1024
 (ROOT/'sampler-qualification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'passed':True,'sealSHA256':sha(ROOT/'sampler-qualification.json'),'coreCPP':pins['sampler_core.cpp'],'coreHeader':pins['sampler_core.h']}))
if __name__=='__main__':main()
