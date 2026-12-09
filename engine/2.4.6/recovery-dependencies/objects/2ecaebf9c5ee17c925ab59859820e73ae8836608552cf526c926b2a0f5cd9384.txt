"""Derive new245-only LAB sources; Graph244 sources remain immutable."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
ORIGIN=WS/'work/engine-graphics-20261209/validation/android-smoke'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 rows=[]
 for name in('ShadowBridge.java','SmokeInstrumentation.java','lab_common.py','build_labs.py','run_labs.py','test_guards.py'):
  p=ORIGIN/name;raw=p.read_bytes();text=raw.decode().replace('graphics244','graphics245').replace('Graphics244','Graphics245').replace('LAB244','LAB245')
  if name=='SmokeInstrumentation.java':
   old='if (allowEgl) {results.put(contextStage(2,i));results.put(contextStage(3,i));}';assert text.count(old)==1;text=text.replace(old,'if (allowEgl) {results.put(contextStage(2,i));}')
   old='check(j.getInt("schema") == 2, "production stats schema");';assert text.count(old)==1;text=text.replace(old,old+'\n        check(j.getJSONObject("materials").getString("graphicsVersion").equals("2.4.5"), "exact245 graphics marker");')
   old='report.put("allRequestedGLESAvailable",allRequestedGLESAvailable);';text=text.replace(old,old+'\n                report.put("requestedGLES",new JSONArray(allowEgl ? new int[]{2} : new int[]{}));')
  if name=='run_labs.py':
   old='a.cycles*(1 if a.contextless_only else 3)';assert text.count(old)==1;text=text.replace(old,'a.cycles*(1 if a.contextless_only else 2)')
  target=OUT/name;assert not target.exists();target.write_bytes(text.encode());rows.append({'origin':p.relative_to(WS).as_posix(),'originSHA256':sha(raw),'target':target.relative_to(WS).as_posix(),'targetSHA256':sha(target.read_bytes())})
 receipt={'schema':'rrp245-isolated-LAB-source-derivation','createdUTC':datetime.now(timezone.utc).isoformat(),'files':rows,'newPackagePrefix':'com.russiarp.graphics245qa.q01a2324a.','privateLABKeyProfileSeparate':True,'publicAPIRequested':[2],'ES3RequestedOrQualified':False,'original244FilesChanged':False,'sourceSHA256':sha(Path(__file__).read_bytes())}
 p=OUT/'source-derivation.json';assert not p.exists();p.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'sha256':sha(p.read_bytes()),'copiedAndAdaptedSources':len(rows)}))
if __name__=='__main__':main()
