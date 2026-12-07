"""Reconstruct two exact, already-signed RUSSIA RP APKs and encrypted source.
No signing key, donor execution, game startup, or server change is required.
"""
import hashlib,json,pathlib,re,struct,subprocess,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA256='187970f1fec15c4814142d73aeffece8bc7b93abcce2ca7785632695aeec129b'
BASE_BYTES=374835940
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
# Fail closed until parent freezes the final APK and authenticated source.
EXPECTED_FULL_SHA256='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
EXPECTED_FULL_BYTES=374172468
EXPECTED_COMPAT_SHA256='db6be6b98843254aea068506f80ced32ed804c65421828c7f5b7acf33eded726'
EXPECTED_COMPAT_BYTES=374836020
EXPECTED_SOURCE_SHA256='8db7dbf25992cd53cff75a27ff787a37b9735f0b9d0e1ca8421a4e9065c15511'
EXPECTED_SOURCE_BYTES=3567786
MAX_PART_BYTES=600000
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
 require(exports=={prefix+n for n in names},'Unexpected own ELF JNI/test/runtime export')
 return {'sha256':bh(raw),'elfMachine':machine,'jniExports':sorted(exports),'loadAlignment':aligns}
def validate_apk(base,target,m,profile):
 row=m['profiles'][profile];signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I))
 replaced={'AndroidManifest.xml'}
 if profile=='full':replaced|={f'lib/{abi}/{name}'for abi in('armeabi-v7a','arm64-v8a')for name in('librrprender.so','librrpshadows.so')}
 added={'assets/render-upgrade/feature.json'};native={}
 require(set(row['modifiedEntries'])==replaced and set(row['addedEntries'])==added,'Profile entry allowlist differs')
 with zipfile.ZipFile(base)as old,zipfile.ZipFile(target)as new:
  require(len(new.namelist())==len(set(new.namelist()))and new.testzip()is None,'APK ZIP duplicate/CRC')
  before={n for n in old.namelist()if not signature(n)};after={n for n in new.namelist()if not signature(n)}
  require(bool(before) and after==before|added,'APK inventory differs')
  for n in sorted(before-replaced):require(old.read(n)==new.read(n),'Preserved member differs: '+n)
  for n,p in {**row['modifiedEntries'],**row['addedEntries']}.items():
   b=new.read(n);require(set(p)=={'bytes','sha256'}and len(b)==p['bytes']and bh(b)==p['sha256'],'Reviewed member differs')
  dex=[n for n in before if re.fullmatch(r'classes\d*\.dex',n)];require(bool(dex) and all(n not in replaced for n in dex),'DEX boundary differs')
  ui=[n for n in before if n.startswith('assets/unified/ui/')];require(bool(ui) and all(n not in replaced for n in ui),'Base UI boundary differs')
  feature=json.loads(new.read(next(iter(added))));require(feature['profile']==profile and feature['versionCode']==93 and feature['baseAPK_SHA256']==BASE_SHA256 and feature['physicalARMGameVerified']is False,'Feature scope/identity differs')
  if profile=='full':
   for abi in('armeabi-v7a','arm64-v8a'):
    for lib,kind in(('librrprender.so','renderer'),('librrpshadows.so','scene')):n=f'lib/{abi}/{lib}';native[n]=own_elf(new.read(n),abi,kind)
 return {'strictPreservedEntries':len(before-replaced),'allDEXPreserved':True,'allCachePreserved':True,'allBaseUIPreserved':True,'baseUIEntries':len(ui),'baseDEXEntries':len(dex),'GameAndMultiplayerPreserved':True,'ownLibraries':native}
def validate_qa(m,native):
 q=read(HERE/'qa.json');expected={k:m['profiles'][k]['sha256']for k in('full','compat')}
 require(q['schema']=='rrp-render230-qa-v1'and q['status']=='passed'and q['profileAPKSHA256']==expected and q['physicalARMGameVerified']is False,'QA identity/scope differs')
 require(q['nativeLibrarySHA256']=={n:r['sha256']for n,r in native.items()},'QA/native artifact binding differs')
 for major in('2','3'):
  p=q['gles'][major];require(p['actualGLVersion'].startswith('OpenGL ES '+major+'.')and all(p[n]is True for n in('postFXPassed','materialsPassed','shadowsPassed'))and p['materialsChecks']==502,'Actual GLES suite not passed')
 a=q['appUpdate'];require(a['passed']is True and a['sameAppUID']is True and a['preferencesPreserved']is True and a['forcedGameStart']is False,'Android update scope/proof differs')
def source_backup(m,outdir):
 row=m['sourceBackup'];backup=read(HERE/'source-backup.json')
 require(row['name']=='source.zip.enc'and row['sha256']==EXPECTED_SOURCE_SHA256 and row['bytes']==EXPECTED_SOURCE_BYTES,'Frozen encrypted source differs')
 require(backup['sha256']==row['sha256']and backup['bytes']==row['bytes']and backup['roundTripVerified']is True and backup['keyUploaded']is False,'Source backup receipt differs')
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
 require(digest(EXPECTED_FULL_SHA256)and size(EXPECTED_FULL_BYTES,512*1024**2)and digest(EXPECTED_SOURCE_SHA256)and size(EXPECTED_SOURCE_BYTES,MAX_SOURCE_BYTES),'Final reviewed APK/source pins are not frozen; reconstruction refused')
 m=read(HERE/'metadata.json');require(m['schema']=='rrp-render230-release-v1'and m['version']=='2.3.0'and m['versionCode']==93 and m['certificateSHA256']==CERT,'Release identity differs')
 require(m['base']['name']=='RUSSIA-RP-2.2.2.apk'and m['base']['sha256']==BASE_SHA256 and m['base']['bytes']==BASE_BYTES,'Base descriptor differs');require(set(m['profiles'])=={'full','compat'},'Profile set differs');payloads(m)
 base=pathlib.Path(sys.argv[1]).resolve();outdir=pathlib.Path(sys.argv[2]).resolve();outdir.mkdir(parents=True,exist_ok=True);require(not outdir.is_symlink(),'Unsafe output directory')
 base_raw=base.read_bytes();require(len(base_raw)==BASE_BYTES and bh(base_raw)==BASE_SHA256,'Signed base bytes differ');dictionary=zstandard.ZstdCompressionDict(base_raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 expected={'full':('RUSSIA-RP-2.3.0.apk','2.3.0',EXPECTED_FULL_SHA256,EXPECTED_FULL_BYTES),'compat':('RUSSIA-RP-2.3.0-compat.apk','2.3.0-compat',EXPECTED_COMPAT_SHA256,EXPECTED_COMPAT_BYTES)};results={};signer=pathlib.Path(sys.argv[3]).resolve()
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
 validate_qa(m,results['full']['ownLibraries']);backup=source_backup(m,outdir)
 report={'version':'2.3.0','versionCode':93,'profiles':results,'sourceBackup':backup,'physicalARMGameVerified':False,'resigned':False}
 (outdir/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
