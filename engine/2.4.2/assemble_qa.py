"""Freeze this stage only after exact candidate, GPU, ABI and update seals pass."""
from pathlib import Path
import datetime,hashlib,json,re,zipfile
R=Path(__file__).resolve().parent;W=R.parents[1]
BASE='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
NAMES=('prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json')
def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 reports={p:json.loads((R/'build/game'/('242-'+p+'-build-report.json')).read_text('utf8'))for p in('full','compat')}
 base=W/'outputs/RUSSIA-RP-2.4.1.apk';assert sha(base.read_bytes())==BASE
 for profile,d in reports.items():
  apk=Path(d['candidate']);assert apk.stat().st_size==d['apkBytes']and sha(apk.read_bytes())==d['apkSHA256']and d['versionCode']==96 and d['signatureV2Verified']and d['zipAlignment16KiBVerified']
  expected={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}if profile=='full'else set())
  assert set(d['modifiedEntries'])==expected and set(d['addedEntries'])=={'assets/render-upgrade-242/feature.json'}
  with zipfile.ZipFile(base)as old,zipfile.ZipFile(apk)as new:
   dex=[n for n in old.namelist()if re.fullmatch(r'classes\d*\.dex',n)]
   assert len(dex)==15 and all(old.read(n)==new.read(n)for n in dex)
  for rel,h in d['sourceSHA256'].items():assert sha((R/rel).read_bytes())==h
 validations=[];seals={}
 for name in NAMES:
  p=R/'validation/qualification'/name;raw=p.read_bytes();d=json.loads(raw);assert d['status']=='passed',name
  for k in('scope','limits','sourceBinding','artifactBinding'):assert d.get(k),name+': missing '+k
  assert isinstance(d['sourceBinding'],dict)and isinstance(d['artifactBinding'],dict),name
  validations.append({'name':name,'passed':True,'reportSHA256':sha(raw),**{k:d[k]for k in('scope','limits','sourceBinding','artifactBinding')}});seals[name]=d
 app=seals['apk242-update-independent-qualification.json']['appUpdate']
 assert all(app[k]is True for k in('passed','sameAppUID','preferencesPreserved'))and all(app[k]is False for k in('forcedGameStart','clientActivityStarted','productionConnectionsAttempted'))
 q={'schema':'rrp-render242-qa-v1','status':'passed','baseAPK_SHA256':BASE,'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'profileAPKSHA256':{k:v['apkSHA256']for k,v in reports.items()},'nativeLibrarySHA256':{n:v['sha256']for n,v in reports['full']['modifiedEntries'].items()if n.endswith('.so')},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'appUpdate':app,'validations':validations,'all15DEXPreserved':True,'allCachePreserved':True,'baseline241QA_SHA256':'eab49b165d533fd2214f54ff60d2ab60b3776925e2eb3f168c335360d3305e2c','qualificationScope':'56 parameterized skinned multi-directional families, existing102-family regression, integer-offset shadow draw batching, final native ABI lifecycle and signed Android update preservation.','limits':['Existing native object-center distance/cone/RW slot selection is preserved. No new positional light or cone source.','Native shadow batching preserves the existing filter; it does not add casters or cascaded shadow maps.','No actual Game hook/uniform transport/physical-phone frame/FPS/temperature proof.','Before-HUD Game bridge remains OFF. Renderer/cache/DEX are reused byte-exact.']}
 p=R/'qa.json';assert not p.exists(),'Never replace a frozen QA aggregate';p.write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'qa':str(p),'sha256':sha(p.read_bytes()),'validations':len(validations),'profiles':q['profileAPKSHA256']}),flush=True)
if __name__=='__main__':main()
