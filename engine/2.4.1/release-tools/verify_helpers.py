"""Read-only signed-APK scope checks and fail-closed transport-validator probes."""
from pathlib import Path
import hashlib,importlib.util,json,sys,tempfile,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;ROOT=R.parent;WS=ROOT.parents[1]
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
spec=importlib.util.spec_from_file_location('rrp240reconstruct',R/'reconstruct_release.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reports={p:json.loads((ROOT/'build/game'/('merged-'+p+'-build-report.json')).read_text('utf8'))for p in('full','compat')}
 m={'profiles':{p:{'sha256':r['apkSHA256'],'modifiedEntries':r['modifiedEntries'],'addedEntries':r['addedEntries']}for p,r in reports.items()}}
 base=WS/'outputs/RUSSIA-RP-2.3.0.apk';need=v.require;results={};checks=[]
 need(base.stat().st_size==v.BASE_BYTES and v.sha(base)==v.BASE_SHA256,'Baseline identity differs')
 for profile,r in reports.items():
  apk=Path(r['candidate']);need(v.sha(apk)==r['apkSHA256']and apk.stat().st_size==r['apkBytes'],'Signed candidate differs')
  results[profile]=v.validate_apk(base,apk,m,profile);checks.append(profile+'-exact-entry-scope-and-cache-pins')
  bad={'profiles':{profile:dict(m['profiles'][profile],modifiedEntries={})}}
  try:v.validate_apk(base,apk,bad,profile)
  except ValueError:checks.append(profile+'-rejects-incomplete-entry-allowlist')
  else:raise AssertionError('Incomplete allowlist accepted')
 with zipfile.ZipFile(reports['full']['candidate'])as z:
  for abi in('armeabi-v7a','arm64-v8a'):
   for name,kind in(('librrprender.so','renderer'),('librrpshadows.so','scene')):
    raw=z.read(f'lib/{abi}/{name}');wrong='arm64-v8a'if abi=='armeabi-v7a'else'armeabi-v7a'
    try:v.own_elf(raw,wrong,kind)
    except ValueError:checks.append(abi+'-'+kind+'-rejects-wrong-ABI')
    else:raise AssertionError('Wrong ABI accepted')
  for abi in('armeabi-v7a','arm64-v8a'):
   raw=z.read(f'lib/{abi}/librrprender.so')
   try:v.own_elf(raw,abi,'scene')
   except ValueError:checks.append(abi+'-rejects-renderer-as-scene-export-contract')
   else:raise AssertionError('Wrong export contract accepted')
 need(not v.digest(v.EXPECTED_SOURCE_SHA256)and not v.digest(v.EXPECTED_QA_SHA256)and not v.EXPECTED_EVIDENCE,'Template unexpectedly frozen')
 checks.append('unfrozen-template-remains-inactive')
 need(all(not v.leaf(s)for s in('../evil','CON','name/part','name\\part','C:bad','A'*129)),'Unsafe payload leaf accepted')
 checks.append('unsafe-leaf-rejection')
 need(not v.size(True,100)and not v.size(-1,100)and not v.size(101,100),'Unsafe size accepted');checks.append('strict-integer-bounds')
 # No output/network/game activity: these malformed descriptors fail before opening files.
 for desc in ({'bytes':1,'sha256':'0'*64,'parts':[{'name':'bad.part-000','bytes':1,'sha256':'0'*64}]},{'bytes':1,'sha256':'0'*64,'parts':[{'name':'full.part-001','bytes':1,'sha256':'0'*64}]}):
  try:v.parts({'payloads':{}},desc,'full',100)
  except (ValueError,KeyError):checks.append('rejects-unbound-or-out-of-order-part')
  else:raise AssertionError('Malformed part accepted')
 out={'schema':'rrp-render240-release-helper-qa-v1','passed':True,'checks':len(checks),'checkNames':checks,'profiles':results,'physicalARMGameVerified':False,'gameBridgeInstalled':False,'publicationPerformed':False,'signingPerformed':False,'sourceBackupAccessed':False,'sourcePins':{p.name:sha(p.read_bytes())for p in sorted(R.glob('*.py'))}}
 p=R/'helper-verification.json';p.write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'checks':len(checks),'report':str(p)}))
if __name__=='__main__':main()
