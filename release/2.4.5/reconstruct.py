"""Reconstruct two exact, already-signed RUSSIA RP APKs and encrypted source.
No signing key, donor execution, game startup, or server change is required.
"""
import hashlib,json,pathlib,re,struct,subprocess,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA256='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'
BASE_BYTES=375250325
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
# Fail closed until parent freezes the final APK and authenticated source.
EXPECTED_FULL_SHA256='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'
EXPECTED_FULL_BYTES=375270889
EXPECTED_COMPAT_SHA256='2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55'
EXPECTED_COMPAT_BYTES=375250409
EXPECTED_SOURCE_SHA256='dd13f588e60d99d27ac950a579d2c89355ceca7613068308543176c23593a73c'
EXPECTED_SOURCE_BYTES=8301181
EXPECTED_QA_SHA256='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b'
EXPECTED_EVIDENCE={'apk245-static-independent-qualification.json': '28b1a9c31fa64f058e05c277638a453ecd791188ef2b95916599bdba046244a2', 'graphics245-integration-independent-qualification.json': '6c7ac51994e6e95459302e359325a274101015403c3b6d9b1438bf465c3ff037', 'scene245-abi-independent-qualification.json': '5124030b22bc5cd4daa0775cbe2c7e9bc52d3c21c46e66d02f521862e4b42c33', 'selector-optimization-independent-qualification.json': '55d9de0ce0b5e1d6eba625059b4ce3a7ad3467f7a1e080a411db04dc72b43692', 'shader-byte-equivalence-independent-qualification.json': 'f8794345182aa3dd12ca5ea517656ea8a2a0b482ab8832fdd7ecadfeac5cffd5'}
REQUIRED_EVIDENCE=frozenset(['apk245-static-independent-qualification.json', 'graphics245-integration-independent-qualification.json', 'scene245-abi-independent-qualification.json', 'selector-optimization-independent-qualification.json', 'shader-byte-equivalence-independent-qualification.json'])
RESOURCE_SHA256='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'
RESOURCE_BYTES=33933648
RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0','url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-'+RESOURCE_SHA256+'.zip','bytes':RESOURCE_BYTES,'sha256':RESOURCE_SHA256}
CACHE_PIN='9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784'
SOURCE_PLAN_SHA256='4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522'
LEGACY_PIN='cdac921455f07901c5f51e73552b2fd1de2beac5421a12c5f5b55cd6ad99ae68'
CACHE_GATE_DEX_SHA256='72e0f1ae335cdac104090bc21e4975cde5f12d084fa84f209fc24c1171a645d7'
MAX_PART_BYTES=384000
MAX_FRAME_BYTES=32*1024**2
MAX_SOURCE_BYTES=512*1024**2
def require(test,reason):
 if not test:raise ValueError(reason)
def bh(b):return hashlib.sha256(b).hexdigest()
def sha(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(path):return json.loads(pathlib.Path(path).read_text('utf8'))
def digest(s):return isinstance(s,str)and re.fullmatch('[0-9a-f]{64}',s)is not None
def leaf(s):
 return isinstance(s,str)and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',s)is not None and re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?',s)is None
def size(n,maximum):return type(n)is int and 0<n<=maximum
def payloads(m):
 require(type(m['payloads'])is dict and 0<len(m['payloads'])<=2048,'Payload inventory invalid')
 for name,row in m['payloads'].items():
  require(leaf(name)and set(row)=={'bytes','sha256'}and size(row['bytes'],MAX_SOURCE_BYTES)and digest(row['sha256']),'Unsafe payload descriptor')
  p=HERE/name;require(not p.is_symlink()and p.is_file()and p.stat().st_size==row['bytes']and sha(p)==row['sha256'],'Payload differs: '+name)
 for name in('qa.json','source-backup.json'):require(name in m['payloads'],'Required proof is not hashed: '+name)
