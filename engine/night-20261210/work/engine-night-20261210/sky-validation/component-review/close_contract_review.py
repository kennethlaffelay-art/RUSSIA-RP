"""Append-only closure of the peer review's explicit caller-contract findings."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[3];S=W/'work/engine-night-20261210/light-transport'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 review=R/'critical-review.json';assert sha(review.read_bytes())=='450e364bbb45c8e146a0a872aeda5e265efc2eee5b806979354d02a5c01ca278';d=json.loads(review.read_bytes());proof=S/'component-proof.json';assert sha(proof.read_bytes())=='a19b831d53485925c4f2c6a07794f13bf9d4242645813d76452199a3e3937778'
 doc=S/'FOLLOWUP-CONTRACT.md';receipt=S/'followup-contract.json';assert sha(doc.read_bytes())=='ab29336a47224c359735e72446e970a7b97d5f221b4439c06cd8f31ca1246672'and sha(receipt.read_bytes())=='2ab7107b78c37eb41744d639a1a4660c521586b06622d31586e6c6ba5daca738';c=json.loads(receipt.read_bytes());assert c['componentProofSHA256']==sha(proof.read_bytes())and c['document']['sha256']==sha(doc.read_bytes())and not c['runtimeChanged']and not c['testsRerun']
 for n,h in d['sourceBinding'].items():assert sha((W/n).read_bytes())==h
 report={'schema':'rrp-independent-owned-transport-contract-review-closure-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-with-explicit-trusted-caller-contracts','review':bind(review),'componentProof':bind(proof),'clarification':bind(doc),'clarificationReceipt':bind(receipt),'findingsClosedByDocumentation':['deferred-retry','lifetime-after-ack','queue-ingress'],'coreOrTestsChanged':False,'newTestsExecuted':False,'nativeQueueCompatibilityProven':False,'actualGame':False,'runtimeEnabled':False,'detachmentMemoryLifetimeQualified':False,'limits':['Source/evidence pass is conditional on the explicit SPSC/callback/thread-lifetime contracts; it is not permission to free objects after a consumer flag alone.','No live Game/native RQ/physical-phone integration is enabled or qualified.']}
 p=R/'contract-closure.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'sha256':sha(p.read_bytes())}))
if __name__=='__main__':main()
