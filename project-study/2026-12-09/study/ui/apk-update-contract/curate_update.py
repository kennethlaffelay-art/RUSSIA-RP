"""Join bounded identity facts with qualified official signing/install receipts."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[4];STUDY=OUT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):
 raw=path.read_bytes();return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
def read(name):return json.loads((OUT/name).read_text('utf8'))
def main():
 identity=read('apk-identity-proof.json');receipt=read('receipt-bindings.json');profiles=identity['profiles']
 assert profiles['retained201']['package']=='com.russiarp.moshud'
 assert profiles['full']['package']==profiles['compat']['package']=='com.russiarp.client'
 assert profiles['full']['versionCode']==profiles['compat']['versionCode']==97 and profiles['retained201']['versionCode']==82
 assert identity['samePresentedCertificateAcrossProfiles']and identity['presentedCertificateSHA256Set']==['464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939']
 for name in('full','compat'):
  b=json.loads((W/receipt['currentProfiles'][name]['buildReceipt']['path']).read_text('utf8'))
  assert profiles[name]['manifestSHA256']==b['modifiedEntries']['AndroidManifest.xml']['sha256']
  assert receipt['currentProfiles'][name]['officialSignatureSchemes']['v2']and receipt['currentProfiles'][name]['officialSignatureSchemes']['v3']
 assert all(row['minSDK']==26 and row['targetSDK']==36 and row['ABI']==['arm64-v8a','armeabi-v7a']for row in profiles.values())
 previous=json.loads((OUT.parent/'apk-inventory.json').read_text('utf8'))
 below=[{'entry':r['entry'],'minimumLOADAlignment':min(s['alignment']for s in r['loadSegments'])}for r in previous['nativeELF']if not r['allLOADAlignAtLeast16KiB']]
 assert len(previous['nativeELF'])==21 and len(below)==4 and all('armeabi-v7a/'in r['entry']for r in below)
 external=[
  ('https://developer.android.com/build/configure-app-module#set-application-id','Application ID is device/app identity; namespace is separate.'),
  ('https://developer.android.com/studio/publish/app-signing','Certificate identity and update signing requirements; private key is not needed for read-only certificate verification.'),
  ('https://developer.android.com/studio/publish/versioning','versionCode orders releases and prevents ordinary downgrade; versionName is display text.'),
  ('https://developer.android.com/tools/apksigner','Official verify scope and modifying/alignment before signing.'),
  ('https://source.android.com/docs/security/features/apksigning/v2','Signing-block placement and length-prefixed public signer metadata; v2 platform support.'),
  ('https://source.android.com/docs/security/features/apksigning/v3','Proof-of-rotation structure and SDK-aware signer metadata; v3 presence alone is not rotation.'),
  ('https://source.android.com/docs/security/features/apksigning/v4','Separate .idsig streaming signature complements v2/v3.'),
  ('https://developer.android.com/reference/android/content/pm/PackageInstaller','Session status/message distinguishes conflict/incompatible/invalid/storage/blocked/pending categories.'),
  ('https://developer.android.com/reference/android/content/pm/PackageManager#canRequestPackageInstalls()','User-trusted install source is independent of game shared-storage permission.'),
  ('https://developer.android.com/ndk/guides/abis','Native ABI/CPU/calling convention and packaging limits.'),
  ('https://developer.android.com/guide/practices/page-sizes','ZIP alignment, ELF alignment, runtime page assumptions and real device testing are distinct.'),
  ('https://developer.android.com/training/data-storage/app-specific','App-private data ownership and removal on uninstall; shared storage is different.')]
 compactProfiles={}
 for name,row in profiles.items():
  compactProfiles[name]={k:row[k]for k in('path','bytes','expectedFullAPKSHA256','manifestSHA256','package','versionCode','versionName','minSDK','targetSDK','ABI','extractNativeLibs','splitOrSharedUIDAttributes')}
  compactProfiles[name]['signerMetadata']=row['signingMetadata']['schemes']
  compactProfiles[name]['wholeAPKRehashed']=False;compactProfiles[name]['freshPayloadCryptoVerified']=False
 report={'schema':'rrp-apk-update-practical-contract-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'research-complete-readonly',
         'profiles':compactProfiles,'publicCertificateSHA256':identity['presentedCertificateSHA256Set'][0],
         'metadataBoundary':{'freshManifests':3,'freshPublicSigningBlocks':3,'signingBytesReadPerAPK':{n:r['signingMetadata']['bytesReadForSigningMetadata']for n,r in profiles.items()},
                             'privateKeysOrKeystoresRead':False,'wholeAPKHashesRecomputed':False,'apksignerRerun':False,
                             'validityAuthority':'Fresh bounded identity/certificate metadata plus separately pinned existing official v2/v3 verification for exact expected current artifacts; sparse metadata alone is not a cryptographic payload validator.',
                             'signerSDKBoundsNotManifestMinSDK':True},
         'updateRelationships':[
          {'from':'retained201','to':'full/compat','sameApplicationID':False,'samePresentedCertificate':True,'meaning':'Separate application installation, not an in-place update of com.russiarp.moshud. No automatic private data/grant/journal transfer established.'},
          {'from':'full','to':'compat','sameApplicationID':True,'samePresentedCertificate':True,'sameVersionCode':True,'meaning':'One package slot and equal code97; compat versionName does not order it above full. Actual replacement success not tested.'}],
         'rotation':{'proofOfRotationFoundInExtractedV3':False,'meaning':'No rotation chain needed to explain these same presented certificates; presence of v3 is not a claim of key rotation.',
                     'limit':'No key generated or lineage cryptographically replayed; no inference about certificate currently installed on user phone.'},
         'currentOfficialVerification':receipt['currentProfiles'],
         'profileScope':{'currentDEXCacheGameMPPreserved':True,'currentCacheGeneration':23,
                         'fullChanges':'Current full changes2 own scene libraries relative to242; manifest and feature metadata also differ.',
                         'compatChanges':'Compat keeps242 native payloads and changes manifest/feature metadata.',
                         'sharedInstallGates':['com.russiarp.client','code97','minSDK26/targetSDK36','ARM64/ARMv7','same certificate'],
                         'actualCurrentInstallVerified':False,'actualGameFrameVerified':False},
         'ELFReference':{'source':pin(OUT.parent/'apk-inventory.json'),'currentFullLibraries':21,'allARM64LOADAlignAtLeast16KiB':True,
                         'ARMv7Below16KiB':below,'limit':'Previously sealed exact header inventory, not new ELF/body hashing or Android16KiB runtime qualification.'},
         'gates':[
          {'gate':'package installation','requiredEvidence':'Exact APK bytes/identity and PackageInstaller session result / installed version.','laterStagesNotImplied':['launcher','cache','native Game']},
          {'gate':'launcher','requiredEvidence':'Correct installed package/version Activity opens.','laterStagesNotImplied':['RMLT/SAF readiness','native Game']},
          {'gate':'cache','requiredEvidence':'Correct grants/root/current PIN/313 hashes and journal completion.','laterStagesNotImplied':['native load','scene/server']},
          {'gate':'Game','requiredEvidence':'Actual native bootstrap/scene/server execution under the tested ABI/device.','earlierMetadataNotEnough':['apksigner','zipalign','preflight return','queued Intent']}],
         'installerStatusCategories':[
          {'name':'STATUS_FAILURE_CONFLICT','meaning':'Conflict with another installed package, certificate or permission state; inspect actual details.'},
          {'name':'STATUS_FAILURE_INCOMPATIBLE','meaning':'Device SDK/ABI/hardware incompatibility category.'},
          {'name':'STATUS_FAILURE_INVALID','meaning':'Invalid/corrupt/mismatched/signature-invalid APK category.'},
          {'name':'STATUS_FAILURE_STORAGE','meaning':'Storage capacity/availability category.'},
          {'name':'STATUS_FAILURE_BLOCKED','meaning':'Policy/verifier/blocker category.'},
          {'name':'STATUS_PENDING_USER_ACTION','meaning':'Operation still needs action; not success.'}],
         'neededForDiagnosis':['Exact attempted APK hash/size and package/code','Actual installed package/certificate identity if update is intended','Device SDK and supported ABI list','PackageInstaller EXTRA_STATUS / EXTRA_STATUS_MESSAGE and relevant optional conflict/storage extras'],
         'historical201':receipt['historical201'],
         'crossScope':{'installerGuide':pin(STUDY/'cache/installer-recovery/GUIDE.ru.txt'),'installerSeal':pin(STUDY/'cache/installer-recovery/HANDOFF.json'),
                        'packageRenameImplication':'Current CacheGate uses current Activity.filesDir; old moshud private journal/preferences/URI grants are not automatically imported solely because shared RMLT/certificate exists.'},
         'externalPrimarySources':[{'url':u,'readDate':'2026-12-09','supports':s}for u,s in external],
         'evidence':{name:pin(OUT/name)for name in('GUIDE.ru.txt','apk-identity-proof.json','receipt-bindings.json')},
         'limits':['No install/uninstall/ADB/phone/permission/production/APK action or private-key read.',
                   'No fresh whole APK digest or payload signature verification; existing current official verification is explicitly inherited.',
                   'No new old APK hashing or repeat of historical emulator/Game tests.',
                   'Different applicationId is a retained artifact fact, not a diagnosis of the particular past user installation failure.',
                   'No PackageInstaller log from that failed user attempt was available or requested; its cause remains unknown.',
                   'Earlier UI/cache scopes remain sealed and untouched.']}
 (OUT/'update-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
 print(json.dumps({'profiles':len(profiles),'primarySources':len(external),'bytes':(OUT/'update-contract.json').stat().st_size,'sha256':sha((OUT/'update-contract.json').read_bytes())}))
if __name__=='__main__':main()
