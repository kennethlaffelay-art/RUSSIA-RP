"""Read small current-pinned vehicle IDE/handling configs; no cache activation."""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, sys, zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
PIN='9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784'
PLAN='4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522'
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def records(body):
 section=''
 for line,text in enumerate(body.decode('latin1').splitlines(),1):
  raw=text;text=text.split('#',1)[0].strip()
  if not text:continue
  if ','not in text:section=''if text.lower()=='end'else text.lower();continue
  yield line,section,[v.strip()for v in text.split(',')],raw
def main():
 table=W/'work/project-study-20261209/study/engine/model-attributes/model-table.json';selected=[r for r in json.loads(table.read_text('utf8'))['rows']if r['kind']=='vehicle'];ids={r['targetID']for r in selected};assert len(ids)==73
 apk=W/'outputs/RUSSIA-RP-2.4.3.apk';z=zipfile.ZipFile(apk);traw=z.read('assets/unified/target-manifest.json');praw=z.read('assets/unified/source-plan.json');assert sha(traw)==PIN and sha(praw)==PLAN
 targets={r['path']:r for r in json.loads(traw)['files']};plan={r['path']:r for r in json.loads(praw)['files']}
 names=[n for n in plan if n.lower().endswith(('vehicles.ide','handling.cfg','carcols.dat','carmods.dat'))]
 archives={'stock':W/'work/unified-launch-20261206/cache/downloads/Weik-090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b.zip','channel20':W/'work/unified-launch-20261206/cache/downloads/channel20-aec496b553b3528483d9dea231440bc861a9c910588d99de20c67b0b5afbbe5c.zip'}
 opened={'apk':z};sources=[];vehicleRows=[];handlingRows=[];total=0
 try:
  for path in names:
   row=plan[path];recipe=row['recipe'];source=recipe['source'];member=('assets/'+recipe['androidAsset'])if recipe.get('androidAsset')else ('Weik/'if source=='stock'else'')+recipe['member']
   if source not in opened:
    assert source in archives,(source,path);opened[source]=zipfile.ZipFile(archives[source])
   assert row['size']<=256*1024;data=opened[source].read(member);total+=len(data)
   assert (len(data),sha(data))==(targets[path]['size'],targets[path]['sha256'])
   sources.append({'path':path,'bytes':len(data),'sha256':sha(data),'source':source,'sourceMember':member,'actualCurrentTargetMatched':True})
   if path.lower().endswith('vehicles.ide'):
    for line,section,fields,raw in records(data):
     if section!='cars':continue
     try:mid=int(fields[0])
     except ValueError:continue
     if mid not in ids:continue
     assert len(fields)>=5
     vehicleRows.append({'targetID':mid,'path':path,'line':line,'model':fields[1],'TXD':fields[2],'type':fields[3],'handlingName':fields[4],'allFields':fields,'rawASCIIOrLatin1Line':raw})
   elif path.lower().endswith('handling.cfg'):
    for line,text in enumerate(data.decode('latin1').splitlines(),1):
     text=text.split(';',1)[0].strip()
     if not text or text.startswith('#'):continue
     fields=text.split();key=fields[0]
     prefix=key[0]if key[0]in('!','$','%','^')else''
     if prefix:
      key=key[1:]
      if not key and len(fields)>1:key=fields[1]
     handlingRows.append({'path':path,'line':line,'prefix':prefix,'key':key,'fields':fields})
 finally:
  for f in opened.values():f.close()
 byID=collections.defaultdict(list)
 for row in vehicleRows:byID[row['targetID']].append(row)
 models=[]
 for row in selected:
  ide=byID[row['targetID']];matched=[]
  for rr in ide:
   for hr in handlingRows:
    if hr['key'].casefold()==rr['handlingName'].casefold():matched.append(hr)
  models.append({'targetID':row['targetID'],'targetDFF':row['target'],'donorSourceDFF':row['source'],'currentIDE':ide,'matchingHandlingRecords':matched,'matchingUsesCasefoldForHostAuditOnly':True,'runtimeBindingOrPhysicsObserved':False})
 report={'schema':'rrp-selected73-current-vehicle-config-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'targetPIN':PIN,'sourcePlanSHA256':PLAN,'selectedModels':73,'sources':sources,'freshSmallConfigBytesRead':total,'filesPresentInCurrentPlan':names,'models':models,
 'summary':{'IDESelectedRows':len(vehicleRows),'modelCountWithIDE':sum(bool(m['currentIDE'])for m in models),'typeCountsByPath':{p:dict(collections.Counter(r['type']for r in vehicleRows if r['path']==p))for p in sorted({r['path']for r in vehicleRows})},'selectedModelsWithMatchingHandlingRecord':sum(bool(m['matchingHandlingRecords'])for m in models)},
 'limits':['Only current target/source-plan small files and selected numeric IDE/handling key matches are read. Large source archives are not rehashed or extracted.',
 'IDE type and handling key are declarative metadata. Native implicit preload/override hooks are qualified elsewhere, not actual phone activation here.',
 'Handling numeric fields and special-record prefixes are retained without assigning unqualified physics meanings. A name match does not prove correct donor physics.',
 'No Game/server/vehicle creation, settings, cache content or production changes.'],
 'inputPins':[pin(table),pin(Path(__file__))]}
 p=OUT/'vehicle-config.json';p.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'files':len(sources),'bytes':total,'summary':report['summary']}))
if __name__=='__main__':main()
