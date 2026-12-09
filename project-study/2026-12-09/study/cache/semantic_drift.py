"""Read-only selected model ID/role drift audit; never copies private Pawn bodies.

Reads only pinned local snapshots. It does not query/alter the server or claim
that configured disk AMX equals the module currently executing in memory.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re
OUT=Path(__file__).resolve().parent;WS=OUT.parents[3]
OLD=WS/'work/full-donor-20261207/server/expansion-v2'
NEW=WS/'work/resource-import-20261207/shop-restore/purchase-review'
ROOT=NEW/'final-services-server'
SELECTION=WS/'work/resource-import-20261207/models-audit/production-selection.json'
PWN_SHA='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
AMX_SHA='07d9974528dd02aefed5482340b5df504631f38c975dd5affd2ff11f69a98dc4'
TOKEN=re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*[\s\S]*?\*/|//[^\r\n]*')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def strip_comments(s):
 return TOKEN.sub(lambda m:(''.join('\n'if c=='\n'else' 'for c in m[0]))if m[0].startswith(('//','/*'))else m[0],s)
def code_only(s):return TOKEN.sub(lambda m:''.join('\n'if c=='\n'else' 'for c in m[0]),s)
def initializer(s,name):
 m=re.search(r'\b'+re.escape(name)+r'(?:\[[^\]]*\])*\s*=\s*\{',s)
 if not m:return None
 begin=m.end()-1;depth=0;quote=False;escape=False
 for i in range(begin,len(s)):
  c=s[i]
  if quote:
   if escape:escape=False
   elif c=='\\':escape=True
   elif c=='"':quote=False
   continue
  if c=='"':quote=True;continue
  if c=='{':depth+=1
  elif c=='}':
   depth-=1
   if depth==0:return s[begin:i+1]
 raise ValueError('Unterminated targeted table '+name)
def semantic_hash(value):
 tokens=re.findall(r'"(?:\\.|[^"\\])*"|\S',value)
 return sha(json.dumps(tokens,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def scan(root,rows):
 texts={};pins=[]
 for row in rows:
  p=root/row['path'];raw=p.read_bytes();assert sha(raw)==row['sha256'],row['path']
  pins.append({'path':row['path'],'sha256':row['sha256'],'bytes':len(raw)})
  if p.suffix.lower()in('.pwn','.inc'):texts[row['path']]=strip_comments(raw.decode('cp1251'))
 return texts,pins
def find_table(texts,name):
 found=[]
 for p,s in texts.items():
  t=initializer(s,name)
  if t is not None:found.append({'path':p,'body':t,'semanticSHA256':semantic_hash(t),'line':s.count('\n',0,s.index(t))+1})
 expected={'g_organization':'gamemodes/reBR.pwn','g_temp_jobs':'gamemodes/reBR.pwn','g_business_clothing_skins':'gamemodes/reBR.pwn','g_donate_item':'pawno/include/brdonatedata.inc','g_vehicle_info':'include/system/vehicle.pwn'}[name]
 selected=[x for x in found if x['path']==expected];assert len(selected)==1,(name,[x['path']for x in found])
 selected[0]['otherDefinitionsInFrozenSet']=[{k:v for k,v in x.items()if k!='body'}for x in found if x['path']!=expected]
 return selected[0]
def hits(texts):
 out=[]
 for p,s in texts.items():
  code=code_only(s)
  for m in re.finditer(r'\bSetPlayerSkin\s*\(\s*[^,()\n]{1,256},\s*(\d+)\s*\)',code):
   out.append({'path':p,'line':code.count('\n',0,m.start())+1,'skinID':int(m[1])})
 return out
def main():
 selection=json.loads(SELECTION.read_text('utf8'));assert len(selection['models'])==94
 oldlock=json.loads((OLD/'source-lock.json').read_text('utf8'));newlock=json.loads((NEW/'final-service-handoff-lock.json').read_text('utf8'))
 assert oldlock['candidateAMX_SHA256']==selection['sourcePins']['serverAMX']
 assert newlock['main']['sha256']==PWN_SHA and newlock['AMX']['sha256']==AMX_SHA
 old,oldpins=scan(OLD/'stage',oldlock['files']);new,newpins=scan(ROOT,newlock['sourcePins'])
 assert sha((ROOT/'gamemodes/reBR.pwn').read_bytes())==PWN_SHA
 assert sha((OLD/'stage/gamemodes/reBR.pwn').read_bytes())==oldlock['candidateMainSHA256']
 assert sha((ROOT/newlock['AMX']['path']).read_bytes())==AMX_SHA
 names=('g_organization','g_temp_jobs','g_business_clothing_skins','g_donate_item','g_vehicle_info')
 before={n:find_table(old,n)for n in names};after={n:find_table(new,n)for n in names}
 tableproof={n:{'old':{k:v for k,v in before[n].items()if k!='body'},'new':{k:v for k,v in after[n].items()if k!='body'},'semanticBodyEqual':before[n]['semanticSHA256']==after[n]['semanticSHA256']}for n in names}
 paid=[]
 for m in re.finditer(r'\{\s*(\d+)\s*,\s*(\d+)\s*,\s*2\s*,([^{}]*?)\}',after['g_donate_item']['body']):paid.append({'offer':int(m[1]),'modelID':int(m[2])})
 paidIDs={r['modelID']for r in paid}
 factions=set()
 for m in re.finditer(r'\{\s*"[^"\n]*"\s*,\s*\{([^{}]*)\}\s*,\s*(\d+)',after['g_organization']['body']):
  factions.update(int(x)for x in re.findall(r'\d+',m[1])if int(x));factions.add(int(m[2]))
 jobs={int(x)for m in re.finditer(r'\{\s*(\d+)\s*,\s*(\d+)\s*\}',after['g_temp_jobs']['body'])for x in m.groups()}
 clothes={int(m[1])for m in re.finditer(r'\{\s*(\d+)\s*,\s*\d+\s*\}',after['g_business_clothing_skins']['body'])if int(m[1])}
 labels=re.findall(r'\{\s*"((?:\\.|[^"\\])*)"',after['g_vehicle_info']['body']);assert len(labels)==212
 literals=hits(new);oldliterals=hits(old);literalIDs={x['skinID']for x in literals};oldliteralIDs={x['skinID']for x in oldliterals}
 skinproof=[];vehicleproof=[]
 for row in selection['models']:
  ident=row['targetID']
  if ident<400:
   skinproof.append({'modelID':ident,'sourceModel':row['source'],'stillInClothingCatalog':ident in clothes,'paidSkinItem':ident in paidIDs,'factionTable':ident in factions,'temporaryJobTable':ident in jobs,'literalSetPlayerSkinInFrozenSourceSet':ident in literalIDs,'newLiteralIDComparedWithOldFrozenSet':ident in literalIDs-oldliteralIDs,'literalLocations':[x for x in literals if x['skinID']==ident]})
  else:
   expected=row['evidence']['serverLabel'];actual=labels[ident-400]
   vehicleproof.append({'modelID':ident,'sourceModel':row['source'],'targetModel':row['target'],'historicalServerLabel':expected,'configuredDiskSourceLabel':actual,'labelEqual':expected==actual})
 assert len(skinproof)==21 and len(vehicleproof)==73
 problems=[x for x in skinproof if not x['stillInClothingCatalog'] or x['paidSkinItem']or x['factionTable']or x['temporaryJobTable']or x['newLiteralIDComparedWithOldFrozenSet']]
 changedLabels=[x for x in vehicleproof if not x['labelEqual']]
 historicalDonate=WS/'work/resource-import-20261207/shop-restore/server/pawno/include/brdonatedata.inc'
 originalPaidBasisBound=bind(historicalDonate)['sha256']==next(x['sha256']for x in oldpins if x['path']=='pawno/include/brdonatedata.inc')
 result={'schema':'rrp-selected-resource-server-semantic-drift-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed_no_new_conflict_in_checked_contracts'if not problems and not changedLabels else'findings_need_review',
  'selection':bind(SELECTION),'selectionBasisAMX_SHA256':selection['sourcePins']['serverAMX'],'configuredDiskAMX_SHA256':AMX_SHA,'configuredDiskPWN_SHA256':PWN_SHA,
  'configuredDiskClaimSource':'Parent read-only FTP witness, matched to local exact frozen source and AMX; not process memory.',
  'oldSourceLock':bind(OLD/'source-lock.json'),'newSourceLock':bind(NEW/'final-service-handoff-lock.json'),
  'oldSourceFiles':len(oldpins),'newSourceFiles':len(newpins),'everyOldAndNewSourcePinVerified':True,'historicalPaidDataBasisMatchesOldLock':originalPaidBasisBound,
  'targetedTables':tableproof,'currentCounts':{'paidSkinOffers':len(paid),'paidSkinIDs':len(paidIDs),'factionTableIDs':len(factions),'temporaryJobTableIDs':len(jobs),'clothingIDs':len(clothes)},
  'skins':skinproof,'vehicles':vehicleproof,'potentialNewSkinConflicts':problems,'changedVehicleLabels':changedLabels,
  'nativeGeometryCacheAndServerUnchanged':True,'limits':['Heuristic targeted table/literal audit, not a Pawn preprocessor/type/semantic proof. Symbolic IDs, dynamic values, SQL loaded policies, role macros and unexamined callbacks can still differ.',
   'Frozen source-file set includes separate scripts; literal locations are candidates for review, not proof all these statements execute in the configured main AMX.',
   'Identical table text does not prove runtime state, physics/appearance, native texture support, ID load order or rendered frames.',
   'Configured disk state and exact artifacts do not establish which AMX is currently running in memory. No production query, restart, server code, cache or binary was changed.'],
  'scriptSHA256':sha(Path(__file__).read_bytes())}
 p=OUT/'semantic-drift.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'status':result['status'],'tablesEqual':{k:v['semanticBodyEqual']for k,v in tableproof.items()},'checkedCars':73,'vehicleLabelChanges':len(changedLabels),'checkedSkins':21,'potentialNewConflicts':len(problems),'historicalPaidBasisBound':originalPaidBasisBound,'reportSHA256':sha(p.read_bytes())},ensure_ascii=False))
if __name__=='__main__':main()
