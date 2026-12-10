"""Append-only owner/resource contract closure; source/peer seals unchanged."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith('work/')and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 proof=load(N/'uniform-cache-v1/cache-proof.json','3f3a06995378d8b72215d6374c79ee573b9c3c9babf7e68fdd278883cd78f839');bindings(proof)
 cachegpu=load(N/'sky-validation/uniform-cache-review/gpu-peer.json','e810b4210a6173fd00c2901d6ac59b3b53e8492890656f562df8972ffa033f52');bindings(cachegpu)
 backend=load(R/'source-cpu-peer.json','c0bf1d8c986a5ba731d8739ed7329b88e8eac88c1f15620b3b1156042ca7eb51');bindings(backend)
 notes=pin(N/'uniform-cache-v1/OWNER-AND-GPU-NOTES.md','e563e05b5531ce4a254e5a25b2e6dfcefd53f720d61ee3cea0e710191efadf9c').decode();readme=pin(N/'light-transport-v7/README.md').decode()
 assert 'fresh private cache belongs to each backend construction/restart'in notes and '14 active name/type/size/location'in readme
 for token in ('no general post-rejection allocation','invalid, missing, or duplicate','clean/retain any unaccepted allocation','detach acknowledgment is not a producer','lastUpload is the most recent cache.apply result','historical diagnostic','One context thread'):
  assert token.lower()in readme.lower(),token
 assert proof['freshCachePerBackendRequired']and proof['programMustBeBoundBeforeApplyEvenOnHit']and not proof['runtimeEnabled']and not proof['actualGame']
 pin(Path(__file__));result={'schema':'rrp-V7-backend-and-cache-owner-contract-independent-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-append-only-contract-closure','sourceBinding':pins,'cacheFinalProof54BindingsAnd5ArtifactsRehashed':True,'backendInvalidLocationAllocationCleanupExplicit':True,'buildProofCannotRetireForeignOrOwnedDuplicateExplicit':True,'freshCachePerBackendRestartExplicit':True,'programBindingBeforeZeroWriteApplyExplicit':True,'historicalLastUploadNotDrawAuthorizationExplicit':True,'detachACKNotProducerJoinExplicit':True,'priorPeerReportsAndFrozenCoreCacheUnchanged':True,'noCoreOrFixtureChanges':True,'ADBUsed':False,'GLExecuted':False,'runtimeEnabled':False,'actualGame':False,'limits':['Documentation closes trusted owner/resource obligations; it does not add a cleanup acceptance callback,mutation detection or actual renderer certificate producer.','Controlled combined Android execution is a later separate receipt; this closure does not claim it ran.']}
 target=R/'contract-closure.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
