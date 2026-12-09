"""Freeze pure matte CPU/GPU component and isolated-stage derivation evidence."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];AUDIT=R/'research/graphics-audit'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):return {'path':path.relative_to(W).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def read(path):return json.loads(path.read_text('utf8'))
def verify(report):
 for name,pin in report.get('sourceBinding',{}).items():assert sha(W/name)==pin,name
 for value in report.get('artifactBinding',{}).values():assert bind(W/value['path'])==value,value
def main():
 target=R/'validation/qualification/matte-component-independent-qualification.json';assert not target.exists()
 cpu=read(OUT/'candidate-manifest.json');gpu=read(OUT/'gpu-oracle-report.json');visual=read(OUT/'opaque-visual-report.json')
 native=read(AUDIT/'matte-profile-manifest.json');origin_native=read(AUDIT/'matte-profile-manifest.origin.json')
 origin_cpu=read(OUT/'candidate-manifest.origin.json');origin_gpu=read(OUT/'gpu-oracle-report.origin.json')
 assert cpu['profileCount']==96 and cpu['positiveCandidateNormalChecks']==96 and cpu['negativeCheckCount']==105
 assert all(c['passed']for c in cpu['negativeChecks'])
 assert gpu['status']==visual['status']=='passed' and gpu['profileCountCompleted']==60
 assert gpu['scalarOracleComparisons']==16800 and gpu['maximumOracleByteError']<=3
 assert len(native['profiles'])==len(origin_native['profiles'])==96
 for old,new in zip(origin_native['profiles'],native['profiles']):
  assert old['name']==new['name']
  for field in ('stages','rawStages'):
   for stage in ('vertex','fragment'):assert old[field][stage]['sha256']==new[field][stage]['sha256']
 for old,new in zip(origin_cpu['profiles'],cpu['profiles']):
  assert old['name']==new['name']and new['actualNormalAdapterApplied']
  for stage in old['stages']:assert old['stages'][stage]['sha256']==new['stages'][stage]['sha256']
 assert gpu['maximumOracleByteError']==origin_gpu['maximumOracleByteError']
 assert sha(OUT/'shader-probe.so')==sha(OUT/'shader-probe.origin.so')=='2c29f442ff58f5f4c2329c34bbd606a00fb523a85081f6021cdf08859c65f8a9'
 for report in(cpu,gpu,visual):verify(report)
 for row in cpu['profiles']:
  for value in row['stages'].values():assert bind(W/value['path'])==value
 for row in gpu['profiles']:
  assert row['metadataPreserved'] and len(row['cases'])==14 and all(v['alphaByteExact']for v in row['cases'])
 sources={}
 for report in(cpu,gpu,visual,native):sources.update(report['sourceBinding'])
 for path in (OUT/'helpers/tracked_vm.py',OUT/'helpers/vm_elf.py',OUT/'host_egl.py',AUDIT/'helpers/vm_elf.py',Path(__file__).resolve()):
  sources[path.relative_to(W).as_posix()]=sha(path)
 assert all(n.startswith('work/engine-graphics-20261209/')for n in sources),list(sources)
 names=['shader-probe.so','shader-build-report.json','candidate-manifest.json','gpu-oracle-report.json','opaque-visual-report.json',
  'migration-copy-receipt.json','isolated-replay-preparation.json','opaque-curved-before.png','opaque-curved-after.png','matte-curved-before.png','matte-curved-after.png']
 artifacts={name:bind(OUT/name)for name in names}
 artifacts['nativeProfileManifest']=bind(AUDIT/'matte-profile-manifest.json')
 artifacts['nativeProfileOrigin']=bind(AUDIT/'matte-profile-manifest.origin.json')
 artifacts['CPUOrigin']=bind(OUT/'candidate-manifest.origin.json');artifacts['GPUOrigin']=bind(OUT/'gpu-oracle-report.origin.json')
 report={'schema':'rrp-244-matte-component-independent-qualification-v1','status':'passed',
  'createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Exact native matte-family capture, actual compiled ARM64 C++ candidate+normal-adapter extraction/rejection checks, and independent actual host Intel ANGLE shader compile/link/reflection/pixel/visual qualification. Pure component only, not final Game hook or integrated wrapper.',
  'sourceBinding':sources,'artifactBinding':artifacts,
  'nativeFlagQualityProfiles':96,'uniqueNativePairs':60,'actualCPPCandidatesAndNormalAdapterPass':96,'negativeAndBudgetChecks':105,
  'actualHostGLUniqueProfiles':60,'casesPerProfile':14,'scalarCPUOracleComparisons':16800,'maximumOracleByteError':gpu['maximumOracleByteError'],
  'baselineCandidateAlphaByteExact':True,'uniformAndAttributeMetadataPreserved':True,
  'actualGLVersion':gpu['actualGLVersion'],'renderer':gpu['renderer'],'actualES2DriverQualified':False,
  'actualGame':False,'physicalPhoneVerified':False,'appInstallationVerified':False,'androidNativeLoadVerified':False,
  'integratedWrapperQualified':False,'AVDStarted':False,'ownedGPUContextsClosed':True,
  'opaqueVisualCenterRGBA':visual['centerRGBA'],'visuallyInspectedImages':['opaque-curved-before.png','opaque-curved-after.png','matte-curved-before.png','matte-curved-after.png'],
  'isolationDerivation':{'oldMorningModifiedByThisAgent':False,'copiedNativePairsByteIdentical':True,'newCompiledProbeByteIdentical':True,
   'all96ExtractedOriginalAndCandidateStagesByteIdentical':True,'newCPUAndGPUActuallyReplayed':True,
   'activeProjectSourceAndHelpersAllUniqueGraphicsRoot':True,
   'externalPrerequisites':['Existing pinned NDK27d','Python Unicorn/Capstone tool packages','SDK ANGLE DLLs','Published243 baseline native binaries']},
  'checks':['Primary-only wrap and post-sum material/ambient/emissive/shoulder math match independent scalar reference; secondary/tertiary keep plain Lambert.',
   'L2/L3-only, negative secondary, nonunit directions/RGB>1, emissive/all-off and curved/constant normal fields are covered.',
   'Independent numpy inverse-transpose tests nonuniform/mirror/shear matrices; zero-normal stays finite.',
   'Texture/fog/AlphaModulate order and per-vertex-clamped alpha are retained; all baseline/candidate alpha pixels byte-exact.',
   'Each original/candidate uniform name/type/array-size and attribute metadata map matches after actual driver link.',
   'Modified/oversized/NUL/preprocessor/Bones/vertex-color-use/unmatched/repeated profiles and insufficient varying budget preserve unchanged output Candidate.'],
  'limits':['Controlled flags and triangle/constant RGBA mip texture do not prove actual world-model/material frequency. Flat constant normals may remain visually identical.',
   'Actual driver is host Intel ANGLE GLES3; no physical Android/ES2 driver, live Game, Android native loader, final wrapper lifecycle, phone or FPS proof.',
   'ARM64 C++ runs in bounded64MiB Unicorn with named byte-memory/ASCII allocator/static-guard stubs; no native OS/concurrency claim.',
   'Initially excludes semantic vertex-color flag0x10, Bones/skinning and unknown source variants; no universal all-world/vegetation coverage is claimed.',
   'Historical copied origin receipts retain old paths only as derivation evidence; all active shader input, transform, loader and GPU helper project source is bound inside the unique graphics stage.']}
 assert all(sha(W/p)==pin for p,pin in sources.items())
 target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'activeSourceFiles':len(sources),'profiles':60,'scalarChecks':16800}),flush=True)
if __name__=='__main__':main()
