"""Compact bank-policy result, current manifest projection and small raw splits."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;WS=OUT.parents[5]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}

def main():
 gp=OUT/'proof-v1.json';mp=OUT/'mp-selector-proof-v1.json';game=json.loads(gp.read_text('utf8'));multi=json.loads(mp.read_text('utf8'))
 for doc in(game,multi):
  for item in doc['dependencies']:assert sha((WS/item['path']).read_bytes())==item['sha256']
 cases={'schema':'rrp-MP-selector-case-extract-v1','sourceRaw':pin(mp),'ABIs':{a:{k:v for k,v in b.items()if k!='staticInventory'}for a,b in multi['ABIs'].items()}}
 static={'schema':'rrp-MP-selector-static-extract-v1','sourceRaw':pin(mp),'ABIs':{a:b['staticInventory']for a,b in multi['ABIs'].items()}}
 for name,obj in(('mp-selector-cases-v1.json',cases),('mp-selector-static-v1.json',static)):(OUT/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  rawtarget=apk.read('assets/unified/target-manifest.json');rawplan=apk.read('assets/unified/source-plan.json');targets={r['path']:r for r in json.loads(rawtarget)['files']};plan={r['path']:r for r in json.loads(rawplan)['files']}
  cfg='loader/texdbs.cfg';entry='assets/'+plan[cfg]['recipe']['androidAsset'];rawcfg=apk.read(entry);assert len(rawcfg)==targets[cfg]['size']and sha(rawcfg)==targets[cfg]['sha256']
  names=[line.split('#',1)[0].strip()for line in rawcfg.decode('ascii').splitlines()if line.split('#',1)[0].strip()]
 records=multi['ABIs']['arm64-v8a']['cases'];bycase={(tuple(r['capsDXT_ATC_PVR']),tuple(r['availableDXT_ETC_PVR']),r['requestedFormat']):r['selectedFormat']for r in records};projected=[]
 for name in names:
  fields={};allbank=[path for path in targets if path.casefold().startswith(('texdb/'+name+'/').casefold())]
  for suffix in('dxt','etc','pvr'):
   members=[path for path in allbank if('.'+suffix+'.')in path.lower()];fields[suffix]={'anyDeclaredMember':bool(members),'declaredMembers':members,'DAT':any(path.lower().endswith('.'+suffix+'.dat')for path in members),'TMB':any(path.lower().endswith('.'+suffix+'.tmb')for path in members),'TOC':any(path.lower().endswith('.'+suffix+'.toc')for path in members),'exactLogicalDirectoryCase':all(path.startswith('texdb/'+name+'/')for path in members)}
  avail=tuple(int(fields[s]['anyDeclaredMember'])for s in('dxt','etc','pvr'));outputs=[]
  for caps in((0,0,0),(0,1,0),(1,0,0),(0,0,1),(1,1,1)):
   outputs.append({'capsDXT_ATC_PVR':list(caps),'selectedFormat':bycase.get((caps,avail,1))})
  projected.append({'bank':name,'manifestCodecMembers':fields,'availabilityFixtureFromManifestOnly':list(avail),'predictedMPRequested1Outcomes':outputs,'physicalDirectoryOrSaaArchiveVerified':False})
 rows={}
 for abi,b in game['ABIs'].items():
  tmb=[r for r in b['suffixConstructionFixtures']if r['nativeFunction'].endswith('LoadThumbsE21TextureDatabaseFormatb')]
  paths=[]
  for r in tmb:
   events=[v for v in r['events']if v.get('boundary')=='_ZN15TextureDatabase12LoadDataFileEPKcR8TDBArrayI23TextureListingContainerE'];paths.append({'enum':r['formatEnum'],'constructedTMBPath':events[0]['path']if events else None,'formatBoundaryEvents':r['events']})
  mb=multi['ABIs'][abi];renderer=mb['staticInventory']['functions']['_ZN5CGame20InitialiseRenderWareEv'];rows[abi]={'GameSHA256':b['GameSHA256'],'MPSHA256':mb['MPSHA256'],'actualGameAutoCases':8,'actualExplicitCases':6,'nativeSuffixCases':12,'actualMPSliceCases':224,'MPCallerEnum1Calls':[c for c in renderer['relevantCalls']if c.get('symbol')=='_ZN22TextureDatabaseRuntime4LoadEPKcb21TextureDatabaseFormat'],'GameAutoPriority':'PVRTC first, then DXT|ATC, then ETC; enum6 is auto.','MPSelectorRole':'Post-filesystem native decision slice adjusts requested enum using controlled DXT/ETC/PVR availability and Game-base-relative RQCaps. It is not the same policy as the bare Game auto selector.','suffixMap':paths,'alreadyLoadedExactNameReturnsOldObject':True,'logicalBankNameIsCaseSensitive':True,'GameCapsOffsetUsedByMP':mb['GameCapsRelativeOffset']}
 result={'schema':'rrp-bank-selection-curated-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed-study-with-scoped-limits','GLDriverOrAndroidGameExecuted':False,'productionModified':False,'earlierSealedReportsModified':False,'ABIs':rows,'currentCFGAndManifestProjection':{'targetManifestSHA256':sha(rawtarget),'sourcePlanSHA256':sha(rawplan),'CFGAsset':entry,'CFGSHA256':sha(rawcfg),'banks':projected},'facts':['MP CGame render-ware initialization has explicit format1 at CFG bank loader callsites on both ABIs; actual installation/execution of its hook remains separate.','MP Load includes file/CSaaArchive availability fallback and reads actual Game-base-relative capability layout; its exported MP RQCaps copy is not the selector source.','MP CreateRaster proxy tailcalls the exact Game raster producer used by earlier sealed chain: code hashes and ABI offsets are pinned in static evidence.','Calling Game Load with an already loaded exact bank name returns the same object before the new format is applied; changing requested format alone is not a bank migration.','Native logical registry name comparison is case-sensitive, separate from filesystem aliases/redirects.'],'canonicalEvidence':[pin(gp),pin(OUT/'mp-selector-cases-v1.json'),pin(OUT/'mp-selector-static-v1.json')],'largeRawEvidence':[{**pin(mp),'archiveOnlyRecommended':True,'reason':'Combined raw544KB split into smaller static and case artifacts above; preserve original digest/history.'}],'limits':['No full MP file-availability probe or CSaaArchive is executed. MP slice boolean inputs are controlled; current manifest projection does not inspect phone filesystem, extra files or active namespace.','Suffix formatting is explicitly modeled at a %s-only boundary, including the recorded ARM32 local helper; actual caller format-string selection and passing execute unchanged.','No active hook/driver/context, texture bank contents, scene or visual result is established.','Target completeness/native parsing, per-record codec and physical GPU support remain distinct from bank suffix selection.'],'curatorSHA256':sha(Path(__file__).read_bytes())}
 p=OUT/'curated.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'curatedBytes':p.stat().st_size,'curatedSHA256':sha(p.read_bytes()),'splitSizes':{n:(OUT/n).stat().st_size for n in('mp-selector-cases-v1.json','mp-selector-static-v1.json')},'manifestBankCount':len(projected),'donorBankOutcomes':[{k:v for k,v in r.items()if k in('bank','availabilityFixtureFromManifestOnly','predictedMPRequested1Outcomes')}for r in projected if r['bank'].startswith('loader_')]}),flush=True)
if __name__=='__main__':main()
