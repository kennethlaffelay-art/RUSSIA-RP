"""Recover the exact signed 2.2 scene preview from pinned public inputs."""
import hashlib,json,pathlib,re,struct,subprocess,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA='7b9419c1f52aa09d715da0048789c5e8ec6c05f83592f15e9583ae795555a91c'
GAME_SHA='f96f2156060a39b6c7436adcfa8f7120767070eae4d68e3e4b86051656588c03'
WINTER_SHA='d7a7a490794fbfe440a20ea1f63835752b54bd52fdb7a934cf781efe7e652fa9'
CORE_SHA='b90aa93112ee396008e5968bb7844097b9bc7219eee66a00e58e712859b3c9ce'
CACHE_SHA='c06540312d96ec7a20d670d746dd584ea84e683ea7b4799072ef465e17ba08c1'
SOURCE_PLAN_SHA='c476e332a9a8bed4ae7188f5fbc8c782d6d1ca589d98b7f982b64d8a5169e1ae'
CERT_SHA='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
DOWNLOAD_HELPER_SHA='07dbc55c07aa80f93f672fbd03aff62b2bce62475bda0889de42d4c5218c4f3d'
TOOLS={'url':'https://dl.google.com/android/repository/build-tools_r36_linux.zip','bytes':63737259,'sha1':'b0b6376977657e8ad9b969bacf4093601da2c6fb'}
WINTER_CHANGED={'assets/unified/ui/original/scenes/'+n+'.json' for n in ('download','graphics','home','prepare','servers','settings','sound','topup')}
REPLACED={'AndroidManifest.xml','classes15.dex','assets/unified/source-plan.json','assets/unified/target-manifest.json'}|WINTER_CHANGED
SHADOWS={'armeabi-v7a':'03ed46e712767f2b839778299f94e1865bf3a8cd82bf76885427480033b72ed7','arm64-v8a':'ab9676ad8e151fde0a84498e2c499c8f01da78e0a6018a99e98e935d7269ee76'}
RENDERER={'armeabi-v7a':'4a49494929ab2de28b01142b69fb0c0c992016d6ac43d72bd7e39da6eaf8af5a','arm64-v8a':'8cdf1bfc60723c507b29fd5e40af1c7cbd28c449fd93ab1a213c4703e446487f'}
FRAME_PARTS=tuple('game.part-'+str(i).zfill(3) for i in range(6))

