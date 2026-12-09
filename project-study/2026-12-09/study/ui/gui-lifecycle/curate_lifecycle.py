"""Produce a compact, explicitly scoped GUI lifecycle contract and source pins."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return json.loads((OUT/name).read_text('utf8'))
def pin(path,needles=()):
    raw=path.read_bytes();lines=raw.decode('utf8').splitlines();anchors=[]
    for token in needles:
        hits=[i+1 for i,line in enumerate(lines)if token in line];assert hits,(path,token)
        anchors.append({'literal':token,'lines':hits[:20]})
    return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
GUI='Lcom/wn/blackrussia/game/GUIManager;';BASE='Lcom/wn/blackrussia/game/ui/NativeGui;';BAG='Lcom/russiarp/inventory/BagWindow;';MODELS='Lcom/russiarp/inventory/InventoryModels;'
def main():
    data=read('current-lifecycle-bytecode.json');lineage=read('lifecycle-lineage.json');fixtures=read('dispatch-fixtures.json')
    firstPass=json.loads((OUT.parent/'apk-inventory.json').read_text('utf8'))
    assert lineage['status']=='passed'and fixtures['passed']and fixtures['fixtures']==23
    assert fixtures['inputSHA256']==sha((OUT/'current-lifecycle-bytecode.json').read_bytes())
    def method(cls,name,proto=None):
        selected=[m for m in data['classes'][cls]['methods']if m['method']['name']==name and(proto is None or m['method']['prototype']==proto)]
        assert len(selected)==1,(cls,name,proto)
        m=selected[0]
        refs=[]
        for r in m['references']:
            call=r.get('invoke');field=r.get('field')
            if call and(call['class'].startswith(('Landroid/','Lcom/wn/blackrussia/game/','Lcom/russiarp/inventory/'))or call['class']in('Ljava/lang/Class;','Ljava/util/Map;','Ljava/util/Collection;','Ljava/util/HashMap;','Ljava/util/concurrent/ExecutorService;')):refs.append(r)
            elif field and field['name']in('destroyed','ownUiId','finished','closed','instances','forcedHidden','constructingId','hiddenHud','hiddenChat','pageReady','web','mInventoryWindow','refresh','handler'):refs.append(r)
        return {'DEX':data['classes'][cls]['DEX'],'class':cls,'method':name,'prototype':m['method']['prototype'],
                'codeOffset':m['codeOffset'],'codeWordsSHA256':m['codeWordsSHA256'],'header':m['header'],'selectedReferences':refs}
    refs={}
    for name in('receiveUiPacket','receiveUiPacket$lambda$3','getInstance','deleteIfExists','deleteFromList','handleBackPressed','consumeConstructingId'):
        refs['manager.'+name]=method(GUI,name)
    for name in('<clinit>','_init_$lambda$0','destroy','destroy$lambda$1','getUiId','reopen$lambda$4','toggle$lambda$2','sendPacket'):
        refs['base.'+name]=method(BASE,name)
    refs['base.ownIdCapture']=method(BASE,'<init>','(Lkotlin/reflect/KClass;ZZZ)V')
    refs['base.flagDefaults']=method(BASE,'<init>','(Lkotlin/reflect/KClass;ZZZILkotlin/jvm/internal/DefaultConstructorMarker;)V')
    refs['base.applyInterfaceState']=method(BASE[:-1]+'$Companion;','applyInterfaceState')
    for name in('open','present','replace','respond','section','release','flushModels','lambda$present$1$com-russiarp-inventory-BagWindow','lambda$present$2$com-russiarp-inventory-BagWindow'):
        refs['inventory.'+name]=method(BAG,name)
    original='Lcom/wn/blackrussia/game/ui/BrDialogWindow;'
    for name in('close','sendResponse'):
        refs['originalDialog.'+name]=method(original,name)
    refs['originalDialog.showClassic']=method(original,'show','(IILjava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V')
    for name in('request','close'):
        refs['models.'+name]=method(MODELS,name)
    refs['models.workerCallback']=method(MODELS[:-1]+'$1;','lambda$setImageBitmap$1$com-russiarp-inventory-InventoryModels$1')
    refs['models.mainCallback']=method(MODELS[:-1]+'$1;','lambda$setImageBitmap$0$com-russiarp-inventory-InventoryModels$1')
    entity='Lcom/wn/blackrussia/game/ui/util/EntitySnaps;'
    for name in('setToImageView','setToImageView$lambda$2','clear','load'):
        refs['snapshot.'+name]=method(entity,name)
    refs['players.destroy']=method('Lcom/wn/blackrussia/game/ui/BrPlayersList;','destroy')
    refs['players.refresh']=method('Lcom/wn/blackrussia/game/ui/BrPlayersList$refresh$1;','run')
    for name in('destroy','clearStatusForAllMenu','stepDiagnostic'):
        refs['tuning.'+name]=method('Lcom/wn/blackrussia/game/ui/tuning/BrTuning;',name)
    refs['donate.closeWindow']=method('Lcom/wn/blackrussia/game/ui/donate/BrDonate;','closeWindow')
    for name in('onPause','onResume','onDestroy'):
        refs['activity.'+name]=method('Lcom/wn/blackrussia/game/Multiplayer;',name)
    sourceRoot=W/'work/resource-import-20261207/client/src/main/java/com/russiarp'
    sourcePins={
        'controller':pin(sourceRoot/'interfacebridge/RussiaDialogController.java',('WeakReference<Activity>','Handler main','volatile boolean destroyed','main.post','generation!=token','current!=model','void dispose','host.sendResponse')),
        'model':pin(sourceRoot/'interfacebridge/DialogModel.java',('AtomicBoolean','retire()','Response response')),
        'adapter':pin(sourceRoot/'render/RenderGameActivity.java',('dialogsDestroyed','retireOriginalDialog','oldDialogs.dispose','super.onDestroy')),
        'catalog':pin(sourceRoot/'catalog/CatalogImages.java',('Looper.myLooper()!=Looper.getMainLooper()','WeakReference<ImageView>','getTag(SNAP_MODEL_TAG_ID)!=token','ThreadLocal<Boolean>','previousTag'))}
    report={'schema':'rrp-current-gui-lifecycle-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'research-complete-readonly',
            'artifact':'outputs/RUSSIA-RP-2.4.3.apk','currentDEXSHA256':data['DEX'],
            'artifactIdentity':{'expectedFullAPKSHA256':firstPass['APKExpectedSHA256'],
                                'wholeAPKRehashedInThisPass':False,'DEXEntriesFreshlyRead':True,
                                'inheritedManifestSHA256':firstPass['manifest']['sha256'],
                                'inheritedIdentitySource':pin(OUT.parent/'apk-inventory.json')},
            'counts':{'selectedClasses':len(data['classes']),'selectedMethods':sum(len(c['methods'])for c in data['classes'].values()),
                      'normalizedCurrentVsReferenceMethods':len(lineage['comparisons']),'finiteInterpreterFixtures':fixtures['fixtures']},
            'corePath':'native callback → GUIManager.receiveUiPacket → Activity.runOnUiThread → captured Runnable → factory/NativeGui',
            'actionsServerToClient':[
                {'action':-2,'effect':'deleteIfExists; no construction'},
                {'action':-1,'effect':'remove forcedHidden; getInstance; reopen'},
                {'action':-3,'effect':'remove forcedHidden; getInstance; toggle(true)'},
                {'action':-4,'effect':'add forcedHidden; getInstance; toggle(false)'},
                {'action':-6,'effect':'getInstance; bringToTop'},
                {'action':'other including0/-5','effect':'getInstance; receivePacket(action,json)'}],
            'closeClientToServer':{'base':'after setting destroyed=true, sends action-5 and{} before removing View/map entry',
                                   'applicationCloseExample':'BrDonate closeWindow sends action0 JSON t=9, then base destroy',
                                   'directionWarning':'Incoming server action-5 is forwarded, not manager DESTROY.'},
            'constructorRoutes':read('constructor-state.json')['routes'],
            'backClosablePriority':[22,25,27,28],'backCondition':'instances contains ID; not visibility or z-order',
            'ids':read('ui-resource-ids.json')['constants'],
            'guardCoverage':[
                {'scope':'modern dispatcher','present':['UI-thread marshalling','constructingId save/restore','registered factory/null fallback'],
                 'notEstablished':['Activity epoch/destroy check in dispatch Runnable','cancellation of old dispatch posts','all native callback threads/process lifetime']},
                {'scope':'NativeGui','present':['ownUiId capture','idempotent base destroy','HUD/chat counters','forcedHidden','parent membership before reopen'],
                 'notEstablished':['universal guard on init/toggle/reopen/bringToTop/sendPacket','per-Activity refresh of static frames/inflater','subclass effects being once-only']},
                {'scope':'source classic dialog','present':['main Looper','volatile destroyed','Activity state checks','generation/model/window checks','AtomicBoolean response'],
                 'notEstablished':['WeakReference alone guarantees no retention; Host captures outer Activity','network/game-session epoch across server packets']},
                {'scope':'inventory','present':['fixed dialog29560','finished before replacement/dismiss','index bounds','volatile model closed','worker and main rechecks','pending/pageReady checks','tag clear/encoder shutdown/main WebView destroy'],
                 'notEstablished':['Activity.onDestroy always reaches inventory replacement/release','all cold native snapshot results reach detached proxy ImageView','actual UI/resource lookup success on phone']},
                {'scope':'feature cleanup','present':['players refresh5000ms removed on destroy','tuning feature cleanup before base destroy','donate app close before lifecycle close'],
                 'notEstablished':['all tuning delayed callbacks cancelled on destroy','all child layouts/overrides audited']}],
            'snapshotContract':{'tag':'snap_model_tag0x7f090417: native Long snapshot key; source catalog uses unique request token on its approved tile only',
                                'lateResult':'native callback posts to ImageView, then compares tag before bitmap apply; close clears tag',
                                'coldVsCached':'cached load applies directly; new result relies on View.post attachment/scheduling',
                                'detachedTargetQuestion':'InventoryModels creates proxy ImageViews; attachment not found in inspected Java path. AOSP View.post may defer until attach; actual GPU/phone delivery untested.'},
            'inventoryWeb':read('inventory-web-contract.json'),
            'inventoryResourceLookup':{'method':'inventory.present','names':['brHudMoney','brHudRoot'],
                                       'lookupPackage':'Multiplayer.getPackageName()','compiledResourcePackage':'com.russiarp.hudx',
                                       'zeroResult':'No numeric-ID fallback in present: cash uses empty string, HUD alpha work skipped when lookup returns0.',
                                       'wordOffsetRanges':['@0014-@003d','@0145-@0166'],
                                       'limit':'Runtime getIdentifier result on phone not executed; not an observed missing cash/HUD defect.'},
            'sourceAvailability':'Five relevant owned source pins rechecked; BagWindow/InventoryModels are preserved classes8 binary path, not part of the15 verified editable Java adapter sources.',
            'schedulerFixture':{'actualInputBound':fixtures['inputSHA256'],'cases':fixtures['fixtures'],
                                'conclusion':'Android inline-on-UI preserves nested destroy-before-create. A hypothetical always-post scheduler loses the map entry after reopen in the bounded instance-map fixture; not a current Android bug or observed View outcome.',
                                'limits':'No Android scheduler, UI inflation, factory constructor, real View/Companion/JNI or Game execution.'},
            'sources':sourcePins,
            'evidence':{name:pin(OUT/name)for name in('GUIDE.ru.txt','current-lifecycle-bytecode.json','class-method-index.json','lifecycle-lineage.json','selected-bytecode.txt','constructor-state.json','ui-resource-ids.json','dispatch-fixtures.json','inventory-web-contract.json')},
            'methodPins':refs,
            'externalPrimarySources':[
                {'url':'https://developer.android.com/reference/android/app/Activity#runOnUiThread(java.lang.Runnable)','readDate':'2026-12-09','supports':'Already-UI calls inline; otherwise event queue.'},
                {'url':'https://developer.android.com/reference/android/os/Handler','readDate':'2026-12-09','supports':'Explicit Looper, post result versus delivery, cancellation/token/flag semantics.'},
                {'url':'https://developer.android.com/guide/components/activities/activity-lifecycle','readDate':'2026-12-09','supports':'Activity state and process/window lifecycle distinctions.'},
                {'url':'https://developer.android.com/reference/android/webkit/WebView','readDate':'2026-12-09','supports':'evaluateJavascript UI ownership; remove from view system before destroy; no later use.'},
                {'url':'https://android.googlesource.com/platform/frameworks/base/+/965fa697c96d00ec16847adcd4e0618844cddd2c/core/java/android/view/View.java','readDate':'2026-12-09','supports':'Fixed AOSP source: detached View.post stores work for attachment; not proof for every vendor ROM.'},
                {'url':'https://developer.android.com/guide/components/processes-and-threads','readDate':'2026-12-09','supports':'Main-thread UI ownership and process distinctions.'},
                {'url':'https://developer.android.com/reference/android/content/res/Resources#getIdentifier(java.lang.String,java.lang.String,java.lang.String)','readDate':'2026-12-09','supports':'Name/type/default-package lookup and0 when matching resource is absent.'}],
            'limits':['No APK/DEX/native/cache/server changes or deployment; sealed earlier UI/bootstrap evidence untouched.',
                      'No real Activity/Game/AVD/WebView/server interaction, performance, leak or crash observation.',
                      'Native JNI producer thread/timing, lower-super process termination and EGL bootstrap are outside this scope.',
                      'Finite interpreter covers listed method branches with strict opcode/call budgets; reflection/View/native receivers stubbed as documented.',
                      'No complete feature JSON/business schema or billing integration established.',
                      'Resource namespace mismatch and detached snapshot path are targeted validation questions, not asserted observed defects.']}
    (OUT/'gui-lifecycle-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({'methodPins':len(refs),'normalizedMethods':len(lineage['comparisons']),'contractBytes':(OUT/'gui-lifecycle-contract.json').stat().st_size,'contractSHA256':sha((OUT/'gui-lifecycle-contract.json').read_bytes())}))
if __name__=='__main__':main()
