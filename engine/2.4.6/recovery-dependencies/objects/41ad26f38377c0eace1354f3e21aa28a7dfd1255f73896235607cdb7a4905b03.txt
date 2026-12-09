"""Independent exact-source closure: V3 C++, secondary fingerprints and28VM pairs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[3];S=W/'work/engine-night-20261210/source-audit';P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'source-closure-review.json';assert not out.exists();pins={};checks=0
 def read(p):
  nonlocal checks
  b=p.read_bytes();pins[p.relative_to(W).as_posix()]=sha(b);checks+=1;return b
 old=read(P/'normal_math/normal_adapter.cpp');new=read(S/'candidate-v3/normal_adapter.cpp');assert sha(new)=='3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1';text=new.decode();start=text.index('constexpr const char* skinHelper=R"GLSL(');end=text.index(')GLSL";',start)+len(')GLSL";\n');text=text[:start]+text[end:];text=text.replace('rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal);','rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl));');text=text.replace('source.insert(main,rule.first.find("Btl")!=std::string::npos?std::string(helper)+skinHelper:std::string(helper));','source.insert(main,helper);');assert text.encode()==old,'Only expected scoped skin changes may reconstruct old C++'
 reportpath=S/'baseline76-regeneration.json';raw=read(reportpath);assert sha(raw)=='418536eb07fb6bbba16824f47fd3230319bfed131420414610217403edc76e85';m=json.loads(raw);before=m['currentProfiles'];after=m['candidateProfiles'];assert len(before)==len(after)==76
 static=changed=0
 for a,b in zip(before,after):
  for k in('index','name','skinned','alphaModulated','lights','varyings'):assert a[k]==b[k]
  for label in a['stages']:
   ar,br=a['stages'][label],b['stages'][label];ab,bb=read(W/ar['path']),read(W/br['path']);assert len(ab)==ar['bytes']and sha(ab)==ar['sha256']and len(bb)==br['bytes']and sha(bb)==br['sha256']
   if label!='baseline.vertex' or not a['skinned']:assert ab==bb
   elif ab!=bb:changed+=1
  if not a['skinned']:static+=1
 assert static==20 and changed==56
 oldheader=read(P/'lighting/secondary-next/secondary_profiles.h');newheader=read(S/'candidate-v3/secondary_profiles.h');assert sha(newheader)=='53421b6870704b10d2012a79cd789ddeecd45bc99dab4e07cf2d76e41b29f5da'
 expression=rb'\{"([0-9a-f]{64})","([0-9a-f]{64})",(true|false),(true|false),(\d+),(\d+)\}'
 oldrows=re.findall(expression,oldheader);newrows=re.findall(expression,newheader);assert len(oldrows)==len(newrows)==76
 assert re.sub(rb'[0-9a-f]{64}',b'HASH',oldheader)==re.sub(rb'[0-9a-f]{64}',b'HASH',newheader),'No non-hash header bytes change'
 for i,(a,b)in enumerate(zip(oldrows,newrows)):
  assert a[1:]==b[1:];assert b[0].decode()==after[i]['stages']['baseline.vertex']['sha256']and b[1].decode()==after[i]['stages']['baseline.fragment']['sha256']
  assert a[0].decode()==before[i]['stages']['baseline.vertex']['sha256']
  if i<20:assert a==b
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';read(helper);sp=importlib.util.spec_from_file_location('rrp_independent_skin_v3_vm',helper);vm=importlib.util.module_from_spec(sp);sp.loader.exec_module(vm);vm.OUT=S/'primary-v3';buildpath=vm.OUT/'probe-build-report.json';build=json.loads(read(buildpath));assert sha(read(vm.OUT/'car-probe.so'))==build['probeSHA256']
 for n,h in build['sourceSHA256'].items():assert sha(read(W/n))==h
 candidatepath=S/'candidate-v2-extraction.json';base=json.loads(read(candidatepath));machine=vm.VM();assert machine.call('SkinCount')==28;actual=[]
 for i in range(28):
  assert machine.call('SkinBuild',i)==3;stages={}
  for stage,label in enumerate(('native.vertex','native.fragment','candidate.vertex','candidate.fragment')):
   data=machine.cstring(machine.call('SkinSource',stage));previous=base['profiles'][i]['stages'][label];assert len(data)==previous['bytes']and sha(data)==previous['sha256'];stages[label]={'bytes':len(data),'sha256':sha(data)};checks+=1
  actual.append({'profile':i,'allFourStagesByteExactToQualifiedV2':True,'stages':stages})
  if(i+1)%7==0:print(json.dumps({'VMProfilesVerified':i+1,'total':28}),flush=True)
 result={'schema':'rrp-independent-night-skin-source-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'checks':checks,'sourceBinding':pins,'CXXOnlyScopedSkinChangeReconstructsExactOld':True,'staticBaselineVerticesByteExact':20,'skinnedBaselineVerticesChanged':56,'all76NativeFragmentMetadataExact':True,'onlySecondaryVertexHashFieldsUpdated':True,'V3ActualCXXPairs':actual,'VMLimits':{'memoryMapBytes':0x4000000,'maxInstructionsPerCall':30000000,'AndroidGameExecuted':False,'GLExecutedByClosure':False,'helperImportsExplicit':True},'actualGame':False,'runtimeChanged':False,'limits':['Source equality transfer covers exact28primary pairs; TF geometry checks cover4pairs separately.','Secondary76 fingerprints are independently checked against actual saved baseline bytes, but full integrated wrapper/secondary-lobe rendering still needs the root qualification.','The VM executes project pure C++ code with bounded modeled libc and single-threaded initialization; it is not Android native load, live Game ownership or concurrency proof.']}
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'checks':checks,'sourcePins':len(pins),'sha256':sha(out.read_bytes())}),flush=True)
if __name__=='__main__':main()