def sha(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def read(path):return json.loads(pathlib.Path(path).read_text('utf8'))
def byte_sha(raw):return hashlib.sha256(raw).hexdigest()
def require(test,reason):
 if not test:raise ValueError(reason)

def validate_proofs(m,directory):
 """Strict fixture/cache evidence has a deliberately narrower scope than gameplay."""
 v=read(directory/'verification.json')
 require(v['gameAPK_SHA256']==GAME_SHA and v['signatureV2Verified'] is True,'Verification APK identity differs')
 q=read(directory/'qa-android-migration.json')
 require(q['status']=='passed' and q['gameAPK_SHA256']==GAME_SHA and q['apkSHA256']==GAME_SHA,'Android QA is pending or identifies another APK')
 require(q['cacheManifestSHA256']==CACHE_SHA and q['filesVerified']==313 and q['changedFiles']==7,'Android cache QA differs')
 require(all(q.get(k) is True for k in ('sameAppUID','preferencesPreserved','sixLocalSettingsPreserved','idempotentSecondPrepare')),'Android update/idempotency checks missing')
 require(q['recoveryLegacy2']=={'oldG20':True,'previousHD':True} and q['UIAssetsPreserved191'] is True and q['UIAssetsChecked']==191 and q['winterUIBaseAPK_SHA256']==WINTER_SHA and q['forcedGameStart'] is False,'Legacy recovery/UI/no-force proof differs')
 require(v['androidMigrationSHA256']==sha(directory/'qa-android-migration.json'),'Android proof hash differs')
 require(q['componentMigrationAPK_SHA256']=='239349c39119d9489d18c410c23d256a34986a17e73eb40fed86150d6a91d6b7' and q['componentReuseVerified'] is True and q['finalAPK313Recheck'] is True and q['finalAPKIdempotentPrepare'] is True,'Final APK/cache component reuse proof missing')
 reuse=read(directory/'qa-component-reuse.json')
 require(sha(directory/'qa-component-reuse.json')==q['componentReuseProof']['sha256'] and v['componentReuseSHA256']==q['componentReuseProof']['sha256'],'Raw component reuse proof hash differs')
 require(reuse['componentMigrationAPK_SHA256']==q['componentMigrationAPK_SHA256'] and reuse['finalAPK_SHA256']==GAME_SHA and all(reuse.get(k) is True for k in ('allDEXByteIdentical','allNativeLibrariesByteIdentical','cachePayloadsAndTargetPlanByteIdentical')),'Migration component bytes differ from final APK')
 winter=read(directory/'ui-winter207.json')
 require(winter['winterAPK_SHA256']==WINTER_SHA and winter['winterUIEntries']==191 and set(winter['changedUIEntries'])==WINTER_CHANGED and winter['uiSourceLock']==m['winterUI']['entries'],'Winter UI proof differs')
 require(v['winterUIProofSHA256']==sha(directory/'ui-winter207.json'),'Winter UI proof hash differs')
 for name,stored in (('qa-shadow-file.json',False),('qa-shadow-apk.json',True)):
  r=read(directory/name)
  require(r['passed'] is True and r['exitCode']==0 and r['checks']==28 and r['failures']==0,'Native fixture failed')
  require(r['storedAPK'] is stored and r['sourceSHA256']['scene_shadow_bridge.cpp']==CORE_SHA,'Native fixture source/storage differs')
  require(r['realGame'] is False and r['realGPU'] is False,'Fixture cannot represent a Game/GPU proof')
  require(r['nativeStats']['upgraded']==4 and r['nativeStats']['allocationFallback']==1 and r['nativeStats']['nativeExceptions']==1,'Native cap/fallback/exception coverage missing')
  require(v['nativeFixtureSHA256'][name]==sha(directory/name),'Native raw fixture proof hash differs')
 p=read(directory/'assets-promotion.json');b=read(directory/'assets-candidate-build.json');a=read(directory/'assets-txt-alpha.json')
 require(p['status']=='validated' and p['newHigherResolutionTextures']==325 and p['retainedOriginalTextures']==22 and p['allOriginalAlphaModesAndGLFormatsPreserved'] is True,'Asset promotion not validated')
 require(b['basePinnedFilesVerified']==313 and b['basePinnedFilesPassed']==313 and b['changedFiles']==7 and b['higherResolutionTextures']==325,'Asset build checks differ')
 require(a['passed'] is True and a['all47AliasesResolveToExistingExplicitTexturesWithoutCycles'] is True and a['textureNamesAndOrderPreserved'] is True and a['everyOriginalAlphaModePreserved'] is True,'Asset alias/material declarations failed')
 require(a['donorImgPngAndDimensionFieldsCopiedExactly']==325 and a['retainedOriginalWholeMetadataRows']==22 and a['aliasedRowsPreserved']==47,'Full texture metadata rows were not preserved')
 require(len(p['files'])==7 and {r['path']:r['sha256'] for r in p['files']}=={r['after']['path']:r['after']['sha256'] for r in m['promotedCacheFiles']},'Asset proof does not identify packaged cache files')
 require(all(v['assetProofSHA256'][name]==sha(directory/name) for name in ('assets-promotion.json','assets-candidate-build.json','assets-txt-alpha.json')),'Asset proof hash differs')
 backup=read(directory/'source-backup.json')
 require(backup['roundTripVerified'] is True and backup['keyUploaded'] is False and backup['file']=='scene-source.zip.enc','Encrypted backup not verified/private')
 require(backup['sha256']==m['payloads']['scene-source.zip.enc']['sha256'] and backup['gameAPK_SHA256']==GAME_SHA and backup['nativeShadowCoreSHA256']==CORE_SHA,'Backup snapshot identity differs')
 require(backup['sourceSnapshotSHA256']==v['sourceSnapshotSHA256'],'Source snapshot backup mismatch')
 return v

def validate_apk(base,game,m,winter=None):
 signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I))
 with zipfile.ZipFile(base) as old,zipfile.ZipFile(game) as new:
  require(new.testzip() is None and len(set(new.namelist()))==len(new.namelist()),'APK ZIP integrity failed')
  before={n for n in old.namelist() if not signature(n)};after={n for n in new.namelist() if not signature(n)}
  require(set(m['replacedEntries'])==REPLACED and len(m['addedEntries'])==11,'Unexpected change contract')
  require(after-before==set(m['addedEntries']) and not before-after,'Unreviewed APK membership change')
  require(len(before-REPLACED)==2324,'Unexpected preserved baseline count')
  for n in before-REPLACED:require(old.read(n)==new.read(n),'Preserved component changed: '+n)
  for n,row in {**m['replacedEntries'],**m['addedEntries']}.items():
   raw=new.read(n);require(len(raw)==row['bytes'] and byte_sha(raw)==row['sha256'],'APK replacement/addition differs: '+n)
  ui={n for n in after if n.startswith('assets/unified/ui/')}
  require(len(ui)==191 and ui==set(m['winterUI']['entries']),'Winter UI inventory differs')
  for n,row in m['winterUI']['entries'].items():require(len(new.read(n))==row['bytes'] and byte_sha(new.read(n))==row['sha256'],'Winter UI payload differs')
  if winter is not None:
   require(sha(winter)==WINTER_SHA,'Winter source APK hash differs')
   with zipfile.ZipFile(winter) as winter_zip:
    require({n for n in winter_zip.namelist() if n.startswith('assets/unified/ui/')}==ui and all(winter_zip.read(n)==new.read(n) for n in ui),'Latest published winter UI was not preserved')
  require(not any(n.startswith('lib/x86') for n in after-before),'Test ABI leaked into Game')
  for abi,expected in SHADOWS.items():
   n='lib/'+abi+'/librrpshadows.so';raw=new.read(n)
   require(raw[:4]==b'\x7fELF' and byte_sha(raw)==expected and struct.unpack_from('<H',raw,18)[0]==({'armeabi-v7a':40,'arm64-v8a':183}[abi]),'Invalid scene ARM library')
   is64=raw[4]==2;h=struct.unpack_from('<16sHHIQQQIHHHHHH' if is64 else '<16sHHIIIIIHHHHHH',raw)
   ph=[struct.unpack_from('<IIQQQQQQ' if is64 else '<IIIIIIII',raw,h[5]+i*h[9]) for i in range(h[10])]
   require(all(p[7]>=16384 for p in ph if p[0]==1),'Scene ELF not16K aligned')
   require(byte_sha(new.read('lib/'+abi+'/librrprender.so'))==RENDERER[abi],'Preserved native renderer changed')
  require(byte_sha(new.read('assets/unified/target-manifest.json'))==CACHE_SHA and byte_sha(new.read('assets/unified/source-plan.json'))==SOURCE_PLAN_SHA,'Cache pins differ')
  target=read_json_bytes(new.read('assets/unified/target-manifest.json'));require(len(target['files'])==313,'Cache catalogue count differs')
  rows={r['path']:r for r in target['files']}
  for r in m['promotedCacheFiles']:
   require(rows[r['path']]==r['after'],'Promoted target row differs')
   entry=new.getinfo('assets/'+r['androidAsset']);raw=new.read(entry)
   require(entry.compress_type==zipfile.ZIP_STORED and len(raw)==r['after']['size'] and byte_sha(raw)==r['after']['sha256'],'Promoted payload differs')
 return len(before-REPLACED)

