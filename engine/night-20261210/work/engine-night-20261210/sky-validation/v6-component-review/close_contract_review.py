"""Append-only closure of the rejected-LinkProof ownership clarification."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];T=N/'light-transport-v6'

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 pins={}
 def pin(p,h=None):
  b=p.read_bytes();actual=sha(b);assert h is None or actual==h;pins[p.relative_to(W).as_posix()]=actual;return b
 peerpath=R/'peer-review.json';peer=json.loads(pin(peerpath,'3c3511b891278928a9fa683ec0da55e7966722636171218694e546875ae12f97'))
 followpath=T/'followup-contract.json';follow=json.loads(pin(followpath,'f9f0380fdf52323f1ddb2edf8d6fe94e768fbb90f62821902f8bfcf5798d878a'));docpath=T/'FOLLOWUP-CONTRACT.md';doc=pin(docpath,follow['documentSHA256']).decode()
 assert follow['upstreamComponentSHA256']=='6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b'
 assert follow['coreSHA256']=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de'
 assert not follow['frozenSourceOrReportsChanged']and not follow['runtimeChanged']
 for p in(T/'component-proof.json',T/'light_transport_v6.h',T/'README.md',T/'source-policy.json'):
  pin(p,peer['sourceBinding'][p.relative_to(W).as_posix()])
 for phrase in('must clean up any resource','already-owned','does not provide a general post-rejection allocation cleanup handshake','finite cases do not prove arbitrary'):
  assert phrase in doc.replace('\r\n',' ').replace('\n',' ')
 cpu=json.loads(pin(T/'build/run-4c8ef67b748e/report.json','24b49bdc0e4eb353fc7d088f4ddb8819313fc5d4dc73cd67cb2fb1f1c656e34f'));external={}
 def visit(value):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):
    p=Path(value['path'])
    if p.is_absolute()and p.is_relative_to(Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d')):
     raw=p.read_bytes();assert sha(raw)==value['sha256'];external[str(p)]={'absoluteToolchainPath':str(p),'sha256':sha(raw),'bytes':len(raw)}
   for child in value.values():visit(child)
  elif isinstance(value,list):
   for child in value:visit(child)
 visit(cpu);assert len(external)==3
 pin(Path(__file__))
 result={'schema':'rrp-V6-light-component-peer-contract-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-with-explicit-trusted-backend-cleanup-contract','sourceBinding':pins,'upstreamPeerSHA256':'3c3511b891278928a9fa683ec0da55e7966722636171218694e546875ae12f97','componentSHA256':follow['upstreamComponentSHA256'],'ownershipFindingClosedByDocumentation':True,'coreREADMEPolicyAndProofUnchanged':True,'runtimeChanges':False,'externalToolchainArchivesRehashed':list(external.values()),'conclusion':'No blocker for the scoped OFF component. The append-only document makes explicit that backend builds must clean newly allocated unaccepted resources; generic consumer must not retire an unowned/foreign/duplicate raw handle. Actual controlled sinks satisfy that obligation; arbitrary future backend cleanup remains an integration contract.','actualGame':False,'ADBUsed':False,'newGPUExecution':False,'limits':['Closure changes documentation only; it adds no ownership callback, automatic cleanup handshake, Game/native integration or stronger concurrency/GPU guarantee.','The three pinned NDKbuiltins archives are toolchain-only dependencies outside the workspace. They were read and hash-checked without copying or executing them.']}
 p=R/'contract-closure.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(p.read_bytes()),'externalArchives':len(external)}))
if __name__=='__main__':main()
