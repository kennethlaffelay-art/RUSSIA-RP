"""Run actual proposed C++ adapter over all28 known current skin candidates."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';s=importlib.util.spec_from_file_location('rrp_candidate_skin_audit_vm',helper);vm=importlib.util.module_from_spec(s);s.loader.exec_module(vm);vm.OUT=R/'candidate';runner=vm.VM();count=runner.call('SkinCount');assert count==28
 baseline=json.loads((R/'current-extraction.json').read_bytes());out=R/'proposed';out.mkdir(exist_ok=False);rows=[]
 for index in range(count):
  assert runner.call('SkinBuild',index)==3;stages={}
  for stage,label in enumerate(('native.vertex','native.fragment','candidate.vertex','candidate.fragment')):
   b=runner.cstring(runner.call('SkinSource',stage));assert 0<len(b)<65536
   if label!='candidate.vertex':assert sha(b)==baseline['profiles'][index]['stages'][label]['sha256']
   p=out/(str(index)+'-'+label+'.glsl');p.write_bytes(b);stages[label]={'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
  assert b'rrpN_SkinTransform(mat3(ObjMatrix),mat3(Btl),Normal)'in(out/(str(index)+'-candidate.vertex.glsl')).read_bytes()
  rows.append({'index':index,'accepted':True,'normalAdapterApplied':True,'fragmentByteExactToCurrent':True,'stages':stages})
 result={'schema':'rrp-proposed-skin-normal-source-extraction-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'profiles':rows,'pureCXXBuild':{'path':(R/'candidate/probe-build-report.json').relative_to(W).as_posix(),'sha256':sha((R/'candidate/probe-build-report.json').read_bytes())},'VMSource':{'path':helper.relative_to(W).as_posix(),'sha256':sha(helper.read_bytes())},'VMMapBytes':0x4000000,'allocatorCalls':runner.allocations,'allocatorHighWaterBytes':runner.heap-0x2000000,'runtimeChanged':False,'GameExecuted':False,'GLExecuted':False,'limits':['Single-threaded pure C++ methods run in bounded ARM64 emulation, before secondary fingerprint overlay.','Only candidate vertex normal code changes; native pairs and final fragment bytes remain exact.']};p=R/'candidate-extraction.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'profiles':count,'reportSHA256':sha(p.read_bytes()),'heapBytes':result['allocatorHighWaterBytes']}))
if __name__=='__main__':main()
