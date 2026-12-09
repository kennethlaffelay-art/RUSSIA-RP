"""Extract exact C++ before/after stages in64MiB; never creates a GL context."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 path=ROOT/'lighting/car-next/pure_vm.py';spec=importlib.util.spec_from_file_location('rrp_car_preview_vm',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 # Only artifact lookup moves to this new preview folder. The bounded VM and
 # libc/guard stubs remain the separately pinned, unchanged pure_vm implementation.
 module.OUT=OUT;vm=module.VM();bits=vm.call('PreviewSelection');queries=vm.call('PreviewCapQueries');assert bits==6 and queries==0
 originals=ROOT/'research/car-feasibility/rewritten';owned=ROOT/'lighting/car-next/extracted';rows={}
 for i,label in enumerate(('before.vertex','before.fragment','after.vertex','after.fragment')):
  raw=vm.cstring(vm.call('PreviewSource',i));assert 100<len(raw)<65536
  stage=label.split('.')[1];expected=originals/('actual-0100e022-mpq0-gq3.'+stage+'.glsl')if i<2 else owned/('profile-19-normal.'+stage+'.glsl')
  assert raw==expected.read_bytes(),('Source differs from frozen captured/candidate stages',label)
  target=OUT/(label+'.glsl');target.write_bytes(raw);rows[label]={'file':target.name,'bytes':len(raw),'sha256':sha(raw),'equalToFrozenSource':expected.relative_to(WS).as_posix(),'frozenSourceSHA256':sha(expected.read_bytes())}
 report={'schema':'rrp-authored-car-preview-exact-shader-extraction-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'profile':'0x0100e022 Gamequality3 static3directional Out_Refl clearbit6 nofog','before243ActualCandidateReady':False,'beforeUsesExactCapturedNative':True,'afterCarCandidateReady':True,'normalAdapterApplied':True,'baselineGradientCapabilityQueries':queries,'selectionBits':bits,'probeBuildReportSHA256':sha((OUT/'probe-build-report.json').read_bytes()),'probeSHA256':sha((OUT/'car-probe.so').read_bytes()),'extractorSHA256':sha(Path(__file__).read_bytes()),'underlyingPureVM_SHA256':sha(path.read_bytes()),'ELFLoaderSHA256':sha(module.LOADER.read_bytes()),'boundedVMMapBytes':0x4000000,'allocatorHighWaterBytes':vm.heap-0x2000000,'allocatorCalls':vm.allocations,'importCalls':vm.importCalls,'stages':rows,'manualShaderTranslation':False,'driverOrAndroidExecuted':False,'limits':['The exact243 pure selection expression and its actual functions are executed; whole native GLlink wrapper/driver/context is not executed by this CPU extraction.','The derivative query boundary is never reached for this Out_Refl input, so it cannot change the baseline fallback decision.','Allocator/memory/ASCII and single-thread static-init mutex/gettid boundaries are finite stubs; no concurrency or OS claim.']}
 p=OUT/'shader-extraction.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'selectionBits':bits,'baselineReady':False,'afterReady':True,'normal':True,'allocatorHighWaterBytes':report['allocatorHighWaterBytes'],'sha256':sha(p.read_bytes())}))
if __name__=='__main__':main()
