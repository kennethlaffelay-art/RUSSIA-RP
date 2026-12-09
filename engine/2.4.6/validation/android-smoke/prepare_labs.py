"""Derive246-only tiny LAB sources; published245 and244 sources stay frozen."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];W=ROOT.parents[1]
ORIGIN=W/'work/engine-perf-20261209/validation/android-smoke'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 rows=[]
 for name in('ShadowBridge.java','SmokeInstrumentation.java','lab_common.py','build_labs.py','run_labs.py','test_guards.py'):
  p=ORIGIN/name;raw=p.read_bytes();s=raw.decode();s=s.replace('graphics245','graphics246').replace('Graphics245','Graphics246').replace('LAB245','LAB246').replace('LAB245','LAB246').replace('2.4.5','2.4.6').replace('exact245','exact246')
  if name=='lab_common.py':
   s=s.replace("PORT=5038;SERIAL='emulator-5580'","PORT=5062;SERIAL='emulator-5610'")
   anchor='def run(args,log=None,timeout=90,check=True):';at=s.index(anchor);end=s.index('\ndef adb(',at)
   helper='''import importlib.util
QA_HELPER=WS/'work/engine-night-20261210/android-lab/lab_common.py'
assert sha(QA_HELPER)=='26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f'
_spec=importlib.util.spec_from_file_location('rrp246_private_QA',QA_HELPER)
_qa=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_qa)
def run(args,log=None,timeout=90,check=True):return _qa.run(args,log=log,timeout=timeout,check=check)
'''
   s=s[:at]+helper+s[end:]
  target=OUT/name;assert not target.exists();target.write_bytes(s.encode());rows.append({'origin':p.relative_to(W).as_posix(),'originSHA256':sha(raw),'target':target.relative_to(W).as_posix(),'targetSHA256':sha(target.read_bytes())})
 report={'schema':'rrp246-isolated-LAB-source-derivation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'files':rows,'newPackagePrefix':'com.russiarp.graphics246qa.q01a2324a.','privateLABKeyProfileSeparate':True,'productionSigningKeyUsed':False,'publicAPIRequested':[2],'ES3RequestedOrQualified':False,'oldStagesModified':False,'QADevice':'task-ownedRussiaEngineEvening20261208/emulator-5610/privateADB5062','sourceSHA256':sha(Path(__file__).read_bytes())}
 p=OUT/'source-derivation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'sources':len(rows),'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
