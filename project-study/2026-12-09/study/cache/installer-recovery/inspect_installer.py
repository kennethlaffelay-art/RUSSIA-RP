"""Read exact CacheGate/launcher contracts and reuse existing proof receipts.

No donor scripts, Android classes or cache installer code are executed.
Only small ZIP metadata/assets and the two relevant DEX are read.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4];STUDY=OUT.parents[1]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
helper=load('installer_life',STUDY/'ui/gui-lifecycle/inspect_lifecycle.py')
render=load('installer_render',STUDY/'ui/gui-lifecycle/render_bytecode.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,needles=()):
 raw=path.read_bytes();lines=raw.decode('utf8').splitlines();anchors=[]
 for token in needles:
  hits=[i+1 for i,line in enumerate(lines)if token in line];assert hits,(path,token)
  anchors.append({'literal':token,'lines':hits})
 return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
def main():
 prior=json.loads((STUDY/'ui/source-provenance.json').read_text('utf8'))
 sourceNames=['CacheGate.java','BackendBridge.java','LauncherActivity.java','GraphicsSettings.java','ResourceAssets.java','GraphicsAssets.java']
 sourcePins=[]
 for name in sourceNames:
  old=next(r for r in prior['editableSources']if r['path'].endswith('/'+name));actual=pin(W/old['path']);assert actual['sha256']==old['expectedSHA256'];sourcePins.append(actual)
 sourcePins[0]=pin(W/sourcePins[0]['path'],('private static final String PIN','a.length()==313','private static void atomicText','private static void recover(','private static void recoverLegacy','synchronized File prepare','"prepared"','"committed"','atomicText(ready','sourceTree==null?null:findWake'))
 patch=W/prior['patchReport']['path'];patchData=json.loads(patch.read_text('utf8'));assert sha(patch.read_bytes())==prior['patchReport']['sha256']
 classes={};dexPins={};assets={};allSettings=[];manifestRows=None;planRows=None
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for filename in('classes.dex','classes15.dex'):
   raw=z.read(filename);d=helper.dex.Dex(raw);dexPins[filename]={'bytes':len(raw),'sha256':sha(raw)}
   if filename=='classes15.dex':assert sha(raw)==prior['currentClasses15SHA256']==patchData['candidateDEX']['sha256']
   for c in d.classes:
    n=c['name'];wanted=n.startswith(('Lcom/russiarp/unified/CacheGate','Lcom/russiarp/unified/BackendBridge'))or n in('Lblackrussia/online/Settings;',)
    launcher=n.startswith('Lcom/russiarp/unified/LauncherActivity')
    if not(wanted or launcher):continue
    methods=[]
    for m in c['methods']:
     names=('hasStorage','requestStorage','selectSource','onActivityResult','onResume','onRequestPermissionsResult','onSaveInstanceState',
            'prepareCache','ownsPreparation','acceptsPreparation','postPreparation','postPreparationCancelled','finishPreparationCancelled',
            'isRecoveryFailure','requestPreparationCancellation','cancelPreparation','play','report','alive','onDestroy','onCreate','<init>')
     if not launcher or m['name']in names or any(t in m['name']for t in('prepareCache','Preparation','lambda$play','lambda$report')):
      methods.append(helper.method_report(d,m))
    classes[n]={'DEX':filename,'super':c['super'],'fields':c['fields'],'methods':methods}
  for name in('unified/target-manifest.json','unified/source-plan.json','unified/legacy-target-manifest.json','unified/legacy-hd-target-manifest.json','unified/legacy-scene-target-manifest.json','unified/legacy-resource-target-manifest.json'):
   entry='assets/'+name;assert z.getinfo(entry).file_size<2*1024*1024;raw=z.read(entry);value=json.loads(raw)
   assets[name]={'entry':entry,'bytes':len(raw),'sha256':sha(raw),'schema':value.get('schema'),'files':len(value.get('files',[]))}
   if name=='unified/target-manifest.json':
    assert sha(raw)==patchData['newCachePIN'];assets[name]['sumTargetBytes']=sum(r['size']for r in value['files'])
    manifestRows={r['path']:(r['size'],r['sha256'])for r in value['files']};assert len(manifestRows)==313
   if name=='unified/source-plan.json':
    planRows={r['path']:(r['size'],r['sha256'])for r in value['files']};assert len(planRows)==313
    assets[name]['recipeCounts']={s:sum(r.get('recipe',{}).get('source')==s for r in value['files'])for s in sorted({r.get('recipe',{}).get('source')for r in value['files']})}
    assets[name]['archiveMetadata']={k:{field:v[field]for field in('bytes','size','sha256')if field in v}for k,v in value.get('sources',{}).items()if isinstance(v,dict)}
 receipts=[patch, W/'work/engine-upgrade-20261208/assets/client-patch/host-fixtures/report.json',W/patchData['actualARTProof']['path'],
           W/'work/resource-import-20261207/client/qa/recover-scene-report.json',W/'work/resource-import-20261207/client/qa/final-verification.json']
 closed=[]
 for path in receipts:
  value=json.loads(path.read_text('utf8'));rows=value.get('checks',value.get('probe',{}).get('checks',[]))
  if path==W/patchData['actualARTProof']['path']:assert sha(path.read_bytes())==patchData['actualARTProof']['sha256']
  for row in value.get('sourcePins',[]):
   source=W/row['path'];assert len(source.read_bytes())==row.get('size',row.get('bytes'))and sha(source.read_bytes())==row['sha256']
  passed=value.get('passed',value.get('probe',{}).get('passed',value.get('status')=='passed'))
  closed.append({**pin(path),'schema':value.get('schema'),'passed':passed,'checks':rows,
                 'APK_SHA256':value.get('APK_SHA256',value.get('gameAPK_SHA256')),
                 'GameStarted':value.get('GameStarted',value.get('targetNativeGameLoaded')),
                 'actualART':value.get('actualART',value.get('probe',{}).get('actualART')),
                 'scope':'Historical receipt reused read-only; no test rerun in this research pass.'})
 assert manifestRows==planRows,'Source-plan and target-manifest path/size/SHA metadata differ.'
 report={'schema':'rrp-current-installer-readonly-evidence-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'APK':'outputs/RUSSIA-RP-2.4.3.apk','DEX':dexPins,'classes':classes,'assets':assets,'sourcePins':sourcePins,
         'sourceLineage':{'priorProof':pin(STUDY/'ui/source-provenance.json'),'narrowPatchReceipt':pin(patch),
                          'candidateDEXByteIdentity':True,'compiledSourceLineageInherited':True,'newAPKOrDEXCompilationPerformed':False,
                          'hostFixtureCompilationsSeparate':True},
         'sourcePlanMatchesTargetMetadata':{'pathSizeSHA256Equal':True,'rows':313,'actualPayloadsRehashed':False},
         'closedHistoricalReceipts':closed,'nativeRootAuthority':pin(STUDY/'ui/bootstrap/bootstrap-contract.json'),
         'limits':['Actual current DEX/asset bytes read; selected Java bodies/references interpreted statically only.',
                   'Historical host JVM/ART/cache component tests are qualified by their original APK, source and fixture scope.',
                   'No install/prepare/Game/native/phone/network cache download or donor script execution performed.']}
 (OUT/'installer-evidence-raw.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 lines=[]
 for n,c in classes.items():
  lines.append('\nCLASS '+n+' DEX='+c['DEX'])
  for m in c['methods']:
   if m['method']['name']=='onCreate'and n=='Lcom/russiarp/unified/LauncherActivity;':continue
   lines.append('\nMETHOD '+render.sig(m['method'])+' SHA='+m['codeWordsSHA256']);lines.extend(render.render(i)for i in m['instructions'])
 (OUT/'installer-bytecode.txt').write_text('\n'.join(lines)+'\n','utf8')
 index={'DEX':dexPins,'assets':assets,'sourcePins':sourcePins,'closedHistoricalReceipts':closed,'sourcePlanMatchesTargetMetadata':report['sourcePlanMatchesTargetMetadata'],
        'methods':{n:[m['method']['name']+m['method']['prototype']for m in c['methods']]for n,c in classes.items()},'limits':report['limits']}
 (OUT/'installer-index.json').write_text(json.dumps(index,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'classes':len(classes),'methods':sum(len(c['methods'])for c in classes.values()),'currentPIN':patchData['newCachePIN'],
                   'targetRows':assets['unified/target-manifest.json']['files'],'priorReceipts':len(receipts)}))
if __name__=='__main__':main()
