"""Selected small current cache inputs and inherited same-Game receipt only.
No native constructor replay, full cache extraction or data conversion.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,math,zipfile
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):
 b=path.read_bytes();return {'path':path.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 apk=WS/'outputs/RUSSIA-RP-2.4.3.apk';cache=json.loads((WS/'work/project-study-20261209/study/cache/evidence.json').read_text('utf8'))
 with zipfile.ZipFile(apk) as z:blob=z.read('assets/unified/source-plan.json')
 assert sha(blob)==cache['cacheTarget']['sourcePlanSHA256'];plan=json.loads(blob);index={x['path']:x for x in plan['files']}
 selected=[index['data/timecyc.dat'],index['SAMP/TIMECYC.DAT']];assert all(x['size']==41301 and x['sha256']=='732ae65e51b8866221bce501203f993826f76fa1990bc2e86248f51dd1ef0e26' and x['recipe']['source']=='channel20' for x in selected)
 archive=WS/'work/unified-launch-20261206/cache/downloads/channel20-aec496b553b3528483d9dea231440bc861a9c910588d99de20c67b0b5afbbe5c.zip';archivepin=pin(archive);assert archivepin['sha256']=='aec496b553b3528483d9dea231440bc861a9c910588d99de20c67b0b5afbbe5c'
 bodies=[]
 with zipfile.ZipFile(archive) as z:
  for row in selected:
   b=z.read(row['recipe']['member']);assert (len(b),sha(b))==(row['size'],row['sha256']);bodies.append(b)
 assert bodies[0]==bodies[1]
 local=WS/'work/unified-launch-20261206/cache/materialized-g20-r2/data/timecyc.dat';lp=pin(local);assert (lp['bytes'],lp['sha256'])==(selected[0]['size'],selected[0]['sha256'])
 rows=[];comments=0
 for ordinal,line in enumerate(bodies[0].decode('ascii').splitlines(),1):
  line=line.strip()
  if not line:continue
  if line.startswith('//'):comments+=1;continue
  values=[float(x) for x in line.split()];assert all(math.isfinite(x) for x in values);rows.append((ordinal,values))
 assert len(rows)==184 and all(len(v)==52 for _,v in rows)
 receiptpath=WS/'work/engine-upgrade-20261208/lighting/sky-research/timecycle-field-verification.json';receiptpin=pin(receiptpath);receipt=json.loads(receiptpath.read_text('utf8'));assert receipt['passed'] and receipt['syntheticTablesOnly'] and not receipt['actualAndroidGameExecuted'] and receipt['hooksInstalled']==0
 current=json.loads((OUT/'native-inventory.json').read_text('utf8'));projections=[]
 for abi,old in receipt['abis'].items():
  now=next(x for x in current['libraries'] if x['APKMember']=='lib/'+abi+'/libGame.so');assert now['sha256']==old['gameSHA256']
  fields=[{'symbol':x['symbol'],'arrayBytes':x['arrayBytes'],'sourceType':x['sourceType'],'outputType':x['fieldType']} for x in old['fields']]
  assert len(fields)==12 and all(x['arrayBytes']==184 and x['sourceType']=='uint8' and x['outputType']=='uint16' for x in fields)
  projections.append({'ABI':abi,'currentGameSHA256':now['sha256'],'sameGameMemberAsHistoricalFixture':True,'inheritedSyntheticCases':len(old['cases']),'constructorSymbol':old['constructor']['name'],'currentColourObjectBytes':old['exportedCurrentColourObject']['size'],'selectedColourFields':fields,'historicalIndexFormula':old['flatIndexFormula'],'fullObjectLayoutQualified':False,'fixtureReplayedNow':False})
 result={'schema':'rrp-world-environment-current-timecycle-inputs-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'small_cache_inputs_and_same_Game_receipt_projection','APKSourcePlan':{'member':'assets/unified/source-plan.json','sha256':sha(blob),'files':len(plan['files']),'generation':cache['cacheTarget']['generation'],'PIN':cache['cacheTarget']['PIN'],'wholeAPKHashInherited':True},'targetTimecycleRows':selected,'sourceArchive':archivepin,'materializedWitness':lp,'contentStatistics':{'dataRows':len(rows),'tokensPerDataRow':52,'commentLines':comments,'allTokensFiniteNumeric':True,'bothTargetPathsByteIdentical':True},'inheritedNativeFieldReceipt':receiptpin,'nativeFieldProjection':projections,'limits':['Source-plan target plus exact recipe bytes, not installed phone data or active loader priority.','184 rows with52 numeric tokens is content structure, not a proof all52 loader columns or ranges are semantically correct.','Historical constructor fixtures share exact current Game member hashes; the historical full APK hash is not current and is not promoted.','The inherited fixture covers12 selected sky/sun fields and table-index samples, not all220 object bytes, interpolation or rendered frame.','Raw hour0..23 differs from constructor table hourIndex0..7; the eight native time-bin clock boundaries are not qualified here.','No Game/native/VM/GPU/network or full cache extraction; no binary/text asset copy exported.']}
 (OUT/'timecycle-current-inputs.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'targetPaths':2,'rowCount':len(rows),'tokensPerRow':52,'inheritedMatchingGameABIs':len(projections),'nativeFixtureReplayed':False}))
if __name__=='__main__':main()
