"""Read-only cache23 contract extraction from the actual signed 2.4.3 APK.

No cache reconstruction, file activation, process/library loading or networking.
Only this study directory receives a JSON result.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import collections,hashlib,json,re,struct,zipfile
OUT=Path(__file__).resolve().parent
WS=OUT.parents[3]
APK=WS/'outputs/RUSSIA-RP-2.4.3.apk'
PACK=WS/'work/engine-upgrade-20261208/assets/immutable-pack/resource-pack-generation23.zip'
APK_SHA='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
PIN='9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784'
PLAN='4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522'
PACK_SHA='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'

def sha(b):return hashlib.sha256(b).hexdigest()
def digest_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def bind(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':digest_file(p)}
def member_hash(z,name):
 i=z.getinfo(name);assert i.file_size<=64*1024**2
 h=hashlib.sha256();count=0
 with z.open(i) as f:
  for b in iter(lambda:f.read(262144),b''):count+=len(b);h.update(b)
 assert count==i.file_size
 return {'bytes':count,'sha256':h.hexdigest()}
def small(z,name,limit=262144):
 assert z.getinfo(name).file_size<=limit
 return z.read(name)
def safe(value):
 p=PurePosixPath(value)
 assert not p.is_absolute() and p.as_posix()==value and '\\' not in value and ':' not in value and '\0' not in value
 assert all(n not in ('','.','..') for n in p.parts)

def main():
 assert APK.is_file() and PACK.is_file()
 apk=bind(APK);assert apk['sha256']==APK_SHA
 pack=bind(PACK);assert pack['sha256']==PACK_SHA and pack['bytes']==33933648
 with zipfile.ZipFile(APK) as z:
  names=z.namelist();assert len(names)==len(set(names))
  rawtarget=small(z,'assets/unified/target-manifest.json');rawplan=small(z,'assets/unified/source-plan.json')
  assert sha(rawtarget)==PIN and sha(rawplan)==PLAN
  target=json.loads(rawtarget);plan=json.loads(rawplan)
  assert target['generation']==23 and target['sourceManifestSHA256']==PLAN
  assert len(target['files'])==len(plan['files'])==313
  targets={r['path']:r for r in target['files']};recipes={r['path']:r for r in plan['files']}
  assert len(targets)==len(recipes)==len({n.casefold()for n in targets})==313 and set(targets)==set(recipes)
  for n,t in targets.items():
   safe(n);r=recipes[n];assert (t['size'],t['sha256'])==(r['size'],r['sha256'])
  assert not set(targets)&set(target['excludedLocalPaths'])
  assert not plan['unresolved'] and sum(r['size']for r in target['files'])==3754691254
  resource=plan['sources']['resourcePack'];assert resource['sha256']==PACK_SHA and resource['size']==pack['bytes']
  native={}
  for abi in ('armeabi-v7a','arm64-v8a'):
   native[abi]={n:member_hash(z,'lib/'+abi+'/'+n)for n in ('libGame.so','libmultiplayer.so')}
  config={};fold={n.casefold():n for n in targets}
  for name in ('data/gta.dat','SAMP/gta.dat','loader/imgs.cfg','loader/texdbs.cfg'):
   item=recipes[name];r=item['recipe'];entry='assets/'+r['androidAsset']
   body=small(z,entry);assert sha(body)==item['sha256'] and len(body)==item['size']
   lines=body.decode('cp1251').splitlines();active=[]
   for number,line in enumerate(lines,1):
    line=line.split('#',1)[0].strip()
    if not line:continue
    if name.endswith('gta.dat'):
     kind,path=line.split(None,1);normal=path.strip().replace('\\','/')
     active.append({'line':number,'directive':kind,'literalPath':normal,'targetManifestPath':fold.get(normal.casefold()),'exactTargetCase':normal in targets})
    else:active.append({'line':number,'name':line})
   config[name]={'sha256':sha(body),'active':active}
  configured={p:{r['literalPath'].casefold()for r in v['active']if r.get('directive')=='IDE'}for p,v in config.items()if p.endswith('gta.dat')}
  left,right=configured['data/gta.dat'],configured['SAMP/gta.dat']
  configDifference={'dataOnly':sorted(left-right),'SAMPOnly':sorted(right-left),
   'IDEFilesInManifest':sum(n.lower().endswith('.ide')for n in targets),
   'nativeBootstrapProfileChosenByThisStudy':False,'caseNormalizationByNativeProvenByThisStudy':False}
  with zipfile.ZipFile(PACK) as packzip:
   seen=packzip.namelist();assert len(seen)==len(set(seen))
   packrows=[];usedrecipes=set();usedtiles=set()
   for n,row in recipes.items():
    r=row['recipe']
    if r['source']!='resource_pack':continue
    base,step=r['base'],r['step'];assert base['recipe']['source']!='resource_pack'
    assert (step['inputBytes'],step['inputSHA256'])==(base['size'],base['sha256'])
    assert (step['outputBytes'],step['outputSHA256'])==(row['size'],row['sha256']) and step['path']==n and step['mode']=='B'
    payload=step['payload'];assert re.fullmatch('resource-[a-f0-9]{64}\\.recipe',payload)
    key='assets/graphics64/'+payload;data=small(packzip,key)
    assert sha(data)==payload[9:-7]
    magic,size,count=struct.unpack_from('>4sQI',data);assert magic==b'HDR2' and size==base['size'] and len(data)==16+48*count and count<=100000
    pos=16;last=0;decoded=size;spans=[]
    for _ in range(count):
     off,old,new,rawhash=struct.unpack_from('>QII32s',data,pos);pos+=48
     assert last<=off<=size and old<=size-off;last=off+old;decoded+=new-old
     tile='assets/graphics64/tiles/'+rawhash.hex();proof=member_hash(packzip,tile)
     assert proof['bytes']==new and proof['sha256']==rawhash.hex();usedtiles.add(tile)
     spans.append({'offset':off,'removedBytes':old,'insertedBytes':new,'tileSHA256':rawhash.hex()})
    assert decoded==row['size'];usedrecipes.add(key)
    packrows.append({'path':n,'recipeSHA256':sha(data),'baseBytes':size,'targetBytes':decoded,'spans':spans})
   assert len(packrows)==13 and len(usedrecipes)==13 and len(usedtiles)==106 and set(seen)==usedrecipes|usedtiles
 report={'schema':'rrp-cache23-contract-study-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed',
  'readOnly':True,'APK':apk,'cacheTarget':{'generation':23,'PIN':PIN,'sourcePlanSHA256':PLAN,'files':313,'bytes':3754691254,'family':target['cacheFamily'],'sourcePhonePathConfirmed':target['sourcePhonePathConfirmed'],'runtimeCompatibilityProven':target['runtimeCompatibilityProven']},
  'sources':plan['sources'],'resourcePack':dict(pack,recipes=13,tiles=106,allMemberHashesAndLengthsChecked=True,sourceTargetRecipesOneToOne=True,rows=packrows),
  'recipeTopKinds':dict(collections.Counter(r['recipe']['source']for r in recipes.values())),
  'nativeLibraries':native,'configurations':config,'configuredIDEProfiles':configDifference,
  'layers':{k:target[k]for k in('graphicsLayer','playerTextureLayer','resourceImport','engineAssetMips')},
  'excludedLocalPaths':target['excludedLocalPaths'],
  'evidenceSources':[],
  'limits':['Actual signed APK and bounded pack metadata/payload integrity only; the3.75GB target cache was NOT reconstructed or read back here.',
   'A GTA.DAT directive profile is declarative and conditional; this study does not prove which native bootstrap/redirect path executes on a phone.',
   'Canonical case-fold matches do not prove native case normalization. No phone Wake, GL driver, Game scene, collision, streaming or active server was executed.',
   'Historical selected-model, bounds and native mip proofs are cited by their own scope; they are not rerun by this inspector.']}
 selected=[
  'work/engine-upgrade-20261208/assets/texture_mips.py','work/engine-upgrade-20261208/assets/prepare_overlay_plan.py',
  'work/engine-upgrade-20261208/assets/build_cachegate_patch.py','work/engine-upgrade-20261208/assets/capture_native_mips.py',
  'work/engine-upgrade-20261208/assets/asset-handoff.json','work/engine-upgrade-20261208/assets/apk-overlay-plan.json',
  'work/engine-upgrade-20261208/assets/client-patch/src/main/java/com/russiarp/unified/CacheGate.java',
  'work/resource-import-20261207/models-audit/inspect_texdb.py','work/resource-import-20261207/models-audit/inspect_dff.py',
  'work/resource-import-20261207/models-audit/build_overlay.py','work/resource-import-20261207/models-audit/select_semantic_models.py',
  'work/resource-import-20261207/models-audit/production-selection.json','work/resource-import-20261207/models-audit/frozen-production.json',
  'work/resource-import-20261207/models-audit/verify_collisions.py',
  'work/interior-native-audit/Причина-пустых-интерьеров.txt','work/interior-crash-audit/native-peer-findings.txt',
  'work/interior-spatial-debug/README.txt','work/engine-upgrade-20261208/assets/material-bindings-report.json',
  'work/engine-upgrade-20261208/assets/bounds-readonly-report.json']
 report['evidenceSources']=[bind(WS/p)for p in selected]
 report['inspectorSHA256']=digest_file(Path(__file__))
 target=OUT/'evidence.json';target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'status':'passed','files':313,'packRecipes':13,'packTiles':106,'reportSHA256':digest_file(target),'configDifference':configDifference},ensure_ascii=False))
if __name__=='__main__':main()
