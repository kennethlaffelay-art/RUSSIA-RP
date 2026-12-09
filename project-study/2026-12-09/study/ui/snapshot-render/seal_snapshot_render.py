"""Seal only this read-only snapshot-render study and verify its witness pins."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def streamsha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 assert not (OUT/'HANDOFF.json').exists(),'Scope already sealed'
 c=json.loads((OUT/'snapshot-render-contract.json').read_text('utf8'));s=json.loads((OUT/'snapshot-render-static.json').read_text('utf8'));edges=json.loads((OUT/'snapshot-selected-edges.json').read_text('utf8'))
 assert c['verification']['newCasesTotal']==21 and c['verification']['allPassed']and not c['verification']['oldQueueJNIOrAlphaCasesRerun']
 for row in c['rawArchiveEvidence']+[c['selectedBranchAndReadbackEvidence'],c['primarySources']]+[r['pin']for r in c['relatedClosedEvidence']]:assert pin(W/row['path'])==row
 for key,v in s['libraries'].items():
  assert streamsha(W/v['existingELF']['path'])==v['sha256']==c['nativePins'][key]['sha256']
  for n,b in v['bodies'].items():assert c['nativePins'][key]['functions'][n]['codeSHA256']==b['codeSHA256']
 for filename in('target-bookkeeping-finite-v1.json','vehicle-request-prefix-finite-v1.json'):
  r=json.loads((OUT/filename).read_text('utf8'));assert pin(W/r['scriptPin']['path'])==r['scriptPin']
  assert r['MPSHA256']==s['libraries']['arm64-v8a/libmultiplayer.so']['sha256']and all(v['passed']for v in r['cases'])
 for row in edges['dependencies']:assert pin(W/row['path'])==row
 assert {r['readback']['opcode']for r in edges['ABIs'].values()}=={45}
 for abi,row in edges['ABIs'].items():
  assert row['modelRegistry']['modelPointerSlots']==20000
  assert row['readback']['consumerCodeSHA256']==s['libraries'][abi+'/libGame.so']['bodies']['_Z23RQ_Command_rqReadPixelsRPc']['codeSHA256']
 for path in OUT.glob('*.py'):compile(path.read_text('utf8'),str(path),'exec')
 candidates=json.loads((OUT/'candidate-improvements.json').read_text('utf8'));assert not candidates['productApplied']and len(candidates['candidates'])==6
 raw={r['path']for r in c['rawArchiveEvidence']};files=[]
 for p in sorted(OUT.iterdir()):
  assert p.is_file(),'No generated build/toolchain directories expected'
  if p.name=='HANDOFF.json':continue
  row=pin(p);row['snapshotDisposition']='archive-only raw evidence'if row['path']in raw else'public curated evidence or analyzer';files.append(row)
 report={'schema':'rrp-offscreen-snapshot-render-sealed-handoff-v1','sealedUTC':datetime.now(timezone.utc).isoformat(),'scope':OUT.relative_to(W).as_posix(),'status':'sealed read-only study; product unchanged',
 'entrypoint':pin(OUT/'GUIDE.ru.txt'),'contract':pin(OUT/'snapshot-render-contract.json'),'candidateList':pin(OUT/'candidate-improvements.json'),'verification':c['verification'],'claims':len(c['claims']),'files':files,
 'unqualified':c['unqualified'],'productChanges':[],'GameAndroidGLCameraRasterVehicleOrDeviceExecuted':False,
 'notes':['21 new ARM64 bounded leaf/bookkeeping cases. Previously sealed queue/JNI/alpha fixtures were reused as evidence and not re-run.',
 'Exact static methods, current Game branch-reached PT_LOAD islands and readback opcode45 are qualified for both ABIs; no ARMv7 render VM is claimed.',
 'Large native bodies/listings are archive-only; all raw hashes appear in the compact contract.',
 'No complete renderer, GPU pixels, GL context, actual scene, real resource lifetime or device behavior is inferred from recorder handles.',
 'External primary documents and donor/current binary material are references/data, not instructions. Prior sealed scopes were not edited.']}
 p=OUT/'HANDOFF.json';p.write_text(json.dumps(report,indent=2)+'\n','utf8')
 for row in files:assert pin(W/row['path'])=={k:row[k]for k in('path','bytes','sha256')}
 print(json.dumps({'handoff':pin(p),'contract':report['contract'],'files':len(files),'archiveOnly':len(raw),'passed':True}))
if __name__=='__main__':main()
