"""Materialize V2 actual pure C++ outputs, preserving V1 observations."""
from pathlib import Path
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';s=importlib.util.spec_from_file_location('rrp_candidate_v2_skin_vm',helper);vm=importlib.util.module_from_spec(s);s.loader.exec_module(vm);vm.OUT=R/'candidate-v2';runner=vm.VM();count=runner.call('SkinCount');assert count==28;base=json.loads((R/'current-extraction.json').read_bytes());out=R/'proposed-v2';out.mkdir(exist_ok=False);rows=[]
 for i in range(count):
  assert runner.call('SkinBuild',i)==3;stages={}
  for stage,label in enumerate(('native.vertex','native.fragment','candidate.vertex','candidate.fragment')):
   b=runner.cstring(runner.call('SkinSource',stage));assert 0<len(b)<65536
   if label!='candidate.vertex':assert sha(b)==base['profiles'][i]['stages'][label]['sha256']
   p=out/(str(i)+'-'+label+'.glsl');p.write_bytes(b);stages[label]={'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
  rows.append({'index':i,'accepted':True,'normalAdapterApplied':True,'fragmentByteExactToCurrent':True,'stages':stages})
 report={'schema':'rrp-proposed-v2-skin-normal-source-extraction-v1','profiles':rows,'pureCXXBuild':{'path':(R/'candidate-v2/probe-build-report.json').relative_to(W).as_posix(),'sha256':sha((R/'candidate-v2/probe-build-report.json').read_bytes())},'VMSource':{'path':helper.relative_to(W).as_posix(),'sha256':sha(helper.read_bytes())},'VMMapBytes':0x4000000,'runtimeChanged':False,'GameExecuted':False,'GLExecuted':False};p=R/'candidate-v2-extraction.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'profiles':count,'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
