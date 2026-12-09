"""Execute all76 newfingerprints, overlayequivalence and pure reject gates."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2];G=W/'work/engine-graphics-20261209/research/headlight-feasibility'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';s=importlib.util.spec_from_file_location('rrp_scopedv3_overlay_vm',helper);vm=importlib.util.module_from_spec(s);s.loader.exec_module(vm);vm.OUT=R/'overlay-v3'
 class GateVM(vm.VM):
  def hook(self,uc,pc,size,user):
   if self.imports.get(pc)=='memcmp':
    n=uc.reg_read(vm.UC_ARM64_REG_X2)
    if n>65536:
     assert n==65537,'Only the explicit oversized-string sentinel compare is extended by one byte'
     a,b=[uc.reg_read(r)for r in(vm.UC_ARM64_REG_X0,vm.UC_ARM64_REG_X1)];assert 0x2000000<=a<0x3400000-n and 0x2000000<=b<0x3400000-n
     x,y=bytes(uc.mem_read(a,n)),bytes(uc.mem_read(b,n));self.ret((int(x>y)-int(x<y))&0xffffffff);return
   return super().hook(uc,pc,size,user)
 runner=GateVM();assert runner.call('CrossCount')==76;baseline=json.loads((R/'baseline76-regeneration.json').read_bytes());prior=json.loads((G/'secondary-manifest.json').read_bytes());dest=R/'overlay-v3-extracted';dest.mkdir(exist_ok=True);rows=[];rejects=[]
 for i in range(76):
  assert runner.call('CrossSelect',i)==3 and runner.call('CrossOverlay')==1;stages={}
  for j,label in enumerate(('candidate.vertex','candidate.fragment')):
   b=runner.cstring(runner.call('CrossOverlaySource',j));expected=baseline['candidateProfiles'][i]['stages']['baseline.vertex']['sha256']if j==0 else prior['profiles'][i]['stages']['candidate.fragment']['sha256'];assert sha(b)==expected,(i,label);p=dest/(str(i)+'-'+label+'.glsl');assert not p.exists()or p.read_bytes()==b;p.write_bytes(b);stages[label]={'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
  if i in(0,20,75):
   for mode in range(6):
    assert runner.call('CrossReject',mode)==2,(i,mode);reason=runner.cstring(runner.call('CrossRejectReason')).decode();rejects.append({'profile':i,'mode':mode,'ready':False,'sentinelPreserved':True,'reason':reason})
  rows.append({'profile':i,'newFingerprintAccepted':True,'overlayVertexEqualNewBaseline':True,'overlayFragmentByteExactToPublished244':True,'stages':stages})
 gates=[]
 for mode in range(9):
  actual=runner.call('NormalGate',mode);assert actual==(5 if mode in(7,8)else 6),(mode,actual);gates.append({'mode':mode,'applied':mode in(7,8),'unchangedOnReject':mode not in(7,8),'fragmentAndVaryingSentinelPreserved':True})
 report={'schema':'rrp-scopedV3-overlay76-equivalence-and-rejection-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'profiles':rows,'overlayFragmentByteExactCount':76,'newFingerprintAcceptedCount':76,'rejectTests':rejects,'normalAdapterGateTests':gates,'inputBuildReportSHA256':sha((R/'overlay-v3/probe-build-report.json').read_bytes()),'historicalOverlayManifestSHA256':sha((G/'secondary-manifest.json').read_bytes()),'verifierSHA256':sha(Path(__file__).read_bytes()),'runtimeChanged':False,'GLExecuted':False,'limits':['FinitepureC++ARM64VM, not liveGame/GLwrapper or concurrentnativequeues.','Historicalfragmentformulaexactness is not a newGPUrun, and correctedskin normals intentionallychange inputs to thatsamefragmentmath.']};p=R/'overlay76-equivalence.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'accepted':76,'FSexact':76,'rejects':len(rejects),'normalGates':len(gates)}))
if __name__=='__main__':main()
