"""Read-only bounded source rebind of historical native caller proof to final stats-only edit."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 audit=R/'research/material-activation-audit';proof=json.loads((audit/'activation-proof.json').read_text('utf8'));assert sha(audit/'activation-proof.json')=='e370ba3747c0dd0d6f627517844f03d80a8dd45dc040e5ff978fc0d54fbcc974'
 old=W/'work/engine-late-20261208/materials/material_bridge.cpp';current=R/'materials/material_bridge.cpp';assert sha(old)=='94bc2de4e1e0b197feb2f56d4903e68ba14870e75bfa7d7e94c4b60374e63ce7'
 assert sha(current)=='11e142d02581ab75f95f92ee7f85b504d3b9f618cb718a21b46b801a6822ddb9'
 a=old.read_bytes();b=current.read_bytes();start=b'std::string statsJSON() {';assert a.count(start)==b.count(start)==1
 assert a.split(start)[0]==b.split(start)[0],'Any prefix/installer/caller change requires new review'
 added=(b'const auto successful=successfulMaterialLinks();',b'graphicsVersion',b'successfulPrelitLinks',b'successfulSecondaryLinks')
 removed=[];kept=[]
 for line in b.splitlines(keepends=True):
  if any(k in line for k in added):removed.append(line)
  else:kept.append(line)
 assert len(removed)==4 and b''.join(kept)==a,'Change is not exactly the four reviewed stats-only lines'
 origin=OUT/'origin';origin.mkdir(exist_ok=True)
 for name,p in(('material_bridge.94bc.cpp',old),('verify_native_abi.d853.py',W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py')):
  target=origin/name;assert not target.exists();shutil.copyfile(p,target);assert sha(target)==sha(p)
 aliases={'work/engine-graphics-20261209/materials/material_bridge.cpp':origin/'material_bridge.94bc.cpp','work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py':origin/'verify_native_abi.d853.py'}
 for item in proof['sourceBinding']:assert sha(aliases.get(item['path'],W/item['path']))==item['sha256']
 assert len(proof['cases'])==32 and all(c['passed']for c in proof['cases'])
 report={'schema':'rrp-material-activation-final-stats-rebind-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Historical32case native caller proof rebind to current source by exact whole-file subtraction of four statsJSON-only lines; no VM/GL/installer rerun.','oldBridge':bind(origin/'material_bridge.94bc.cpp'),'currentBridge':bind(current),'prefixBeforeStatsByteExact':True,'entireFileExactAfterRemovingFourStatsLines':True,'removedStatsLines':[x.decode().rstrip()for x in removed],'historicalSourceAliases':{k:bind(v)for k,v in aliases.items()},'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),current,origin/'material_bridge.94bc.cpp',origin/'verify_native_abi.d853.py',audit/'probe_activation.py')},'artifactBinding':{'historicalNativeProof':bind(audit/'activation-proof.json'),'producerHandoff':bind(audit/'handoff.json'),'historicalPeerReview':bind(R/'validation/reviews/material-activation-peer-review.json')},'actualVMRerun':False,'actualGLDriver':False,'actualGame':False,'productionHooksInstalled':False,'limits':['The historical proof is retained unchanged with its original source metadata. Exact-byte local origin copies resolve that metadata explicitly.','Only the current stats getter adds a successful-link snapshot, graphicsVersion and four counters; caller/install/forward/body/GOT logic remains byte-identical in source.','NativeGame bytes, typed shader API source arguments and LR evidence were exercised historically; current compiled C++installer/guard and real Android loader/CAS/cache warmup are not executed here.','Origin helper copies preserve exact reviewed bytes; this receipt does not claim a portable standalone VM replay runner.']}
 target=OUT/'final-stats-rebind.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(bind(target)))
if __name__=='__main__':main()
