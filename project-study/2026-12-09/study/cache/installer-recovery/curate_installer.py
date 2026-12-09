"""Compact installer/source/receipt contract; distinguish each proof boundary."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
OUT=Path(__file__).resolve().parent;W=OUT.parents[4];STUDY=OUT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return json.loads((OUT/name).read_text('utf8'))
def pin(path,needles=()):
 raw=path.read_bytes();lines=raw.decode('utf8').splitlines();anchors=[]
 for token in needles:
  hits=[i+1 for i,line in enumerate(lines)if token in line];assert hits,(path.name,token)
  anchors.append({'literal':token,'lines':hits})
 return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
def main():
 data=read('installer-evidence-raw.json');write=read('write-cut-fixtures.json');journal=read('journal-cut-fixtures.json')
 assert write['passed']and write['totalCases']==8 and journal['passed']and len(journal['cases'])==5
 assert data['sourcePlanMatchesTargetMetadata']['pathSizeSHA256Equal']
 methods={}
 calls={'prepare','targets','bases','archiveReserve','cacheRoot','atomicText','recover','recoverLegacy','findWake','matches','copyChecked',
        'installRequired','initializeLocalDefaults','applyGraphics','writeVerified','materialize','stock','connect','safeFile','checkCancelled',
        'isExternalStorageManager','checkSelfPermission','requestPermissions','startActivity','startActivityForResult','takePersistableUriPermission',
        'getExternalStorageDirectory','getDeclaredField','getCanonicalFile','getCanonicalPath','getAbsoluteFile','getFilesDir','getCacheDir','getAvailableBytes',
        'renameTo','delete','sync','move','read','write','getResponseCode','getHeaderField','setRequestProperty','disconnect',
        'get','set','compareAndSet','isInterrupted','interrupted','interrupt','cancel','submit','execute','shutdown','shutdownNow','runOnUiThread',
        'ownsPreparation','acceptsPreparation','postPreparation','postPreparationCancelled','finishPreparationCancelled','requestPreparationCancellation',
        'preflightHookEngine','launchGame','isFinishing','isDestroyed','forName','invoke','hasStorage','play'}
 fieldNames={'activePreparation','preparationGeneration','preparationFuture','readyRoot','sourceTree','destroyed','busy',
             'state','cancelRequested','recoveryFailure','generation','GAME_PATH','PIN','LOCAL','SIGNATURE'}
 def method(cls,name,proto=None):
  c=data['classes'][cls];selected=[m for m in c['methods']if m['method']['name']==name and(proto is None or m['method']['prototype']==proto)]
  assert len(selected)==1,(cls,name,proto);m=selected[0]
  refs=[v for v in m['references']if'invoke'in v and v['invoke']['name']in calls or'field'in v and v['field']['name']in fieldNames]
  return {'DEX':c['DEX'],'class':cls,'method':name,'prototype':m['method']['prototype'],'codeOffset':m['codeOffset'],
          'codeWordsSHA256':m['codeWordsSHA256'],'header':m['header'],'selectedReferences':refs}
 gate='Lcom/russiarp/unified/CacheGate;';backend='Lcom/russiarp/unified/BackendBridge;';launcher='Lcom/russiarp/unified/LauncherActivity;'
 for name in('targets','prepare','atomicText','recover','recoverLegacy','copyChecked','findWake','resolve','matches','bases','archiveReserve','at','validPath'):
  methods['gate.'+name]=method(gate,name)
 for name in('cacheRoot','writeVerified','stock','connect','installRequired','launchGame','preflightHookEngine','materialize','initializeLocalDefaults','applyGraphics'):
  methods['backend.'+name]=method(backend,name)
 for name in('hasStorage','requestStorage','selectSource','onActivityResult','prepareCache','ownsPreparation','acceptsPreparation','postPreparation',
             'postPreparationCancelled','finishPreparationCancelled','requestPreparationCancellation','cancelPreparation','play','report','alive','onDestroy','onResume'):
  methods['launcher.'+name]=method(launcher,name)
 methods['settings.root']=method('Lblackrussia/online/Settings;','<clinit>')
 methods['limitedInput.singleRead']=method(backend[:-1]+'$LimitedInputStream;','read','()I')
 methods['limitedInput.bulkRead']=method(backend[:-1]+'$LimitedInputStream;','read','([BII)I')
 sourcePins={Path(row['path']).name:pin(W/row['path'])for row in data['sourcePins']}
 sourcePins['CacheGate.java']=pin(W/sourcePins['CacheGate.java']['path'],('private static final String PIN','a.length()==313','private static void atomicText',
   'private static void recover(','private static void recoverLegacy','synchronized File prepare','sourceTree==null?null:findWake','j.put("phase","prepared")',
   'dest.renameTo(old)','src.renameTo(dest)','j.put("phase","committed")','atomicText(ready','Thread.interrupted()'))
 sourcePins['BackendBridge.java']=pin(W/sourcePins['BackendBridge.java']['path'],('public static File cacheRoot','private static void writeVerified','Files.move(temporary.toPath(), target.toPath()',
   'connection.getResponseCode() != 206','public static void installRequired','public static void launchGame','preflightHookEngine(loader)','Class.forName("com.russiarp.render.RenderGameActivity", false',
   'activity.startActivity(intent)'))
 sourcePins['LauncherActivity.java']=pin(W/sourcePins['LauncherActivity.java']['path'],('private boolean hasStorage','ACTION_OPEN_DOCUMENT_TREE','takePersistableUriPermission',
   'private void prepareCache','CacheGate.prepare','readyRoot=root','private boolean ownsPreparation','private void requestPreparationCancellation','task.cancel(!queued)',
   'private void play','protected void onDestroy'))
 gateText=(W/sourcePins['CacheGate.java']['path']).read_text('utf8')
 local=re.findall(r'"([^"\n]+)"',re.search(r'LOCAL\s*=.*?Arrays\.asList\((.*?)\)\)',gateText,re.S).group(1));assert len(local)==11
 pinValue=re.search(r'String PIN = "([0-9a-f]{64})"',gateText).group(1)
 assert data['assets']['unified/target-manifest.json']['sha256']==pinValue
 manifest=json.loads((STUDY/'ui/apk-inventory.json').read_text('utf8'))['manifest']
 sdk=next(row['attributes']for row in manifest['events']if row['tag']=='uses-sdk')
 permissions=[row['attributes']for row in manifest['events']if row['tag']=='uses-permission'and any(t in row['attributes'].get('name','')for t in('STORAGE','MEDIA'))]
 assert any(row['name']=='android.permission.MANAGE_EXTERNAL_STORAGE'for row in permissions)
 native=json.loads((STUDY/'ui/bootstrap/bootstrap-contract.json').read_text('utf8'))
 assert native['storageRoot']['literal']=='/storage/emulated/0/RMLT/'
 external=[
  ('https://developer.android.com/training/data-storage/manage-all-files','All-files access is distinct from SAF; direct shared-storage access has exclusions.'),
  ('https://developer.android.com/training/data-storage/shared/documents-files','Tree/read/persistable grants, provider metadata and restrictions; grants can become invalid.'),
  ('https://developer.android.com/about/versions/11/privacy/storage','target>=30 ignores requestLegacyExternalStorage; scoped-storage changes.'),
  ('https://developer.android.com/reference/android/os/Environment#getExternalStorageDirectory()','Storage may be unavailable; per-user isolation and primary volume semantics.'),
  ('https://developer.android.com/reference/java/io/File#renameTo(java.io.File)','Permissions, same mount and checked return value; no complete power-loss protocol certification.'),
  ('https://developer.android.com/reference/java/io/FileDescriptor#sync()','Sync applies to downstream buffers of the descriptor; not a global transaction.'),
  ('https://developer.android.com/reference/android/util/AtomicFile','Reference comparison only: caller must supply threading protection; current helper is custom atomicText.'),
  ('https://developer.android.com/guide/components/activities/process-lifecycle','System controls process lifetime; background thread is not a persistent work guarantee.')]
 report={'schema':'rrp-current-installer-recovery-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'research-complete-readonly',
         'APK':'outputs/RUSSIA-RP-2.4.3.apk','currentDEX':data['DEX'],
         'counts':{'selectedClasses':len(data['classes']),'selectedMethods':sum(len(c['methods'])for c in data['classes'].values()),
                   'curatedMethodPins':len(methods),'targetRows':313,'freshSourcePins':len(sourcePins),'newWriteCutCases':8,'newJournalCutCases':5},
         'catalog':{'PIN':pinValue,'hashKind':'SHA-256 of exact embedded raw target manifest; not an independent publisher signature or secret.',
                    'assets':data['assets'],'sourcePlanMatchesTargetMetadata':data['sourcePlanMatchesTargetMetadata'],'LOCALExcludedPaths':local},
         'sourceLineage':data['sourceLineage'],
         'storage':{'manifestSHA256':manifest['sha256'],'SDK':sdk,'permissionDeclarations':permissions,
                    'source':'SAF tree with persisted READ only; cache signature lookup, bounded provider traversal, per-file target/base hash checks.',
                    'destination':'Settings.GAME_PATH -> canonical BackendBridge.cacheRoot -> exact canonical Environment/RMLT check.',
                    'SettingsWordOffsets':['@0073','@007a','@0083'],
                    'nativeRoot':native['storageRoot']['literal'],'nativeRootProof':data['nativeRootAuthority'],
                    'profileLimit':'Java per-user Environment and native hardcoded user0 are separate. Secondary/work/clone profiles are not certified by the Java root gate.',
                    'permissionLimit':'SAF URI permission does not replace direct-path RMLT access; storage state/free space and grants can change.',
                    'staleSourceURI':'Non-null sourceTree is resolved before installed-file scan; invalid retained URI can stop prepare even when installed files exist.'},
         'transaction':{'serialization':'static synchronized prepare inside process/class loader; no interprocess file lock established.',
                        'stage':'.RMLT-rrp-stage-'+pinValue[:12],'backup':'.RMLT-rrp-backup-'+pinValue[:12],
                        'journal':'activity.filesDir/unified-cache-journal.json','readyMarker':'root/.rrp-cache-ready-v1 contains PIN plus newline',
                        'order':['Verify target PIN and source metadata','Recover known legacy/current journal','Validate installed/staged/base files','Materialize and hash all needed stage files',
                                 'Write prepared journal for needed paths/hadOld','Move old root files to backup, stage files to root','Rehash all313 root files','Initialize local defaults and apply graphics',
                                 'Write committed journal','Write ready marker','Delete backups and journal','Return root to active launcher job'],
                        'preparedRecovery':'Reverse operations; restore backup, or remove new-only root file only if matching expected target. Missing backup for hadOld=true is left as already unchanged/restored.',
                        'committedRecovery':'Keep root and clean remaining backups. Subsequent prepare still rechecks target files.',
                        'notRolledBack':['LOCAL defaults and graphics profile','preferences','download archives','unknown outside files'],
                        'durabilityLimit':'File fd.sync and checked rename are present; directory sync/whole-filesystem power-loss proof is not established.'},
         'lifecycle':{'jobStates':{'QUEUED':0,'RUNNING':1,'FINISHED':2,'CANCELLED_BEFORE_START':3},
                      'ownership':'active job identity + generation + destroyed/cancelRequested and Activity-state checks gate UI delivery.',
                      'cancel':'Queued CAS prevents I/O; running cancel requests one interrupt. Activation catch clears flag for recovery and restores it afterwards.',
                      'completion':'Cancelled UI waits for terminal job state. Ordinary success can post after prepare returns; this is not a thread join.',
                      'processDeath':'onDestroy/finally are not a persistent job guarantee; next explicit prepare recovers journal and revalidates stage.',
                      'readyRoot':'Activity memory set only after current successful prepare; not restored by reading the ready marker.'},
         'network':{'stock':'HTTPS URL with exact206/Content-Range and bounded range/decompression; output size/SHA verified.',
                    'writeVerified':'Temporary .part, bounded buffer, fd.sync, size/hash then Files.move(REPLACE_EXISTING); finally removes current temporary on ordinary exception.',
                    'resume':'Previously verified named stage files/archives may be reused. Partial random .part byte-offset resume or comprehensive orphan cleanup is not established.',
                    'limits':'No actual HTTP/GitHub availability, redirects, Android timeout/FUSE path or full install run in this pass.'},
         'launch':{'canonicalPath':'Launcher.play requires readyRoot and !busy -> BackendBridge.launchGame -> graphics/preflight/plates/settings -> non-eager RenderGameActivity class lookup -> checked UI-thread startActivity.',
                   'doesNotRepeat':['Full313 target SHA scan','target manifest PIN or ready-marker read','storage grant check'],
                   'limit':'Relies on last successful canonical launcher preparation; external changes between prepare and play are outside that result. Intent/preflight/cache readiness is not Game/scene success.'},
         'historicalReceipts':data['closedHistoricalReceipts'],
         'newFixtures':{'write':pin(OUT/'write-cut-fixtures.json'),'journal':pin(OUT/'journal-cut-fixtures.json'),
                        'scope':'8 selected pinned Backend write-helper cases and5 current-source recover multi-file state cases; no closed historical12-case rerun.',
                        'limits':['Host JVM and Windows filesystem; Android types are inert/rejecting stubs.','Process-stop fixture kills only its own child after a4-byte owned temporary write.',
                                  'Multi-file activation cuts are supplied filesystem states with3 tiny synthetic entries; no prepare/313 real payload test.',
                                  'No Android/AVD/Game/JNI/HTTP or physical power-loss/FUSE certification.']},
         'methodPins':methods,'sourcePins':sourcePins,
         'externalPrimarySources':[{'url':u,'readDate':'2026-12-09','supports':s}for u,s in external],
         'evidence':{name:pin(OUT/name)for name in('GUIDE.ru.txt','installer-index.json','installer-evidence-raw.json','installer-bytecode.txt','write-cut-fixtures.json','journal-cut-fixtures.json')},
         'limits':['No CacheGate source/product APK/DEX/cache/device permission/production mutation.',
                   'Current DEX/asset metadata is direct evidence; source compilation lineage and old ART/component tests retain their original scope.',
                   'No donor scripts executed; only owned bounded host helpers and read-only analyzers.',
                   'Native hardcoded-root proof is inherited from sealed bootstrap and assumes its hook is installed; actual Game root use is not observed.',
                   'Earlier four UI scopes remain sealed and untouched.']}
 (OUT/'installer-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'methodPins':len(methods),'sourcePins':len(sourcePins),'newCases':13,'bytes':(OUT/'installer-contract.json').stat().st_size,
                   'sha256':sha((OUT/'installer-contract.json').read_bytes())}))
if __name__=='__main__':main()
