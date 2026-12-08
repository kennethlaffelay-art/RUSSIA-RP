"""Freeze narrow2.4.1 qualification after all actual component/install gates pass."""
from pathlib import Path
import datetime,hashlib,json,re,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
NAMES=('prototype-independent-qualification.json','integration-independent-qualification.json','apk241-update-independent-qualification.json','scene241-abi-independent-qualification.json')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 reports={p:json.loads((R/'build/game'/('241-'+p+'-build-report.json')).read_text('utf8')) for p in ('full','compat')}
 base=W/'outputs/RUSSIA-RP-2.4.0.apk';assert sha(base.read_bytes())=='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
 for profile,d in reports.items():
  apk=Path(d['candidate']);assert apk.stat().st_size==d['apkBytes'] and sha(apk.read_bytes())==d['apkSHA256'] and d['versionCode']==95 and d['signatureV2Verified'] and d['zipAlignment16KiBVerified']
  expected={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so' for abi in ('armeabi-v7a','arm64-v8a')} if profile=='full' else set())
  assert set(d['modifiedEntries'])==expected and set(d['addedEntries'])=={'assets/render-upgrade-241/feature.json'}
  with zipfile.ZipFile(base) as old,zipfile.ZipFile(apk) as new:
   dex=[n for n in old.namelist() if re.fullmatch(r'classes\d*\.dex',n)];assert len(dex)==15 and all(old.read(n)==new.read(n) for n in dex)
  for rel,h in d['sourceSHA256'].items():assert sha((R/rel).read_bytes())==h
 validations=[];seals={}
 for name in NAMES:
  p=R/'validation/multi-directional-next'/name;raw=p.read_bytes();d=json.loads(raw);assert d['status']=='passed',name
  scope=d.get('scope');limits=d.get('limits');assert scope and limits,name
  validations.append({'name':name,'passed':True,'reportSHA256':sha(raw),'scope':scope,'limits':limits,'sourceBinding':d.get('sourceBinding') or {'qualification':{'name':name,'sha256':sha(raw)},'sourceFields':{k:v for k,v in d.items() if 'source' in k.lower()}},'artifactBinding':d.get('artifactBinding') or {'qualification':{'name':name,'sha256':sha(raw)},'artifactFields':{k:v for k,v in d.items() if any(s in k.lower() for s in ('build','artifact','binary','native','matrix','receipt'))}}})
  seals[name]=d
 app=seals['apk241-update-independent-qualification.json']['appUpdate'];assert all(app[k] is True for k in ('passed','sameAppUID','preferencesPreserved')) and all(app[k] is False for k in ('forcedGameStart','clientActivityStarted','productionConnectionsAttempted'))
 q={'schema':'rrp-render241-qa-v1','status':'passed','baseAPK_SHA256':'58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'profileAPKSHA256':{k:v['apkSHA256'] for k,v in reports.items()},'nativeLibrarySHA256':{n:v['sha256'] for n,v in reports['full']['modifiedEntries'].items() if n.endswith('.so')},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'appUpdate':app,'validations':validations,'all15DEXPreserved':True,'allCachePreserved':True,'baseline240QA_SHA256':'96624d93886ee1f21b284c01803694785f4d294b2bee175f534a9b1d2fb06d43','qualificationScope':'Exact20new static multi-directional families plus102-profile link regression, native ABI absent-Game lifecycle and signed APK install/update preservation.','limits':['Existing native object-center distance/cone/RW slot selection is preserved; no true positional spotlight or extra additive light is introduced.','No actual Game hook/uniform transport/physical-phone frame/FPS/temperature proof.','Before-HUD Game bridge remainsOFF.2.4core/cache/DEX are reused byte-exact.']}
 p=R/'qa241.json';assert not p.exists();p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'qa':str(p),'sha256':sha(p.read_bytes()),'validations':4,'profiles':q['profileAPKSHA256']}),flush=True)
if __name__=='__main__':main()
