"""Seal read-only study artefacts and public evidence references; no live access."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def main():
 e=json.loads((R/'local-evidence.json').read_text('utf8'))
 assert e['sourcePinCount']==195 and e['all195SourcePinsVerified']
 assert len(e['AMXNames']['publics'])==934 and len(e['AMXNames']['natives'])==388
 assert sum(n.startswith('pc_cmd_')for n in e['AMXNames']['publics'])==545
 assert e['AMXNames']['stackHeapReservationBytes']==240000
 assert e['AMXNames']['declaredImageBytes']+e['AMXNames']['trailingDebugBytes']==e['configuredAMX']['bytes']
 facts=json.loads((R/'facts.json').read_text('utf8'));refs=json.loads((R/'SOURCES.json').read_text('utf8'))
 assert len({x['id']for x in facts['facts']})==len(facts['facts'])
 assert len({x['id']for x in refs['sources']})==len(refs['sources'])
 files=[p for p in sorted(R.iterdir())if p.is_file()and p.name!='STUDY-MANIFEST.json']
 inputs=[W/'work/engine-morning-20261209/study/integration/server-observation-64mb.json',
 W/'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json',
 W/'work/resource-import-20261207/shop-restore/purchase-review/final-global-dialog-flow-proof.json',
 W/'work/resource-import-20261207/shop-restore/purchase-review/purchase-review-status-register.json',
 W/'work/full-donor-20261207/publication/release/2.2.1/deployment.json',
 W/'work/miniapp-connect-20261208/execution-status.json']
 out={'schema':'rrp-server-study-seal-v1','status':'read_only_study_complete','createdUTC':datetime.now(timezone.utc).isoformat(),
 'canonicalDirectory':R.relative_to(W).as_posix(),'facts':len(facts['facts']),'primarySources':len(refs['sources']),
 'files':[pin(p)for p in files],'publicEvidenceInputs':[pin(p)for p in inputs],
 'configuredSourceSHA256':e['configuredSource']['sha256'],'configuredAMX_SHA256':e['configuredAMX']['sha256'],
 'runningProcessMemoryVerified':False,'productionCodeChanged':False,'remoteWrites':0,'databaseQueries':0,
 'secretValuesCollected':False,'existingArchiveReportsRebound':False,
 'limits':facts['unverified'],'noGameOrAMXExecuted':True}
 target=R/'STUDY-MANIFEST.json';assert not target.exists()
 target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'files':len(files),'facts':len(facts['facts']),'primarySources':len(refs['sources']),'manifestSHA256':sha(target)}))
if __name__=='__main__':main()