def parts(m,row,prefix,maximum):
 require(size(row['bytes'],maximum)and digest(row['sha256'])and isinstance(row['parts'],list)and 0<len(row['parts'])<=1024,'Invalid transport descriptor')
 require(sum(x['bytes']for x in row['parts'])==row['bytes'],'Part byte total differs')
 for i,p in enumerate(row['parts']):
  require(set(p)=={'name','bytes','sha256'}and p['name']==prefix+f'.part-{i:03d}'and size(p['bytes'],MAX_PART_BYTES)and digest(p['sha256']),'Unsafe/out-of-order transport part')
  require(p['name']in m['payloads']and m['payloads'][p['name']]=={'bytes':p['bytes'],'sha256':p['sha256']},'Part is not bound to payload inventory')
 return row['parts']
def own_elf(raw,abi,kind):
 require(raw[:4]==b'\x7fELF'and raw[5]==1,'Invalid own ELF')
 bits=raw[4];machine=struct.unpack_from('<H',raw,18)[0]
 require((bits,machine)==((1,40)if abi=='armeabi-v7a'else(2,183)),'Wrong own ELF ABI')
 if bits==2:
  ph=struct.unpack_from('<Q',raw,32)[0];psz,pnum=struct.unpack_from('<HH',raw,54);sh=struct.unpack_from('<Q',raw,40)[0];ssz,snum=struct.unpack_from('<HH',raw,58);sf='<IIQQQQIIQQ';syf='<IBBHQQ'
 else:
  ph=struct.unpack_from('<I',raw,28)[0];psz,pnum=struct.unpack_from('<HH',raw,42);sh=struct.unpack_from('<I',raw,32)[0];ssz,snum=struct.unpack_from('<HH',raw,46);sf='<IIIIIIIIII';syf='<IIIBBH'
 require(ph+psz*pnum<=len(raw)and sh+ssz*snum<=len(raw)and pnum<=256 and snum<=1024,'ELF table bounds')
 aligns=[]
 for i in range(pnum):
  p=struct.unpack_from('<IIQQQQQQ'if bits==2 else'<IIIIIIII',raw,ph+i*psz)
  if p[0]==1:
   off,va=(p[2],p[3])if bits==2 else(p[1],p[2]);require(p[7]>=16384 and(va-off)%16384==0,'Own ELF is not16KiB aligned');aligns.append(p[7])
 require(bool(aligns),'Missing LOAD segments')
 sections=[struct.unpack_from(sf,raw,sh+i*ssz)for i in range(snum)];exports=set()
 for s in sections:
  if s[1]!=11:continue
  require(s[6]<snum and s[9]==struct.calcsize(syf)and s[4]+s[5]<=len(raw),'ELF dynsym bounds');st=sections[s[6]];require(st[4]+st[5]<=len(raw),'ELF string bounds');strings=raw[st[4]:st[4]+st[5]]
  for off in range(s[4],s[4]+s[5],s[9]):
   t=struct.unpack_from(syf,raw,off)
   if bits==2:n,info,other,idx,addr,count=t
   else:n,addr,count,info,other,idx=t
   if idx and(info>>4)in(1,2)and(other&3)==0:
    require(n<len(strings)and strings.find(b'\0',n)>=0,'ELF export name bounds');exports.add(strings[n:strings.find(b'\0',n)].decode('ascii'))
 names=('install','disable','getStatsJSON')if kind=='scene'else('onContextCreated','processFrame','requestShutdown','getStatsJSON')
 prefix='Java_com_russiarp_scene_ShadowBridge_'if kind=='scene'else'Java_com_russiarp_render_NativeRenderer_'
 expected={prefix+n for n in names}
 if kind=='renderer':expected|={'RRP_Renderer_WorldBoundarySession_v1','RRP_Renderer_BeforeHUD_v1'}
 require(exports==expected,'Unexpected own ELF JNI/private/runtime export')
 return {'sha256':bh(raw),'elfMachine':machine,'jniExports':sorted(exports),'loadAlignment':aligns}
