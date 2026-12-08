"""Generate a standalone 2.4.0 validator from the audited 2.3.0 transport reader.
Only writes this owned folder; no production artifacts or private files are read.
"""
from pathlib import Path
R=Path(__file__).resolve().parent
W=R.parents[2]
def between(s,start,end,new):
 assert s.count(start)==1 and s.count(end)==1
 return s.split(start)[0]+new+'\n'+end+s.split(end)[1]
def main():
 s=(W/'work/render-upgrade-20261207/reconstruct_release_MERGED.py').read_text('utf8')
 for a,b in [('187970f1fec15c4814142d73aeffece8bc7b93abcce2ca7785632695aeec129b','bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'),('BASE_BYTES=374835940','BASE_BYTES=374172468'),("EXPECTED_FULL_SHA256='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'","EXPECTED_FULL_SHA256='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'"),('EXPECTED_FULL_BYTES=374172468','EXPECTED_FULL_BYTES=374443077'),('db6be6b98843254aea068506f80ced32ed804c65421828c7f5b7acf33eded726','5270c6dd9a578e4b5060b51117d93aedf3edd0fd7a8b72bcfe91d35baf5c666c'),('EXPECTED_COMPAT_BYTES=374836020','EXPECTED_COMPAT_BYTES=374225989'),("EXPECTED_SOURCE_SHA256='8db7dbf25992cd53cff75a27ff787a37b9735f0b9d0e1ca8421a4e9065c15511'","EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'"),('EXPECTED_SOURCE_BYTES=3567786',"EXPECTED_SOURCE_BYTES=0\nEXPECTED_QA_SHA256='PENDING_FROZEN_QA'\nEXPECTED_EVIDENCE={}\nRESOURCE_SHA256='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'\nRESOURCE_BYTES=33933648\nCACHE_PIN='9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784'\nSOURCE_PLAN_SHA256='4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522'\nLEGACY_PIN='cdac921455f07901c5f51e73552b2fd1de2beac5421a12c5f5b55cd6ad99ae68'\nCACHE_GATE_DEX_SHA256='72e0f1ae335cdac104090bc21e4975cde5f12d084fa84f209fc24c1171a645d7'")]:
  assert a in s,a;s=s.replace(a,b)
 s=s.replace("'rrp-render230-release-v1'","'rrp-render240-release-v1'").replace("'2.3.0'","'2.4.0'").replace("'2.3.0-compat'","'2.4.0-compat'").replace('RUSSIA-RP-2.2.2.apk','RUSSIA-RP-2.3.0.apk').replace('RUSSIA-RP-2.3.0-compat.apk','RUSSIA-RP-2.4.0-compat.apk')
 s=s.replace('MAX_PART_BYTES=600000','MAX_PART_BYTES=384000')
 # The new full output name must not rewrite the baseline name in main().
 s=s.replace("expected={'full':('RUSSIA-RP-2.3.0.apk'","expected={'full':('RUSSIA-RP-2.4.0.apk'")
 s=s.replace("m['versionCode']==93","m['versionCode']==94").replace("'versionCode':93","'versionCode':94")
 old="require(exports=={prefix+n for n in names},'Unexpected own ELF JNI/test/runtime export')"
 new="expected={prefix+n for n in names}\n if kind=='renderer':expected|={'RRP_Renderer_WorldBoundarySession_v1','RRP_Renderer_BeforeHUD_v1'}\n require(exports==expected,'Unexpected own ELF JNI/private/runtime export')"
 assert old in s;s=s.replace(old,new)
 s=between(s,'def validate_apk(base,target,m,profile):','def validate_qa(m,native):',APKC)
 s=between(s,'def validate_qa(m,native):','def source_backup(m,outdir):',QAC)
 # Resource ZIP is byte-pinned, rebuilt from already public bounded parts.
 s=s.replace('def main():',RESOURCE+'\ndef main():')
 s=s.replace("validate_qa(m,results['full']['ownLibraries']);backup=source_backup(m,outdir)","validate_qa(m,results['full']['ownLibraries']);backup=source_backup(m,outdir);resource=resource_pack(m,outdir)")
 s=s.replace("'sourceBackup':backup,'physicalARMGameVerified'","'sourceBackup':backup,'resourcePack':resource,'gameBridgeInstalled':False,'physicalARMGameVerified'")
 s=s.replace("backup['roundTripVerified']is True and backup['keyUploaded']is False","backup['roundTripVerified']is True and backup['independentDecryptionVerified']is True and backup['allMemberHashesVerified']is True and backup['privateKeyIncluded']is False and backup['keyUploaded']is False")
 s=s.replace("and size(EXPECTED_SOURCE_BYTES,MAX_SOURCE_BYTES)","and size(EXPECTED_SOURCE_BYTES,MAX_SOURCE_BYTES)and digest(EXPECTED_QA_SHA256)and len(EXPECTED_EVIDENCE)>=11")
 target=R/'reconstruct_release.py'
 if target.exists():assert target.read_text('utf8')==s,'Refusing to overwrite changed validator'
 else:target.write_text(s,encoding='utf8',newline='\n')
 print(target)

