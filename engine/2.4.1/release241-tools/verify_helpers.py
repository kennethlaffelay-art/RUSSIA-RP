"""Read-only actual241 signed-APK scope and fail-closed template checks."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;ROOT=R.parent;W=ROOT.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
spec=importlib.util.spec_from_file_location('rrp241validator',R/'reconstruct_release.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
PINS={'full':('471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66',374549657),'compat':('769e394e627b5228071bca1f509084e3e3801906ded6312697ac7c8b399d3c76',374443161)}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reports={p:json.loads((ROOT/'build/game'/('241-'+p+'-build-report.json')).read_text('utf8'))for p in PINS}
 base=W/'outputs/RUSSIA-RP-2.4.0.apk';assert v.sha(base)==v.BASE_SHA256 and base.stat().st_size==v.BASE_BYTES
 m={'profiles':reports};results={};checks=[]
 for profile,report in reports.items():
  apk=Path(report['candidate']);assert(v.sha(apk),apk.stat().st_size)==PINS[profile]
  results[profile]=v.validate_apk(base,apk,m,profile);checks.append(profile+'-actual-pinned-APK-allowlist-all15DEX-cache-renderer-GameMP-UI')
  bad=dict(report);bad['modifiedEntries']={**report['modifiedEntries'],'classes15.dex':{'bytes':1,'sha256':'0'*64}}
  try:v.validate_apk(base,apk,{'profiles':{profile:bad}},profile)
  except ValueError:checks.append(profile+'-rejects-DEX-addition-to-allowlist')
  else:raise AssertionError('Changed DEX allowed')
  bad=dict(report);bad['addedEntries']={**report['addedEntries'],'assets/unified/target-manifest.json':{'bytes':1,'sha256':'0'*64}}
  try:v.validate_apk(base,apk,{'profiles':{profile:bad}},profile)
  except ValueError:checks.append(profile+'-rejects-cache-manifest-addition')
  else:raise AssertionError('Changed cache allowed')
 with zipfile.ZipFile(reports['full']['candidate'])as z:
  for abi in('armeabi-v7a','arm64-v8a'):
   raw=z.read(f'lib/{abi}/librrpshadows.so');wrong='arm64-v8a'if abi=='armeabi-v7a'else'armeabi-v7a'
   try:v.own_elf(raw,wrong,'scene')
   except ValueError:checks.append(abi+'-rejects-wrong-scene-ABI')
   else:raise AssertionError('Wrong ABI allowed')
 assert all(not v.digest(s)for s in(v.EXPECTED_FULL_SHA256,v.EXPECTED_COMPAT_SHA256,v.EXPECTED_SOURCE_SHA256,v.EXPECTED_QA_SHA256))and not v.EXPECTED_EVIDENCE
 checks.append('template-inactive-before-final-APK-source-QA-evidence-freeze')
 assert v.RESOURCE_REFERENCE['release']=='russia-rp-v2.4.0'and v.RESOURCE_REFERENCE['sha256']=='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'
 checks.append('resource-reference-stays-immutable-existing24-no-new-parts')
 out={'schema':'rrp-render241-release-helper-qa-v1','passed':True,'checks':len(checks),'checkNames':checks,'profiles':results,'profileAPKSHA256':{k:v[0]for k,v in PINS.items()},'signingPerformed':False,'publicationPerformed':False,'sourceBackupAccessed':False,'physicalARMGameVerified':False,'gameBridgeInstalled':False,'sourcePins':{p.name:sha(p.read_bytes())for p in sorted(R.glob('*.py'))}}
 (R/'helper-verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'checks':len(checks)}))
if __name__=='__main__':main()