def read_json_bytes(raw):return json.loads(raw.decode('utf8'))

def stream_decode(frame,out,expected,dictionary):
 decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=2**29);size=0
 pending=out.with_suffix(out.suffix+'.pending')
 try:
  with frame.open('rb') as raw,decoder.stream_reader(raw) as stream,pending.open('wb') as dest:
   while block:=stream.read(1024*1024):
    size+=len(block);require(size<=expected['bytes'],'Oversized reconstructed artifact');dest.write(block)
  require(size==expected['bytes'] and sha(pending)==expected['sha256'],'Signed artifact reconstruction mismatch')
  pending.replace(out)
 finally:
  if pending.exists():pending.unlink()

def main():
 require(zstandard.__version__=='0.25.0','Pinned decoder required')
 m=read(HERE/'metadata.json')
 require(m['version']=='2.2.0' and m['versionCode']==89 and m['package']=='com.russiarp.client','Unexpected release identity')
 require(m['base']['sha256']==BASE_SHA and m['base']['bytes']==179545229 and m['game']['sha256']==GAME_SHA and m['game']['bytes']==233666765 and m['certificateSHA256']==CERT_SHA,'Unexpected pinned APK/certificate')
 require(m['winterUI']['sha256']==WINTER_SHA and m['winterUI']['bytes']==180843474,'Unexpected winter UI source APK')
 require(m['tools']==TOOLS,'Official pinned signature verifier differs')
 for name,row in m['payloads'].items():
  require(pathlib.PurePosixPath(name).name==name,'Payload traversal rejected')
  p=HERE/name;require(p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Release payload differs: '+name)
 validate_proofs(m,HERE)
 work=pathlib.Path(sys.argv[1]).resolve();work.mkdir(parents=True,exist_ok=True)
 helper=pathlib.Path.cwd()/'android/russia-rp/unified-2.0.1/cache'
 require(sha(helper/'download_pinned.py')==DOWNLOAD_HELPER_SHA,'Pinned download helper differs')
 sys.path.insert(0,str(helper))
 from download_pinned import download
 import create_transport_dictionary as transport
 base=download(m['base']['url'],m['base']['bytes'],m['base']['sha256'],'base-2.1.0.apk',work)
 winter=download(m['winterUI']['url'],m['winterUI']['bytes'],m['winterUI']['sha256'],'ui-2.0.7.apk',work)
 source=m['dictionary']['sourceArchive'];require(source==transport.ARCHIVE,'Public dictionary source differs')
 archive=download(source['url'],source['size'],source['sha256'],'Weik.zip',work)
 dictionary_file=work/'transport-dictionary.bin';proof=transport.build(base,archive,dictionary_file)
 require(proof['size']==m['dictionary']['bytes'] and proof['sha256']==m['dictionary']['sha256'],'Raw dictionary differs')
 dictionary=zstandard.ZstdCompressionDict(dictionary_file.read_bytes(),dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 game=work/m['game']['name'];require(game.parent==work and game.name=='RUSSIA-RP-2.2.0.apk','Unexpected output path')
 compressed=m['compressedGame']
 require(compressed['bytes']==3484749 and tuple(p['name'] for p in compressed['parts'])==FRAME_PARTS,'Unexpected compressed frame contract')
 frame=work/'game.zst';pending=work/'game.zst.pending';total=0
 try:
  with pending.open('wb') as out:
   for row in compressed['parts']:
    raw=(HERE/row['name']).read_bytes()
    require(len(raw)<=600000 and len(raw)==row['bytes'] and byte_sha(raw)==row['sha256'],'Compressed frame part differs')
    total+=len(raw);require(total<=compressed['bytes'],'Oversized compressed frame');out.write(raw)
  require(total==compressed['bytes'] and sha(pending)==compressed['sha256'],'Whole compressed frame hash differs')
  pending.replace(frame)
 finally:
  if pending.exists():pending.unlink()
 stream_decode(frame,game,m['game'],dictionary)
 preserved=validate_apk(base,game,m,winter)
 sdk=download(m['tools']['url'],m['tools']['bytes'],m['tools']['sha1'],'build-tools.zip',work,algorithm='sha1')
 with zipfile.ZipFile(sdk) as z:
  names=[n for n in z.namelist() if n.endswith('/lib/apksigner.jar')];require(len(names)==1,'Ambiguous signature verifier')
  jar=work/'apksigner.jar';jar.write_bytes(z.read(names[0]))
 result=subprocess.run(['java','-jar',str(jar),'verify','--verbose','--print-certs',str(game)],capture_output=True,text=True,check=True).stdout
 require('Verified using v2 scheme (APK Signature Scheme v2): true' in result and CERT_SHA in result,'APK v2 signer mismatch')
 (work/'signature-verification.txt').write_text(result,encoding='utf8')
 proof={'version':'2.2.0','versionCode':89,'gameSHA256':sha(game),'gameBytes':game.stat().st_size,'signatureV2Verified':True,'preservedCoreEntries':preserved,'uiEntriesPreserved':191,'winterSourceAPK_SHA256':sha(winter),'promotedCacheFiles':7,'nativeFixtureChecks':56,'dictionarySHA256':sha(dictionary_file),'privateSourceKeyUploaded':False,'physicalGameFrameVerified':False}
 (work/'transport-verification.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8');print(json.dumps(proof))
if __name__=='__main__':main()
