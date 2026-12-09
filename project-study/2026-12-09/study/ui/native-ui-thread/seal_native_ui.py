"""Verify own read-only study receipts and seal this scope only."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 assert not (OUT/'HANDOFF.json').exists(),'Scope already sealed'
 c=json.loads((OUT/'native-ui-thread-contract.json').read_text('utf8'))
 assert c['verification']['allPassed']and c['verification']['newGetEnvAndThreadWrapperCases']==22 and c['verification']['newSnapshotCases']==14
 for item in c['rawArchiveEvidence']+c['reusedSealedEvidence']+[c['primarySourceIndex']]:
  p=W/item['path'];assert pin(p)==item,(p,'pin drift')
 for name in('jni-thread-finite-v1.json','snapshot-ownership-finite-v1.json'):
  r=json.loads((OUT/name).read_text('utf8'));assert pin(W/r['scriptPin']['path'])==r['scriptPin']
 p=json.loads((OUT/'primary-source-pins.json').read_text('utf8'))
 assert all('responseSHA256'in v for v in p['primaryDocs'])
 for table,values in p['trustedLocalNDKHeader']['tables'].items():
  for function,v in values['selected'].items():
   up=p['primaryAOSPHeader']['tables'][table]['selected'][function]
   assert all(v[k]==up[k]for k in('index','offsetARM64','offsetARM32'))
 for path in OUT.glob('*.py'):compile(path.read_text('utf8'),str(path),'exec')
 guiOrigin=W/'work/project-study-20261209/study/ui/gui-lifecycle/current-lifecycle-bytecode.json'
 j=json.loads(guiOrigin.read_text('utf8'))
 for cn,v in c['javaGUICapturePins'].items():
  for m in v['methods']:
   match=next(a for a in j['classes'][cn]['methods']if a['method']==m['method'])
   assert match['codeWordsSHA256']==m['codeWordsSHA256']
 raw={r['path']for r in c['rawArchiveEvidence']}
 files=[]
 for path in sorted(OUT.iterdir()):
  assert path.is_file(),'No generated build/toolchain directories in sealed scope'
  if path.name=='HANDOFF.json':continue
  row=pin(path);row['snapshotDisposition']='archive-only raw evidence'if row['path']in raw else'public curated evidence or analyzer';files.append(row)
 report={'schema':'rrp-native-ui-thread-sealed-handoff-v1','sealedUTC':datetime.now(timezone.utc).isoformat(),'scope':OUT.relative_to(W).as_posix(),
 'status':'sealed read-only study; product unchanged','entrypoint':pin(OUT/'GUIDE.ru.txt'),'contract':pin(OUT/'native-ui-thread-contract.json'),
 'verification':c['verification'],'claims':len(c['claims']),'files':files,
 'unqualified':c['unqualified'],'productChanges':[],'GameAndroidOrDeviceExecuted':False,
 'notes':['Only this scope was written; sealed UI/bootstrap/lifecycle/resource/installer/update scopes were read without modification.',
 'Large native bodies and annotated raw listings retain exact hashes in the compact contract and are marked archive-only for the parent savepoint.',
 'Primary remote response bodies and complete AOSP header source were streamed/hashed but not copied into this scope.',
 'Existing NDK header and 4 native payloads are read-only source identities; no native library is loaded by the host.']}
 dest=OUT/'HANDOFF.json';dest.write_text(json.dumps(report,indent=2)+'\n','utf8')
 # Re-read the complete file index as a final seal consistency check.
 for row in report['files']:
  assert pin(W/row['path'])=={k:row[k]for k in('path','bytes','sha256')}
 print(json.dumps({'handoff':pin(dest),'contract':report['contract'],'files':len(files),'archiveOnly':sum('archive-only'in r['snapshotDisposition']for r in files),'passed':True}))
if __name__=='__main__':main()
