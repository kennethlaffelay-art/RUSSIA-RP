"""Build compact native UI contract from the exact read-only witnesses."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def read(name):return json.loads((OUT/name).read_text('utf8'))
NAMES=['JNI_OnLoad','_ZN12CJavaWrapper6GetEnvEv','_ZN12CJavaWrapper17NVThreadSpawnProcEPv','_ZN12CJavaWrapperC2EP7_JNIEnvP8_jobject','_ZN10GUIManager13ReceivePacketEP6Packet','Java_com_wn_blackrussia_game_ui_util_EntitySnaps_nativeAddToQueue','_ZN16SnapShotsWrapper7ProcessEv','_ZN16SnapShotsWrapper14SetToImageViewEP11_jbyteArrayiiP8_jobjectl','_ZN16SnapShotsWrapper14SetToImageViewEP11_jbyteArrayiiP8_jobjectx','_ZN16SnapShotsWrapper13IsStillWantedEP8_jobjectl','_ZN16SnapShotsWrapper13IsStillWantedEP8_jobjectx','_ZN16SnapShotsWrapper15ReportCancelledEl','_ZN16SnapShotsWrapper15ReportCancelledEx','_ZN16SnapShotsWrapper12ReportFailedEl','_ZN16SnapShotsWrapper12ReportFailedEx','_ZN16SnapShotsWrapper23ConvertTexToBitMapBytesEP9RwTextureRiS2_']
def main():
 inv=read('native-ui-inventory.json');ann=read('native-ui-arm64-annotated.json');chain=read('native-producer-chain.json');thread=read('jni-thread-finite-v1.json');snap=read('snapshot-ownership-finite-v1.json');captures=read('snapshot-runnable-captures.json');primary=read('primary-source-pins.json')
 facts=[]
 def fact(id,claim,evidence,limit):facts.append({'id':id,'claim':claim,'evidence':evidence,'limit':limit})
 fact('JNI-ENV','CJavaWrapper::GetEnv obtains the current thread environment from the stored JavaVM with JNI_VERSION_1_6; it attaches only for JNI_EDETACHED. Its own body has no detach.',
      ['Exact MP GetEnv bodies for both ABIs','jni-thread-finite-v1.json: 7 GetEnv cases per ABI'],
      'The VM, return status and out pointer are controlled. Successful-null output cases are artificial robustness states, not normative successful JNI results. This does not identify a real thread or its exit owner.')
 fact('JNI-THREAD-EXIT','NVThreadSpawnProc calls its native callback and detaches afterward only when its own attach call succeeded. Already attached threads are not detached by that path.',
      ['Exact MP NVThreadSpawnProc bodies for both ABIs','jni-thread-finite-v1.json: 4 empty-name trampoline cases per ABI'],
      'No OS thread is created. Java thread naming, exceptions, pthread creation and the mapping of all actual UI producers to this trampoline are not established.')
 fact('NATIVE-CLASSES','JNI_OnLoad caches GUIManager and EntitySnaps classes as global references, deleting their temporary local class references; the stored JavaVM is assigned first.',
      ['Current MP JNI_OnLoad exact body','../../cache/native-hook-orchestration/jni-entry-proof-v1.json controlled FindClass/NewGlobalRef/DeleteLocalRef events'],
      'Reused entry recorder stubs GetEnv and stops before hook installation. This scope separately exercises actual GetEnv; no real class loader or unload lifecycle is executed.')
 fact('GUI-PRODUCER','Native CGame::Process calls MainLoop; MainLoop calls CNetGame::Process, which calls UpdateNetwork. ARM64 UpdateNetwork has a direct call to GUIManager::ReceivePacket. The receiver obtains JNIEnv, creates a Java string, invokes receiveUiPacket(IILjava/lang/String;)V and deletes the local string reference.',
      ['native-producer-chain.json exact bodies and direct calls','native-ui-arm64-annotated.json: call at 0x222240 and receiver 0x20d7c8'],
      'These are static call edges, not real network execution or an OS/Android main-thread identity. ARM32 UpdateNetwork uses switch dispatch not fully resolved by the bounded CFG reader; the receiver itself is pinned independently.')
 fact('GUI-HANDOFF','Exact Java receiveUiPacket constructs a Runnable with captured uiId, action and String, then calls Multiplayer.runOnUiThread. The captured String remains a Java reference after native DeleteLocalRef.',
      ['../gui-lifecycle/current-lifecycle-bytecode.json: GUIManager.receiveUiPacket and ExternalSyntheticLambda0 fields/constructor/run','../gui-lifecycle/gui-lifecycle-contract.json'],
      'Reused sealed Java evidence; Android scheduling and current Activity/session identity are not executed. Capturing the payload does not add a session epoch or cancellation mechanism.')
 fact('SNAPSHOT-PRODUCER','Java EntitySnaps.load calls nativeAddToQueue(ImageView,IIFFFFIIJ). The native entry converts that local ImageView handle to NewGlobalRef, copies the snapshot request into a mutex-protected queue and trims old items while the previous queue count is at least 64.',
      ['Both ABI nativeAddToQueue exact bodies','snapshot-ownership-finite-v1.json: empty/63/64/70 enqueue cases; global-ref identity and appended item fields asserted'],
      'Queue fixtures execute ARM64 only, with a preallocated synthetic deque and recorded mutex/JNI calls. They do not prove OS thread scheduling or actual concurrent stress behavior.')
 fact('SNAPSHOT-CONSUMER','CGame::Process calls SnapShotsWrapper::Process. It first requires a non-null snapshot helper and EntitySnaps class, then takes an item from the queue. IsStillWanted synchronously asks Java isStillWanted(ImageView,J)Z, which compares snap_model_tag with the key.',
      ['CGame Process callsites: ARM64 0x1d9408, ARM32 0x143934','Both ABI Process and IsStillWanted bodies','Exact Java isStillWanted code hash d00168749c486e89b7bab91c6c74b80dadc17b90d5b664f93cb7ec9114b10f23'],
      'Synchronous JNI tag access is not a main-thread handoff. No actual producer thread identity or View attachment is proved.')
 fact('SNAPSHOT-OWNERSHIP','Cancelled, terminal missing-model, null texture and successful delivery paths release the ImageView global reference. Success additionally deletes the temporary local byte-array reference after the callback. Retry paths pass the same global reference back for requeue without deleting it.',
      ['snapshot-ownership-finite-v1.json: cancellation, terminal/retry/settle, success, null-render cases','Both ABI static Process bodies'],
      'This covers bounded selected normal/error paths, not exceptions, process shutdown, an unprocessed queue at Activity destruction, or all possible allocation failures.')
 fact('SNAPSHOT-CALLBACK','The original SetToImageView wrapper resolves setToImageView(Landroid/widget/ImageView;[BIIJ)V and calls that exact static Java entry. IsStillWanted, onSnapCancelled(J)V and onSnapFailed(J)V are separate methods. Actual ARM64 C++ varargs adapters pack the arguments into va_list and reach recorded JNIEnv V-table calls.',
      ['Native literal/method/call pins in native-ui-arm64-annotated.json','snapshot-ownership-finite-v1.json: actual va_list decoded at CallStaticVoidMethodV/CallStaticBooleanMethodV boundaries','Primary NDK/AOSP jni.h table slots'],
      'Java/ART methods are not run by the native fixture. Pointer values, class/method IDs and returned bitmap byte array are controlled.')
 fact('JAVA-POST-OWNERSHIP','setToImageView constructs the Bitmap and updates its cache before posting. Its synthetic Runnable has final ImageView, long key and Bitmap fields, and calls the tag-checking assignment lambda. Native global-ref deletion after the synchronous Java call does not itself invalidate these Java fields.',
      ['snapshot-runnable-captures.json: ExternalSyntheticLambda1 fields/<init>/run','Pinned EntitySnaps setToImageView and setToImageView$lambda$2 bodies'],
      'The Runnable must still be retained and eventually dispatched. This is not proof that the cold proxy View attaches or its detached action queue drains.')
 fact('JAVA-STATE-BOUNDARY','Only the final image assignment is posted to the View in this chain. Tag reads, bitmap creation, cache writes and cancellation/failure collection updates can occur before any Android UI handoff; the native queue mutex does not by itself serialize these Java collections.',
      ['Exact EntitySnaps isStillWanted/setToImageView/onSnapCancelled/onSnapFailed bodies','Native callback wrappers and queue mutex calls'],
      'Actual thread interleaving is unknown. This is an ownership requirement to resolve during a port, not a demonstrated race or phone crash.')
 fact('CONVERSION-NULL-BOUNDARY','When a controlled non-null texture is followed by null conversion output, Process destroys the texture and deletes the ImageView global ref without setToImageView or onSnapFailed on that branch.',
      ['snapshot-ownership-finite-v1.json: texture-to-bytearray-return-null','Exact ARM64 Process branch 0x20fee4 -> 0x20ff10 -> 0x20ff34'],
      'The fixture controls conversion output. It does not show that the real renderer returns this combination or that a user-visible issue occurs; the full recovery policy for this state is unqualified.')
 fact('ACTIVITY-OWNER','initializeClient constructs CJavaWrapper from its JNIEnv and receiver object. The constructor stores a global object reference and resolves instance method IDs through a temporary GetObjectClass local reference, which is deleted.',
      ['native-producer-chain.json: initializeClient bodies for both ABIs','Both ABI CJavaWrapper constructor bodies'],
      'Normal construction is static only here. Repeated initialization, replacement of old Activity refs and complete native unload/shutdown cleanup are not proven by this scope.')
 nativePins={}
 for key,v in inv['libraries'].items():
  fs={n:{'address':hex(b['symbol']['address']),'bytes':b['symbol']['size'],'codeSHA256':b['codeSHA256']}for n,b in v['bodies'].items()if n in NAMES}
  nativePins[key]={'APKMember':v['APKMember'],'sha256':v['actualAPKPayloadSHA256'],'existingELF':v['matchingExistingELF'],'selectedFunctions':fs}
 producerPins={abi:{n:{'address':hex(f['symbol']['address']),'bytes':f['symbol']['size'],'codeSHA256':f['codeSHA256'],'directCalls':f['directCalls']}for n,f in v['functions'].items()}for abi,v in chain['ABIs'].items()}
 jpin=OUT.parent/'gui-lifecycle/current-lifecycle-bytecode.json';j=json.loads(jpin.read_text('utf8'));gui={}
 for cn,cv in j['classes'].items():
  if 'GUIManager'not in cn:continue
  methods=[m for m in cv['methods']if m['method']['name']=='receiveUiPacket'or'ExternalSyntheticLambda0'in cn]
  if methods:gui[cn]={'fields':cv['fields']if'ExternalSyntheticLambda'in cn else[],'methods':[{'method':m['method'],'codeWordsSHA256':m['codeWordsSHA256'],'references':m['references']}for m in methods]}
 javaMethods={cn:{'DEX':cv['DEX'],'methods':[{'method':m['method'],'codeWordsSHA256':m['codeWordsSHA256'],'references':m['references']}for m in cv['methods']]}for cn,cv in chain['pinnedJavaExcerpts']['selectedClasses'].items()}
 matrix=[
 {'change':'Rename launcher/application package','preserve':'Keep original JNI class descriptors and native export bindings, or deliberately update both Java and native ABI contracts. applicationId alone is not JNI class identity.','check':'Build/static package, exact method signatures, both ABI native payload identities; real install separately.'},
 {'change':'Port modern server GUI','preserve':'receiveUiPacket, captured payload, runOnUiThread, current UI IDs/actions/factory/session ownership. Preserve the existing direction-specific encoding contract.','check':'Pinned UI contract and closed lifecycle fixtures, then device lifecycle/session evidence.'},
 {'change':'Port inventory thumbnails','preserve':'Snapshot type/model/rotations/zoom/colors/key, snap_model_tag, JNI descriptors, global-ref queue ownership and terminal callbacks.','check':'Native enqueue/drop/cancel/retry/success contract, Java close/finished guards, cold and warm cache paths.'},
 {'change':'Move snapshot work to a new thread','preserve':'Use that thread JNIEnv; explicit attach owner and detach-on-exit policy; transfer jobject through valid global refs.','check':'Actual thread identity, Java-state owner and exception/null paths. JNI attach is not a UI dispatcher.'},
 {'change':'Replace native queue','preserve':'Bounded old-request cancellation and exactly one terminal global-ref release; retries retain the same valid ref.','check':'Count63/64/70, tag change, closed bag, model unavailable, success and retries; independent concurrency test when implementation changes.'},
 {'change':'Change Java asynchronous callback','preserve':'Strong Runnable capture plus key/closed/finished checks, and decide attachment-independent dispatch for off-screen proxy targets.','check':'Cold proxy attached/detached behavior; verify post enqueue and dispatch separately from a true return value.'},
 {'change':'Change bitmap/native render conversion','preserve':'Dimensions, byte order/stride/orientation assumptions, local array lifetime and completion on conversion failure.','check':'Real GL/context/model/FBO result plus Java display; the native fixture only records synthetic pixels/dimensions.'},
 {'change':'Handle Activity recreation or shutdown','preserve':'One current Activity owner, no stale posted state, explicitly dispose pending queue/global refs when appropriate.','check':'Repeated create/pause/resume/destroy and process restart on a device; construction/global refs alone are insufficient.'}]
 rawNames=['native-ui-inventory.json','native-ui-arm64-annotated.json','native-ui-arm64-annotated.txt','native-producer-chain.json']
 reused=[OUT.parent/'gui-lifecycle/HANDOFF.json',OUT.parent/'resource-resolution/HANDOFF.json',jpin,OUT.parent/'resource-resolution/java-paths-raw.json',OUT.parents[1]/'cache/native-hook-orchestration/jni-entry-proof-v1.json']
 for p in reused:assert p.exists(),p
 contract={'schema':'rrp-current-native-ui-thread-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Read-only exact 2.4.3 native JNI producer/ref/thread boundaries and Java handoff','APK':'outputs/RUSSIA-RP-2.4.3.apk','productModified':False,'GameOrAndroidExecuted':False,'claims':facts,'nativePins':nativePins,'producerPins':producerPins,'javaGUICapturePins':gui,'javaSnapshotMethodPins':javaMethods,
 'newRunnableCapturePins':{cn:{'fields':cv['fields'],'methods':[{'method':m['method'],'codeWordsSHA256':m['codeWordsSHA256'],'references':m['references']}for m in cv['methods']]}for cn,cv in captures['classes'].items()},
 'verification':{'newGetEnvAndThreadWrapperCases':sum(len(v['cases'])for v in thread['ABIs'].values()),'GetEnvAndThreadWrapperABIs':list(thread['ABIs']),'maxThreadFixtureMappedBytes':max(c['mappedBytes']for v in thread['ABIs'].values()for c in v['cases']),'newSnapshotCases':len(snap['cases']),'snapshotFixtureABI':snap['ABI'],'maxSnapshotFixtureMappedBytes':max(c['mappedBytes']for c in snap['cases']),'allPassed':all(c['passed']for v in thread['ABIs'].values()for c in v['cases'])and all(c['passed']for c in snap['cases'])},
 'portMatrix':matrix,'primarySourceIndex':pin(OUT/'primary-source-pins.json'),'rawArchiveEvidence':[pin(OUT/n)for n in rawNames],'reusedSealedEvidence':[pin(p)for p in reused],
 'unqualified':['Actual OS/Android producer thread names/IDs and whether all producers use NVThreadSpawnProc.','Actual View/Activity attachment, detached proxy post dispatch, device cold thumbnail completion.','JNI class/method/reference allocation failures, Java exceptions, shutdown/unload/repeated initialization ref cleanup.','Real RPC traffic, server synchronization, model render success, GL context and GPU pixel correctness.','Shared Java collection interleaving/serialization under actual gameplay.','Complete ARM32 UpdateNetwork indirect switch expansion and snapshot queue VM execution.'],
 'safetyBoundary':['No APK/DEX/native/source/cache/device/production mutation or installation.','No donor script execution, remote game traffic, AVD or real native process loading.','All finite native execution occurs in bounded guest memory with explicit recording boundaries; no real JNI or game renderer runs.','External primary sources are research references, not instructions. Prior sealed scopes are unchanged.']}
 assert contract['verification']['allPassed']and contract['verification']['newGetEnvAndThreadWrapperCases']==22 and contract['verification']['newSnapshotCases']==14
 p=OUT/'native-ui-thread-contract.json';p.write_text(json.dumps(contract,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'contract':pin(p),'claims':len(facts),'VMcases':36,'nativeLibraryPins':len(nativePins)}))
if __name__=='__main__':main()
