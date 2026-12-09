"""Create a compact, qualified resource/snapshot contract with reproducible pins."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return json.loads((OUT/name).read_text('utf8'))
def pin(path,needles=()):
 raw=path.read_bytes();lines=raw.decode('utf8').splitlines();anchors=[]
 for token in needles:
  hits=[i+1 for i,line in enumerate(lines)if token in line];assert hits,(path.name,token)
  anchors.append({'literal':token,'lines':hits})
 return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
def main():
 data=read('java-paths-raw.json');resources=read('resource-entry-proof.json');r=read('r-field-bindings.json');primary=read('primary-source-pins.json')
 assert len(data['DEX'])==15 and data['classCount']==15116 and data['methodsScanned']==106339
 assert len(data['directCallSites'])==74 and len(primary['files'])==14
 assert resources['uniqueResourceIDs']==8069 and len(r['fields'])==8
 assert len(resources['packages'])==1 and resources['packages'][0]['name']=='com.russiarp.hudx'
 fields={v['field']['name']:v['hex']for v in r['fields']}
 assert fields['back2']=='0x7f070087'and fields['tuning_back']=='0x7f07030e'
 images=resources['donateImageNames'];qualified=[v for v in images['bindings']if v['hasExplicitPackage']]
 assert len(qualified)==51 and images['qualifiedRows']==62 and images['unqualifiedRows']==223 and images['rowsMissingImageIdField']==86
 assert all(v['onlyAPKTableLookupWithAppDefault']==v['onlyAPKTableLookupWithHudxDefault']and v['onlyAPKTableLookupWithAppDefault']for v in qualified)
 def method(cls,name,proto=None):
  candidates=[m for m in data['selectedClasses'].get(cls,{}).get('methods',[])if m['method']['name']==name and(proto is None or m['method']['prototype']==proto)]
  if not candidates:candidates=[m for m in data['gameDynamicLookupBodies']if m['method']['class']==cls and m['method']['name']==name and(proto is None or m['method']['prototype']==proto)]
  assert len(candidates)==1,(cls,name,proto)
  m=candidates[0]
  calls={'getIdentifier','getResources','getPackageName','getResourcePackageName','findViewById','getId',
         'getImageId','getType','getGameId','getModelId','getRotation','getModelZoom',
         'setImageResource','setBackground','setImageBitmap','getTag','setTag','post','runOnUiThread',
         'getParent','removeView','destroy','evaluateJavascript','execute','shutdownNow','ready','getValue',
         'get','put','add','remove','clear','getDrawable','setAlpha','getAlpha','getText',
         'load','request','close','open','present','replace','show','showDialog','showOriginal','access$001',
         'tryLoad','keyOf','isModelAvailable','nativeAddToQueue','bitmapFromRgba','setHasAlpha'}
  fieldNames={'context','listener','targets','closed','received','finished','web','pageReady','pendingModels',
              'cache','requested','mResources','snap_model_tag','ResourceLocation','back2','tuning_back'}
  refs=[v for v in m['references']if'invoke'in v and v['invoke']['name']in calls or'field'in v and v['field']['name']in fieldNames]
  return {'class':cls,'method':name,'prototype':m['method']['prototype'],'codeOffset':m['codeOffset'],
          'codeWordsSHA256':m['codeWordsSHA256'],'header':m['header'],'selectedReferences':refs}
 methods={}
 specs={
  'Landroidx/appcompat/app/AppCompatActivity;':['getResources'],
  'Landroidx/appcompat/widget/ResourcesWrapper;':['getIdentifier'],
  'Landroidx/appcompat/widget/VectorEnabledTintResources;':['getIdentifier','shouldBeUsed'],
  'Lcom/russiarp/render/RenderGameActivity;':['showDialog','access$001'],
  'Lcom/russiarp/render/RenderGameActivity$1;':['showOriginal'],
  'Lcom/wn/blackrussia/game/Multiplayer;':['showDialog','lambda$showDialog$0$com-wn-blackrussia-game-Multiplayer'],
  'Lcom/russiarp/inventory/BagWindow;':['open','present','release','flushModels','lambda$present$2$com-russiarp-inventory-BagWindow'],
  'Lcom/russiarp/inventory/InventoryModels;':['load','request','close'],
  'Lcom/russiarp/inventory/InventoryModels$1;':['<init>','setImageBitmap','lambda$setImageBitmap$1$com-russiarp-inventory-InventoryModels$1','lambda$setImageBitmap$0$com-russiarp-inventory-InventoryModels$1'],
  'Lcom/wn/blackrussia/game/ui/util/EntitySnaps;':['keyOf','load','clear','setToImageView','setToImageView$lambda$2'],
  'Lcom/wn/blackrussia/game/ui/donate/DonateTileAdapter;':['drawableFor','bindImage'],
  'Lcom/wn/blackrussia/game/ui/donate/UILayoutDonatePreviewPack;':['bind'],
  'Lcom/wn/blackrussia/game/ui/tuning/BrTuning;':['drawableByName'],
  'Lcom/wn/blackrussia/game/ui/BrHud;':['updateAmmo$lambda$5'],
  'Lblackrussia/online/MirageApplication;':['onCreate']}
 for cls,names in specs.items():
  for name in names:methods[cls+'->'+name]=method(cls,name)
 methods['originalDialog.show']=method('Lcom/wn/blackrussia/game/ui/BrDialogWindow;','show','(IILjava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V')
 sourceRoot=W/'work/resource-import-20261207/client/src/main/java/com/russiarp'
 sourcePins={
  'adapter':pin(sourceRoot/'render/RenderGameActivity.java',('public void showDialog','public void showOriginal','RenderGameActivity.super.showDialog')),
  'controller':pin(sourceRoot/'interfacebridge/RussiaDialogController.java',('main.post','!DialogModel.usesRussiarpUI','host.showOriginal')),
  'model':pin(sourceRoot/'interfacebridge/DialogModel.java',('usesRussiarpUI','authenticationUsesOriginal')),
  'catalog':pin(sourceRoot/'catalog/CatalogImages.java',('Looper.myLooper()!=Looper.getMainLooper()','view.getId()!=CATALOG_TILE_IMAGE_ID','standardTileCamera','MAIN.post','getTag(SNAP_MODEL_TAG_ID)!=token'))}
 expected=json.loads((OUT.parent/'gui-lifecycle/lifecycle-lineage.json').read_text('utf8'))
 for row in sourcePins.values():
  prior=next(p for p in expected['editableSourcePins']if p['path']==row['path']);assert row['sha256']==prior['sha256']
 platformPins={}
 anchors={
  'Resources.java':['public int getIdentifier('],
  'ResourcesImpl.java':['int getIdentifier(','return Integer.parseInt(name)','mAssets.getResourceIdentifier'],
  'AssetManager.java':['int getResourceIdentifier(','nativeGetResourceIdentifier(mObject'],
  'android_util_AssetManager.cpp':['NativeGetResourceIdentifier(','GetResourceId(name_utf8.c_str(), type, package)'],
  'ResourceUtils.cpp':['bool ExtractResourceName(','*out_package = StringPiece','*out_type = StringPiece'],
  'AssetManager2.cpp':['AssetManager2::GetResourceId(','package_name = fallback_package','package_name != package->GetPackageName()','FindEntryByName(type16, entry16)'],
  'LoadedArsc.cpp':['LoadedPackage::FindEntryByName(','key_string_pool_.indexOfString','&loaded_package->package_name_'],
  'ResourceTypes.h':['struct ResTable_package','struct ResTable_type','FLAG_SPARSE','FLAG_OFFSET16','union ResTable_entry','FLAG_COMPACT'],
  'ResourcesManager.java':['protected @Nullable AssetManager createAssetManager','builder.addApkAssets(','builder.addLoader(loader)'],
  'ContextWrapper.java':['public String getPackageName()'],
  'ContextImpl.java':['public String getPackageName()','return mPackageInfo.getPackageName()'],
  'ImageView.java':['public ImageView(Context context)','super(context);'],
  'View.java':['public static final int NO_ID = -1','int mID = NO_ID','public boolean post(Runnable action)','getRunQueue().post(action)','void dispatchAttachedToWindow(','mRunQueue.executeActions(info.mHandler)'],
  'HandlerActionQueue.java':['public void post(Runnable action)','public void executeActions(Handler handler)','handler.postDelayed(handlerAction.action, handlerAction.delay)']}
 for name,tokens in anchors.items():
  row=pin(OUT/'platform'/name,tokens);upstream=next(p for p in primary['files']if Path(p['path']).name==name)
  assert row['sha256']==upstream['sha256'];platformPins[name]={**row,'url':upstream['url'],'commit':primary['commit']}
 report={'schema':'rrp-resource-resolution-snapshot-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'status':'research-complete-readonly','APK':'outputs/RUSSIA-RP-2.4.3.apk','currentDEX':data['DEX'],
         'counts':{'classesScanned':15116,'methodsScanned':106339,'directCallsiteMethods':74,'curatedMethodPins':len(methods),
                   'uniqueResourceIDs':8069,'RFieldsBoundToARSC':8,'primarySourceFiles':14},
         'authorityLevels':['actual-current-APK-metadata-and-DEX','fresh-owned-source-hash-with-inherited-compile-lineage','pinned-primary-AOSP-reference','conditional-static-consequence','unmeasured-device-runtime'],
         'resourceIdentity':{'applicationPackage':'com.russiarp.client','compiledResourcePackage':'com.russiarp.hudx','numericPackageID':'0x7f',
                             'resourcesARSC_SHA256':resources['resourcesARSC_SHA256'],'fields':fields},
         'lookupBoundary':{'platformCommit':primary['commit'],'API':36,'tag':primary['androidTag'],
                           'path':['Resources.getIdentifier','ResourcesImpl.getIdentifier','AssetManager.getResourceIdentifier','NativeGetResourceIdentifier','AssetManager2::GetResourceId','LoadedPackage::FindEntryByName'],
                           'explicitName':'Explicit package/type components override only the absent-default substitution; fully qualified hudx names do not use app package as namespace.',
                           'onlyAPKTableExamples':[{'name':'brHudMoney','type':'id','defaultPackage':'com.russiarp.client','tableMatch':None},
                                                   {'name':'brHudMoney','type':'id','defaultPackage':'com.russiarp.hudx','tableMatch':'0x7f090130'},
                                                   {'name':'com.russiarp.hudx:id/brHudMoney','type':'id','defaultPackage':'com.russiarp.client','tableMatch':'0x7f090130'}],
                           'condition':'Declarative bindings against this APK table plus pinned AOSP lookup semantics; no actual Android getIdentifier invoked.',
                           'runtimeUnknown':['Actual loaded APK/split/shared/overlay/ResourcesLoader tables','Device framework/vendor/native hooks and callback instances','findViewById result and HUD membership']},
         'activityChain':data['activitySuperChain'],'externalSuperclass':data['firstSuperclassOutsideAPK'],
         'identifierDefinitions':data['identifierMethodDefinitions'],
         'fallbacks':[
          {'method':'BagWindow.present','request':'Short brHudMoney / brHudRoot; type id; game.getPackageName()','zero':'cash empty string / HUD alpha skipped; no numeric fallback','wordOffsets':['@0014-@003d','@0145-@0166']},
          {'method':'DonateTileAdapter.drawableFor','zeroOrEmpty':'R.drawable.back2 0x7f070087','wordOffsets':['@0000-@000b','@001a-@0023']},
          {'method':'UILayoutDonatePreviewPack.bind','zero':'R.drawable.back2 0x7f070087','wordOffsets':['@0128-@013b']},
          {'method':'BrTuning.drawableByName','zero':'R.drawable.tuning_back 0x7f07030e','wordOffsets':['@0013-@0024']},
          {'method':'BrHud.updateAmmo$lambda$5','zero':'Do not replace current weapon background','wordOffsets':['@0082-@009f']}],
         'catalogImageNames':{'JSONRows':371,'qualifiedRows':62,'qualifiedUniqueNames':51,'qualifiedNamesAllInTable':True,
                              'unqualifiedPlaceholders':[{'name':v['JSONimageId'],'rows':v['rows'],'JSONtypes':v['JSONtypes']}for v in images['bindings']if not v['hasExplicitPackage']],
                              'rowsMissingField':86,'missingFieldTypes':images['missingFieldTypes'],
                              'displayOrder':'DonateTileAdapter.bindImage clears tag, sets drawableFor, then snapshot for item types2/7/11 using snapshot types1/2/0.',
                              'limit':'Missing placeholder or missing JSON field alone is not proof of missing final bitmap or a measured UI defect.'},
         'snapshotOwnership':{'proxyClass':'Lcom/russiarp/inventory/InventoryModels$1;','proxySuper':'Landroid/widget/ImageView;',
                              'proxyDeclaredMethods':[m['method']['name']+m['method']['prototype']for m in data['selectedClasses']['Lcom/russiarp/inventory/InventoryModels$1;']['methods']],
                              'JavaOwnership':'InventoryModels private final targets stores proxy; native queue receives it through EntitySnaps.load/nativeAddToQueue.',
                              'JavaAttachFound':False,'postOverrideFound':False,'explicitProxySetIdFound':False,
                              'frameworkDefaultViewID':-1,'catalogPrefix':'Only main thread, brDonateTileImage ID and approved standard camera. Inventory proxy/cameras do not qualify in the inspected normal construction path.',
                              'inventoryCameras':{'type1':[0,0,-12,1.05],'other':[15,0,-72,1]},
                              'nativeBoundary':'Producer, callback thread, global references and any native attachment remain unknown; no native audit claimed.'},
         'snapshotCache':{'key':'Java long polynomial (((type*31+modelId)*31+color1)*31+color2), excluding rotation/zoom',
                          'directJavaCallersOfSetToImageView':[row['method']for row in data['directCallSites']if any(c['invoke']['class']=='Lcom/wn/blackrussia/game/ui/util/EntitySnaps;'and c['invoke']['name']=='setToImageView'for c in row['calls'])],
                          'cached':'Set tag then direct ImageView.setImageBitmap; does not use View.post.',
                          'pendingDuplicate':'requested.add false sets tag and returns without new native queue call; no Java fan-out in this method.',
                          'coldReceiver':'For nonempty bytes and positive dimensions: bitmap conversion, cache put, then ImageView.post with tag-checking Runnable.',
                          'coldVsWarmConditional':'If the proxy stays detached under the pinned AOSP path, cold Runnable waits for attachment while cache is already filled; a later load can use the direct cached branch.',
                          'limit':'No actual phone delivery, native render, cache population timing or functional failure observed.'},
         'closeGuards':['EntitySnaps clear nulls tag; delayed apply rechecks it.','InventoryModels volatile closed; checks before worker enqueue, before main post and before listener.','BagWindow finished and pageReady/web guards gate JS updates.','close clears targets/tags and shuts down encoder; native release and complete Activity teardown are not established.'],
         'ownedSourcePins':sourcePins,'platformSourcePins':platformPins,'methodPins':methods,
         'evidence':{name:pin(OUT/name)for name in('GUIDE.ru.txt','resource-entry-proof.json','r-field-bindings.json','java-paths-index.json','java-paths-raw.json','snapshot-resource-bytecode.txt','primary-source-pins.json')},
         'limits':['No APK/DEX/native/cache/server changes, Android/AVD/Game execution, dependency SDK download or deployment.',
                   'No candidate patch applied or claimed necessary solely from static package mismatch/detached construction.',
                   'All DEX method bodies scanned for direct selected symbolic calls; reflection/native-generated paths are outside coverage.',
                   'AOSP API36 is a pinned primary reference, not the device framework dump or a universal vendor-ROM guarantee.',
                   'Whole APK digest is inherited expected identity; selected DEX/ARSC/asset hashes are current payload evidence.',
                   'Earlier UI/bootstrap/lifecycle scopes remain sealed and untouched.'],
         'archivePolicy':'All platform/** source files and large raw JSON belong in the encrypted full archive; public snapshot uses source pins, our analyses and guide.'}
 (OUT/'resource-resolution-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'methodPins':len(methods),'bytes':(OUT/'resource-resolution-contract.json').stat().st_size,
                   'sha256':sha((OUT/'resource-resolution-contract.json').read_bytes())}))
if __name__=='__main__':main()