APKC='''def validate_apk(base,target,m,profile):
 row=m['profiles'][profile];signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\\.MF|[^/]+\\.(RSA|DSA|EC|SF))',n,re.I))
 replaced={'AndroidManifest.xml','classes15.dex','assets/unified/source-plan.json','assets/unified/target-manifest.json'}
 if profile=='full':replaced|={f'lib/{abi}/{name}'for abi in('armeabi-v7a','arm64-v8a')for name in('librrprender.so','librrpshadows.so')}
 added={'assets/render-upgrade-240/feature.json','assets/render-upgrade-240/licenses/AMD-CAS.txt','assets/unified/legacy-resource-target-manifest.json'};native={}
 require(set(row['modifiedEntries'])==replaced and set(row['addedEntries'])==added,'Profile entry allowlist differs')
 with zipfile.ZipFile(base)as old,zipfile.ZipFile(target)as new:
  require(len(new.namelist())==len(set(new.namelist()))and new.testzip()is None,'APK ZIP duplicate/CRC')
  before={n for n in old.namelist()if not signature(n)};after={n for n in new.namelist()if not signature(n)}
  require(bool(before) and after==before|added,'APK inventory differs')
  for n in sorted(before-replaced):require(old.read(n)==new.read(n),'Preserved member differs: '+n)
  for n,p in {**row['modifiedEntries'],**row['addedEntries']}.items():
   b=new.read(n);require(set(p)=={'bytes','sha256'}and len(b)==p['bytes']and bh(b)==p['sha256'],'Reviewed member differs')
  dex={n for n in before if re.fullmatch(r'classes\\d*\\.dex',n)}
  require(len(dex)==15 and dex&replaced=={'classes15.dex'},'DEX change boundary differs')
  raw=new.read('classes15.dex')
  require(bh(raw)==CACHE_GATE_DEX_SHA256 and raw[:4]==b'dex\\n' and hashlib.sha1(raw[32:]).digest()==raw[12:32],'DEX SHA1/pinned identity differs')
  import zlib
  require(zlib.adler32(raw[12:])&0xffffffff==struct.unpack_from('<I',raw,8)[0]and CACHE_PIN.encode()in raw,'DEX checksum/compiled PIN differs')
  ui=[n for n in before if n.startswith('assets/unified/ui/')];require(bool(ui)and not(set(ui)&replaced),'Base UI boundary differs')
  for n,d in [('assets/unified/target-manifest.json',CACHE_PIN),('assets/unified/source-plan.json',SOURCE_PLAN_SHA256),('assets/unified/legacy-resource-target-manifest.json',LEGACY_PIN)]:require(bh(new.read(n))==d,'Cache catalog pin differs')
  targets=json.loads(new.read('assets/unified/target-manifest.json'));sources=json.loads(new.read('assets/unified/source-plan.json'))
  require(targets['generation']==23 and targets['baseGeneration']==22 and len(targets['files'])==313 and targets['sourceManifestSHA256']==SOURCE_PLAN_SHA256,'Cache migration scope differs')
  pack=sources['sources']['resourcePack']
  require(pack['sha256']==RESOURCE_SHA256 and pack.get('size',pack.get('bytes'))==RESOURCE_BYTES and pack['url']=='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-'+RESOURCE_SHA256+'.zip','Immutable resource URL/pin differs')
  feature=json.loads(new.read('assets/render-upgrade-240/feature.json'))
  require(feature['schema']=='rrp-render-upgrade240-v1'and feature['profile']==profile and feature['versionCode']==94 and feature['baseAPK_SHA256']==BASE_SHA256 and feature['physicalARMGameVerified']is False and feature['cacheGeneration']==23 and feature['mipTextureCount']==243,'Feature scope/identity differs')
  require(feature['cacheGateOnlyDEXChange']is True and feature['allWinterUIPreserved']is True,'Feature preservation claims differ')
  require(bh(new.read('assets/render-upgrade-240/licenses/AMD-CAS.txt'))=='0fe407ba13afa990965723efc22772a6ad2fb4ee92fe3d76f2fc6791dab444c1','AMD notice differs')
  if profile=='full':
   for abi in('armeabi-v7a','arm64-v8a'):
    for lib,kind in(('librrprender.so','renderer'),('librrpshadows.so','scene')):n=f'lib/{abi}/{lib}';native[n]=own_elf(new.read(n),abi,kind)
 return {'strictPreservedEntries':len(before-replaced),'all14OtherDEXPreserved':True,'cacheGateOnlyDEXChange':True,'cacheGeneration':23,'allBaseUIPreserved':True,'baseUIEntries':len(ui),'baseDEXEntries':len(dex),'GameAndMultiplayerPreserved':True,'gameBridgeInstalled':False,'ownLibraries':native}
'''
QAC='''def validate_qa(m,native):
 require(bh((HERE/'qa.json').read_bytes())==EXPECTED_QA_SHA256,'Frozen QA receipt differs')
 q=read(HERE/'qa.json');expected={k:m['profiles'][k]['sha256']for k in('full','compat')}
 require(q['schema']=='rrp-render240-qa-v1'and q['status']=='passed'and q['profileAPKSHA256']==expected and q['physicalARMGameVerified']is False and q['gameBridgeInstalled']is False,'QA identity/scope differs')
 require(q['nativeLibrarySHA256']=={n:r['sha256']for n,r in native.items()},'QA/native artifact binding differs')
 rows=q['validations'];require(isinstance(rows,list)and len(rows)==len(EXPECTED_EVIDENCE),'QA evidence inventory differs')
 require({r['name']for r in rows}==set(EXPECTED_EVIDENCE),'Required QA seals absent/duplicated')
 for r in rows:
  name=r['name'];require(leaf(name)and r['passed']is True and digest(r['reportSHA256'])and r['reportSHA256']==EXPECTED_EVIDENCE[name],'QA seal identity differs')
  require(name in m['payloads']and sha(HERE/name)==r['reportSHA256'],'QA evidence bytes differ')
  require(bool(r['scope'])and bool(r['limits']),'QA scope/limits absent')
  require(isinstance(r.get('sourceBinding'),dict)and bool(r['sourceBinding'])and isinstance(r.get('artifactBinding'),dict)and bool(r['artifactBinding']),'QA source/artifact binding absent')
 a=q['appUpdate'];require(a['passed']is True and a['sameAppUID']is True and a['preferencesPreserved']is True and a['forcedGameStart']is False and a['clientActivityStarted']is False and a['productionConnectionsAttempted']is False,'Android update scope/proof differs')
'''
RESOURCE='''def resource_pack(m,outdir):
 row=m['resourcePack'];name='resources-'+RESOURCE_SHA256+'.zip'
 require(row['name']==name and row['bytes']==RESOURCE_BYTES and row['sha256']==RESOURCE_SHA256,'Frozen resource pack differs')
 ps=parts(m,row,'resource',64*1024**2);target=outdir/name
 require(not target.exists()and not target.is_symlink(),'Resource output exists')
 with target.open('xb')as f:
  for p in ps:f.write((HERE/p['name']).read_bytes())
 require(target.stat().st_size==RESOURCE_BYTES and sha(target)==RESOURCE_SHA256,'Resource reconstruction differs')
 with zipfile.ZipFile(target)as z:require(len(z.namelist())==len(set(z.namelist()))and z.testzip()is None,'Resource ZIP duplicate/CRC')
 return {'name':name,'sha256':RESOURCE_SHA256,'bytes':RESOURCE_BYTES,'cacheGeneration':23}
'''
if __name__=='__main__':main()
