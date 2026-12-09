"""Curate bounded source anchors and a practical change matrix for the UI study."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(name,needles=()):
 p=W/name;raw=p.read_bytes();text=raw.decode('utf8');lines=text.splitlines();anchors=[]
 for term in needles:
  found=[i+1 for i,line in enumerate(lines)if term in line];assert found,(name,term)
  anchors.append({'literal':term,'lines':found[:12]})
 return {'path':name,'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
def own(name,needles=()):return pin((OUT/name).relative_to(W).as_posix(),needles)
def main():
 files={
  'backend':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/unified/BackendBridge.java',('public static File cacheRoot','static void preflightHookEngine','public static void launchGame','Class.forName("com.russiarp.render.RenderGameActivity", false')),
  'launcher':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/unified/LauncherActivity.java',('takePersistableUriPermission','PreparationJob','ownsPreparation','onDestroy()','sourceNames=')),
  'activity':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/render/RenderGameActivity.java',('extends Multiplayer','onCreate(Bundle','public void showDialog','boolean swapBuffers','cleanupEGL()','prepareCurrentSessionLocked','requestShutdown')),
  'rendererJNI':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/render/NativeRenderer.java',('System.loadLibrary','public static native','newSession()')),
  'sceneJNI':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/scene/ShadowBridge.java',('System.loadLibrary','public static native','scene-renderer-status.json','MIN_AVAILABLE_BYTES')),
  'dialogModel':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/interfacebridge/DialogModel.java',('authenticationUsesOriginal','usesRussiarpUI','Response response','CP1251.newEncoder','data.remaining()>255')),
  'dialogController':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/interfacebridge/RussiaDialogController.java',('Handler main','main.post','generation','void answer(')),
  'viewport':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/unified/SourceViewport.java',('SW=1920,SH=1080','boolean configure','RectF map','Matrix rootMatrix')),
  'catalog':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/catalog/CatalogImages.java',('CATALOG_TILE_IMAGE_ID','SNAP_MODEL_TAG_ID','CACHE_BYTES','ArrayBlockingQueue','boolean tryLoad','MAX_SOURCE_PIXELS','BYPASS.set')),
  'catalogMap':pin('work/resource-import-20261207/client/src/main/java/com/russiarp/catalog/CatalogImageMap.java',('case 1:','case 2:','case 411:')),
  'cacheGate':pin('work/engine-upgrade-20261208/assets/client-patch/src/main/java/com/russiarp/unified/CacheGate.java',('9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784',)),
  'guiAdapter':pin('work/full-donor-20261207/server/protocol/brgui.inc',('PACKET_ANDROID_GUI','MAX_UI_JSON','PR_UINT8, PACKET_ANDROID_GUI','UI_ACTION_ONCLOSED','RRP_GuiReadPacket')),
  'guiCodec':pin('work/full-donor-20261207/server/protocol/rrp_gui_codec.inc',('Text bytes are preserved','stock RRP_GuiJsonValue','stock RRP_GuiJsonGetInt')),
  'outgoingProof':pin('work/full-donor-20261207/native/current-jni-rpc-action-dialog-proof.json',('reviewedContract','modernOutgoing','classicDialog','legacyDonor')),
  'incomingProof':pin('work/full-donor-20261207/native/incoming-gui-encoding-proof.json',('serverToClient254PayloadEncoding','NativeGuiClientToServerStringEncoding','serverMustNotBlindlyConvertWholeOutgoingPayloadToUTF8')),
  'registryProof':pin('work/full-donor-20261207/interface/current-gui-registries.json',('primaryGUIManager','legacyGUIManager')),
  'dexPrefixProof':pin('work/resource-import-20261207/shop-restore/full-dex-prefix-verification.json',('other7676SmaliFilesByteExactBeforeAndAfterAssembly','onlyChangedMethod')),
  'cachePatchProof':pin('work/engine-upgrade-20261208/assets/client-patch/cachegate-patch-report.json',('baselineCompiledSources','all121OtherSmaliClassesByteExact','candidateDEX')),
  'historicalAndroidUI':pin('work/resource-import-20261207/client/qa/final-ui-resource-verification.json',('qualifiedResourcePackageAllResolve','nativeGameLibrariesMapped','gameStarted')),
  'native243Scope':pin('work/engine-late-20261208/qa.json',('qualificationScope','world/before-HUD','No 2.4.3 APK installation')),
  'inventory':own('apk-inventory.json'),'provenance':own('source-provenance.json'),'resources':own('resource-packages.json'),'registryCurrent':own('gui-registry-provenance.json'),'jsonKeySites':own('gui-json-key-sites.json'),'rules':own('RULES.ru.txt')}
 claims=[
 ('U01','Android package, version, application and game activity inheritance','direct-current-APK',['inventory']),
 ('U02','resources package differs from application package','direct-current-APK',['resources','provenance']),
 ('U03','15 editable Java source files match compiled/current CacheGate provenance','current-source-bound-to-frozen-receipt',['provenance','cachePatchProof']),
 ('U04','13 old DEX are byte-identical; classes3 has a qualified single-method prefix; classes15 has CacheGate change','direct-current-DEX-plus-inherited-smali-receipt',['provenance','dexPrefixProof','cachePatchProof']),
 ('U05','Modern GUI factory has8 IDs; legacy creator returns null','current-normalized-bytecode-equality-plus-registry-proof',['registryCurrent','registryProof']),
 ('U06','Game intent uses RMLT verified preparation and RenderGameActivity','source-plus-current-DEX-references',['backend','launcher','inventory']),
 ('U07','UI and GL lifecycle paths require separate threads/context/session ownership','current-source-and-platform-docs',['activity','rendererJNI','sceneJNI']),
 ('U08','Launcher maps1920x1080 to safe area; this is not native TextDraw space','current-source',['viewport','launcher']),
 ('U09','Classic dialogs have exact allowlist/auth fallback and CP1251 response order','current-source-plus-inherited-native-proof',['dialogModel','dialogController','activity','outgoingProof']),
 ('U10','packet254 framing differs from legacy251','inherited-native-proof-bound-to-current-MP-and-methods',['outgoingProof','provenance','guiAdapter']),
 ('U11','Server→client CP1251 conversion and client→server JNI modifiedUTF8 are asymmetric','inherited-native-static-proof-bound-to-current-MP',['incomingProof','provenance','guiCodec']),
 ('U12','Catalog prefix owns only approved view/camera/model requests and has bounded asynchronous state','current-source-bound-to-compiled-baseline',['catalog','catalogMap','provenance']),
 ('U13','resources identifiers and resource package must be preserved or explicitly remapped','direct-current-resource-header-and-inherited-ART-lookup',['resources','catalog','historicalAndroidUI']),
 ('U14','All current ARM64 LOAD alignments >=16KiB;4ARM32 legacySO use4KiB','direct-current-ELF-program-headers',['inventory']),
 ('U15','APK/ART/lab checks do not prove a live Game frame or runtime scene activation','explicit-current-qualification-limits',['native243Scope','inventory','historicalAndroidUI']),
 ('U16','UI JSON literal-key sites are partial evidence, not a full schema','direct-static-current-DEX-inventory-with-analysis-limits',['jsonKeySites'])]
 sources=[
 ('A1','https://developer.android.com/ndk/guides/jni-tips','JNIEnv thread ownership and attaching native threads'),
 ('A2','https://developer.android.com/guide/components/processes-and-threads','Main thread and process lifecycle'),
 ('A3','https://developer.android.com/guide/components/activities/activity-lifecycle','Activity state transitions'),
 ('A4','https://developer.android.com/reference/android/opengl/GLSurfaceView#queueEvent(java.lang.Runnable)','GL renderer thread communication; example API is not automatically applicable to donor EGL'),
 ('A5','https://developer.android.com/training/data-storage/shared/documents-files','SAF URI/persistable permission and directory restrictions'),
 ('A6','https://developer.android.com/studio/publish/app-signing','APK signing and app update identity'),
 ('A7','https://developer.android.com/guide/practices/page-sizes','16KiB native code requirements and validation'),
 ('A8','https://developer.android.com/reference/android/content/res/Resources#getIdentifier(java.lang.String,java.lang.String,java.lang.String)','Resource package-qualified lookup and0 when absent'),
 ('A9','https://docs.oracle.com/javase/specs/jls/se17/html/jls-12.html#jls-12.4.1','Superclass initialization precedes subclass initialization'),
 ('S1','https://open.mp/docs/scripting/functions/ShowPlayerDialog','Classic dialog and ID/body interface'),
 ('S2','https://open.mp/docs/scripting/callbacks/OnDialogResponse','Server response callback and stale-dialog caveat'),
 ('S3','https://open.mp/docs/scripting/resources/limits','Documented baseline limits; custom mobile differences must be checked'),
 ('S4','https://open.mp/docs/scripting/functions/TextDrawSetSelectable','Clickable area/show ordering'),
 ('S5','https://open.mp/sl/docs/scripting/functions/TextDrawTextSize','Baseline coordinate/grid wording; not measured mobile fork')]
 rows=[{'id':i,'claim':c,'authority':a,'evidenceKeys':e}for i,c,a,e in claims]
 result={'schema':'rrp-morning-ui-learning-evidence-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'study-complete-readonly','currentArtifact':'outputs/RUSSIA-RP-2.4.3.apk','currentAPKExpectedSHA256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae','files':files,'claims':rows,'externalSources':[{'id':i,'url':u,'topic':t,'accessedOn':'2026-12-09','role':'platform-primary-or-project-primary-documentation; not project runtime proof'}for i,u,t in sources],'newRuntimeWrites':0,'GameExecuted':False,'AVDStarted':False,'serverActionsPerformed':False,'limits':['Source/report anchors are static evidence. Historical test receipts are inherited and explicitly labelled.','Entire APK body is not rehashed here; current manifest, DEX, selected native/resource streams and native program headers are observed.','No claim that all donor pages, UI data schemas, physical Android entry, resource lifecycle or server business operations work.']}
 target=OUT/'evidence.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':result['status'],'pinnedFiles':len(files),'claims':len(rows),'primaryLinks':len(sources),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