def validate_apk(base,target,m,profile):
 row=m['profiles'][profile];signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I))
 replaced={'AndroidManifest.xml'}
 if profile=='full':replaced|={f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}
 added={'assets/render-upgrade-245/feature.json'};native={}
 require(set(row['modifiedEntries'])==replaced and set(row['addedEntries'])==added,'245 profile entry allowlist differs')
 with zipfile.ZipFile(base)as old,zipfile.ZipFile(target)as new:
  require(len(new.namelist())==len(set(new.namelist()))and new.testzip()is None,'APK ZIP duplicate/CRC')
  before={n for n in old.namelist()if not signature(n)};after={n for n in new.namelist()if not signature(n)}
  require(bool(before)and after==before|added,'APK inventory differs')
  for n in sorted(before-replaced):require(old.read(n)==new.read(n),'Preserved244 member differs: '+n)
  for n,p in {**row['modifiedEntries'],**row['addedEntries']}.items():
   b=new.read(n);require(set(p)=={'bytes','sha256'}and len(b)==p['bytes']and bh(b)==p['sha256'],'Reviewed member differs')
  dex={n for n in before if re.fullmatch(r'classes\d*\.dex',n)}
  require(len(dex)==15 and not dex&replaced,'All15DEX boundary differs')
  ui=[n for n in before if n.startswith('assets/unified/ui/')];require(bool(ui)and not(set(ui)&replaced),'Base UI boundary differs')
  require(bh(new.read('assets/unified/target-manifest.json'))==CACHE_PIN and bh(new.read('assets/unified/source-plan.json'))==SOURCE_PLAN_SHA256,'Inherited cache23 pins differ')
  pack=json.loads(new.read('assets/unified/source-plan.json'))['sources']['resourcePack']
  require(pack['sha256']==RESOURCE_SHA256 and pack['size']==RESOURCE_BYTES and pack['url']==RESOURCE_REFERENCE['url'],'Existing2.4 immutable resource URL differs')
  feature=json.loads(new.read('assets/render-upgrade-245/feature.json'))
  require(feature['schema']=='rrp-render-upgrade245-v1'and feature['profile']==profile and feature['versionCode']==99 and feature['baseAPK_SHA256']==BASE_SHA256 and feature['physicalARMGameVerified']is False and feature['gameBridgeInstalled']is False and feature['samplerHookPhysicalGameVerified']is False and feature['nativeSamplerAdapterPresent']is True and feature['anisotropyOwnRequestCap']==4 and feature['gradientNumericPatchVersionsAccepted']is True and feature['skinnedMultiDirectionalEnabled']is True,'245 feature identity/scope differs')
  require(all(feature[k]is True for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled')),'245 inherited244 graphics profile differs')
  require(feature['selectorOptimizationEnabled']is(profile=='full')and feature['selectorOptimizationFullOnly']is True,'245 selector optimization profile differs')
  require({k:feature[k]for k in('matteQualifiedProfiles','prelitQualifiedProfiles','carQualifiedProfiles','secondarySpecularQualifiedProfiles')}=={'matteQualifiedProfiles':96,'prelitQualifiedProfiles':96,'carQualifiedProfiles':24,'secondarySpecularQualifiedProfiles':76},'245 inherited family-qualification counts differ')
  for abi in('armeabi-v7a','arm64-v8a'):
   own_elf(new.read(f'lib/{abi}/librrprender.so'),abi,'renderer')
   if profile=='full':n=f'lib/{abi}/librrpshadows.so';native[n]=own_elf(new.read(n),abi,'scene')
 return {'strictPreservedEntries':len(before-replaced),'all15DEXPreserved':True,'allCachePreserved':True,'cacheGeneration':23,'allBaseUIPreserved':True,'baseUIEntries':len(ui),'baseDEXEntries':15,'GameAndMultiplayerPreserved':True,'rendererByteExact24':True,'gameBridgeInstalled':False,'ownLibraries':native}

def validate_qa(m,native):
 require(bh((HERE/'qa.json').read_bytes())==EXPECTED_QA_SHA256,'Frozen245QA differs')
 q=read(HERE/'qa.json');expected={k:m['profiles'][k]['sha256']for k in('full','compat')}
 require(q['schema']=='rrp-render245-qa-v1'and q['status']=='passed'and q['baseAPK_SHA256']==BASE_SHA256 and q['profileAPKSHA256']==expected and q['physicalARMGameVerified']is False and q['gameBridgeInstalled']is False,'245QA identity/scope differs')
 require(q['nativeLibrarySHA256']=={n:r['sha256']for n,r in native.items()},'QA/scene artifact binding differs')
 rows=q['validations'];require(isinstance(rows,list)and len(rows)==len(EXPECTED_EVIDENCE)==5 and set(EXPECTED_EVIDENCE)==REQUIRED_EVIDENCE,'QA evidence count differs')
 require({r['name']for r in rows}==set(EXPECTED_EVIDENCE),'Required current245 seals absent/duplicated')
 for r in rows:
  name=r['name'];require(leaf(name)and r['passed']is True and r['reportSHA256']==EXPECTED_EVIDENCE[name]and name in m['payloads']and sha(HERE/name)==r['reportSHA256'],'Frozen245 evidence differs')
  require(bool(r['scope'])and bool(r['limits'])and isinstance(r.get('sourceBinding'),dict)and bool(r['sourceBinding'])and isinstance(r.get('artifactBinding'),dict)and bool(r['artifactBinding']),'QA scope/limits/bindings absent')
 require(q['appInstallationVerified']is False and bool(q['qualificationScope'])and bool(q['limits']),'245 component/static/LAB QA scope differs')
 require(q.get('appUpdate',{}).get('passed')is not True,'Unverified245 installation cannot claim a passed app update')
 require(not any(n.startswith('resource.part-')for n in m['payloads'])and 'resourcePack'not in m,'245 must reference inherited resources, not copy them')

def source_backup(m,outdir):
 row=m['sourceBackup'];backup=read(HERE/'source-backup.json')
 require(row['name']=='source.zip.enc'and row['sha256']==EXPECTED_SOURCE_SHA256 and row['bytes']==EXPECTED_SOURCE_BYTES,'Frozen encrypted source differs')
 require(backup['sha256']==row['sha256']and backup['bytes']==row['bytes']and backup['roundTripVerified']is True and backup['independentDecryptionVerified']is True and backup['allMemberHashesVerified']is True and backup['privateKeyIncluded']is False and backup['keyUploaded']is False,'Source backup receipt differs')
 require(backup['profileAPKSHA256']=={k:m['profiles'][k]['sha256']for k in('full','compat')},'Source backup is not bound to both APKs')
 ps=parts(m,row,'source',MAX_SOURCE_BYTES);target=outdir/'source.zip.enc';require(not target.exists()and not target.is_symlink(),'Source output exists')
 with target.open('xb')as f:
  for p in ps:
   with(HERE/p['name']).open('rb')as s:
    for b in iter(lambda:s.read(1048576),b''):f.write(b)
 require(target.stat().st_size==row['bytes']and sha(target)==row['sha256'],'Reassembled encrypted source differs')
 with target.open('rb')as f:header=f.read(60)
 require(len(header)==60 and header[:8]==b'RRPBK01\0','Source AES-GCM format differs')
 plain=struct.unpack_from('<Q',header,20)[0]
 require(plain+76==row['bytes']and plain==backup['plaintextBytes']and header[28:60].hex()==backup['plaintextSHA256'],'Source authenticated-header metadata differs')
 return {'sha256':sha(target),'bytes':target.stat().st_size,'authenticatedByPublisherRoundTrip':True,'privateKeyIncluded':False}

def main():
 require(len(sys.argv)==4,'Usage: reconstruct.py base.apk NEW_OUTPUT_DIRECTORY apksigner.jar')
 require(zstandard.__version__=='0.25.0','Pinned zstandard0.25.0 decoder required')
 require(digest(EXPECTED_FULL_SHA256)and size(EXPECTED_FULL_BYTES,512*1024**2)and digest(EXPECTED_COMPAT_SHA256)and size(EXPECTED_COMPAT_BYTES,512*1024**2)and digest(EXPECTED_SOURCE_SHA256)and size(EXPECTED_SOURCE_BYTES,MAX_SOURCE_BYTES)and digest(EXPECTED_QA_SHA256)and len(EXPECTED_EVIDENCE)==5 and set(EXPECTED_EVIDENCE)==REQUIRED_EVIDENCE,'Final reviewed APK/source pins are not frozen; reconstruction refused')
 m=read(HERE/'metadata.json');require(m['schema']=='rrp-render245-release-v1'and m['version']=='2.4.5'and m['versionCode']==99 and m['certificateSHA256']==CERT,'Release identity differs')
 require(m['base']['name']=='RUSSIA-RP-2.4.4.apk'and m['base']['sha256']==BASE_SHA256 and m['base']['bytes']==BASE_BYTES,'Base descriptor differs');require(set(m['profiles'])=={'full','compat'},'Profile set differs');payloads(m)
 base=pathlib.Path(sys.argv[1]).resolve();outdir=pathlib.Path(sys.argv[2]).resolve();outdir.mkdir(parents=True,exist_ok=True);require(not outdir.is_symlink(),'Unsafe output directory')
 base_raw=base.read_bytes();require(len(base_raw)==BASE_BYTES and bh(base_raw)==BASE_SHA256,'Signed base bytes differ');dictionary=zstandard.ZstdCompressionDict(base_raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 expected={'full':('RUSSIA-RP-2.4.5.apk','2.4.5',EXPECTED_FULL_SHA256,EXPECTED_FULL_BYTES),'compat':('RUSSIA-RP-2.4.5-compat.apk','2.4.5-compat',EXPECTED_COMPAT_SHA256,EXPECTED_COMPAT_BYTES)};results={};signer=pathlib.Path(sys.argv[3]).resolve()
 for profile,(name,version,digest_value,count)in expected.items():
  row=m['profiles'][profile];require((row['name'],row['version'],row['sha256'],row['bytes'])==(name,version,digest_value,count),'Reviewed profile differs')
  ps=parts(m,row['compressed'],profile,MAX_FRAME_BYTES);frame=b''.join((HERE/p['name']).read_bytes()for p in ps);require(len(frame)==row['compressed']['bytes']and bh(frame)==row['compressed']['sha256'],'Compressed frame differs')
  parameters=zstandard.get_frame_parameters(frame);require(parameters.content_size==count and parameters.window_size<=512*1024**2,'Frame allocation contract differs')
  # zstandard max_window_size units are KiB, unlike frame.window_size bytes.
  decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=512*1024);raw=decoder.decompress(frame,max_output_size=count,allow_extra_data=False)
  require(len(raw)==count and bh(raw)==digest_value,'Exact signed APK reconstruction failed');target=outdir/name;require(not target.exists()and not target.is_symlink(),'APK output exists')
  with target.open('xb')as f:f.write(raw)
  del raw;result=validate_apk(base,target,m,profile)
  p=subprocess.run(['java','-jar',str(signer),'verify','--verbose','--print-certs',str(target)],capture_output=True,text=True);text=p.stdout+p.stderr
  require(p.returncode==0 and CERT in text.lower()and 'Verified using v2 scheme (APK Signature Scheme v2): true'in text,'APK signer identity/v2 differs');(outdir/(profile+'-signature-verification.txt')).write_text(text,encoding='utf8')
  result.update(apkSHA256=sha(target),apkBytes=target.stat().st_size,signatureV2Verified=True,certificateSHA256=CERT);results[profile]=result
 validate_qa(m,results['full']['ownLibraries']);backup=source_backup(m,outdir);require(m['resourceReference']==RESOURCE_REFERENCE,'Immutable base resource reference differs')
 report={'version':'2.4.5','versionCode':99,'profiles':results,'sourceBackup':backup,'resourceReference':RESOURCE_REFERENCE,'gameBridgeInstalled':False,'physicalARMGameVerified':False,'resigned':False,'appInstallationVerified':False}
 (outdir/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
