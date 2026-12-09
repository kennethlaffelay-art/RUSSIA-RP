"""Compile/extract scopedV3 and prove all28 primary skin bytes equal V2."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'primary-v3';out.mkdir(exist_ok=False);prior=json.loads((R/'candidate-v2/probe-build-report.json').read_bytes());args=[a.replace(str(R/'candidate-v2/normal_adapter.cpp'),str(R/'candidate-v3/normal_adapter.cpp')).replace('-I'+str(R/'candidate-v2'),'-I'+str(R/'candidate-v3'))for a in prior['compileArguments']];lib=out/'car-probe.so';args[-1]=str(lib);r=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode()
 pins=dict(prior['sourceSHA256']);pins[(R/'candidate-v3/normal_adapter.cpp').relative_to(W).as_posix()]=sha((R/'candidate-v3/normal_adapter.cpp').read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes());build={**prior,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args,'sourceSHA256':pins};(out/'probe-build-report.json').write_text(json.dumps(build,indent=2)+'\n')
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';s=importlib.util.spec_from_file_location('rrp_scopedv3_primary_vm',helper);vm=importlib.util.module_from_spec(s);s.loader.exec_module(vm);vm.OUT=out;runner=vm.VM();assert runner.call('SkinCount')==28;v2=json.loads((R/'candidate-v2-extraction.json').read_bytes());rows=[]
 for i in range(28):
  assert runner.call('SkinBuild',i)==3;stages={}
  for j,label in enumerate(('native.vertex','native.fragment','candidate.vertex','candidate.fragment')):
   b=runner.cstring(runner.call('SkinSource',j));assert sha(b)==v2['profiles'][i]['stages'][label]['sha256'];stages[label]={'bytes':len(b),'sha256':sha(b)}
  rows.append({'profile':i,'allFourStagesByteExactToQualifiedV2':True,'stages':stages})
 report={'schema':'rrp-scopedV3-primary28-byte-equivalence-v1','passed':True,'profiles':rows,'candidateV3SourceSHA256':sha((R/'candidate-v3/normal_adapter.cpp').read_bytes()),'qualifiedV2ManifestSHA256':sha((R/'candidate-v2-extraction.json').read_bytes()),'V3BuildReportSHA256':sha((out/'probe-build-report.json').read_bytes()),'verifierSHA256':sha(Path(__file__).read_bytes()),'GPUReexecuted':False,'qualificationTransfer':'Exactbyteequality, not a new driver run. V2hostGPUoracle remains valid for these identical28shaderpairs.','runtimeChanged':False};p=R/'v3-primary28-equivalence.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'profiles':len(rows),'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
