"""Reconstruct the exact reviewed signed APK and external cache pack; never sign."""
import hashlib,json,pathlib,re,struct,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
def require(ok,why):
 if not ok:raise ValueError(why)
def sha(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def leaf(s):return bool(isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,180}',s))
def merge(parts,dest,root=HERE):
 h=hashlib.sha256();n=0
 with dest.open('xb') as out:
  for row in parts:
   require(leaf(row['name']),'Unsafe part path');p=root/row['name']
   require(p.is_file() and not p.is_symlink() and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Transport part differs')
   with p.open('rb') as f:
    for b in iter(lambda:f.read(1048576),b''):out.write(b);h.update(b);n+=len(b)
 return n,h.hexdigest()
def transfer(source,dest,n):
 while n:
  b=source.read(min(1048576,n));require(b,'Short reconstruction input');dest.write(b);n-=len(b)
def main(argv=None):
 argv=sys.argv[1:] if argv is None else argv
 require(len(argv)==2,'Usage: reconstruct.py <immutable-2.2.1.apk> <empty-output-folder>')
 require(zstandard.__version__=='0.25.0','Pinned decoder required')
 m=json.loads((HERE/'metadata.json').read_text('utf8'));base=pathlib.Path(argv[0]).resolve();out=pathlib.Path(argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
 require(m['version']=='2.2.2' and m['versionCode']==92 and m['certificateSHA256']=='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939','Release contract differs')
 require(base.stat().st_size==233687327 and sha(base)=='4b798893fc5ae2bcb09c158018e3e0336132be515b2770b9e5f5299c450a0804','Immutable game base differs')
 for name,row in m['files'].items():
  require(leaf(name),'Unsafe metadata file path');p=HERE/name
  require(p.is_file() and not p.is_symlink() and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Pinned release file differs: '+name)
 outputs={}
 for key in ('catalog','resourcepack'):
  source=m['sources'][key];require(leaf(source['name']),'Unsafe archive output');dest=out/source['name'];require(not dest.exists(),'Archive output exists')
  require(merge(source['parts'],dest,HERE/'resources')==(source['bytes'],source['sha256']),'Complete asset archive differs');outputs[key]=dest
 framepath=out/'transport.zst';require(not framepath.exists(),'Frame output exists')
 require(merge(m['capsule']['parts'],framepath)==(m['capsule']['bytes'],m['capsule']['sha256']),'Capsule differs')
 with framepath.open('rb') as f:header=f.read(18)
 params=zstandard.get_frame_parameters(header);require(params.content_size==m['template']['bytes'] and params.window_size<=512*1024**2,'Frame allocation contract differs')
 dictionary=zstandard.ZstdCompressionDict(base.read_bytes(),dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 # Pinned 0.25.0 C backend passes this value directly to ZSTD_DCtx_setMaxWindowSize.
 # The frame window and final output are independently bounded above before decoding.
 decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=512*1024**2)
 template=out/'signed-apk-template.bin';require(not template.exists(),'Template output exists');size=0;h=hashlib.sha256()
 with framepath.open('rb') as packed,decoder.stream_reader(packed,read_across_frames=False) as reader,template.open('xb') as output:
  while b:=reader.read(1048576):
   size+=len(b);require(size<=m['template']['bytes'],'Template exceeds bound');h.update(b);output.write(b)
 require((size,h.hexdigest())==(m['template']['bytes'],m['template']['sha256']),'Template differs')
 del decoder,dictionary
 game=m['game'];require(leaf(game['name']),'Unsafe game output');apk=out/game['name'];require(not apk.exists(),'APK output exists')
 with template.open('rb') as source,apk.open('xb') as dest,zipfile.ZipFile(outputs['catalog']) as catalog:
  cursor=0
  for hole in m['catalogHoles']:
   require(hole['outputOffset']>=cursor and 0<hole['bytes']<=16*1024**2,'Hole bounds differ')
   transfer(source,dest,hole['outputOffset']-cursor);member=hole['member']
   require(member.startswith('media/') and '..' not in member and '\\' not in member and member.endswith('.webp'),'Unsafe catalog member')
   entry=catalog.getinfo(member);require(entry.file_size==hole['bytes'] and not entry.is_dir(),'Catalog member size differs');check=hashlib.sha256()
   with catalog.open(entry) as art:
    left=hole['bytes']
    while left:
     b=art.read(min(1048576,left));require(b,'Short catalog member');check.update(b);dest.write(b);left-=len(b)
    require(not art.read(1),'Extra catalog member data')
   require(check.hexdigest()==hole['sha256'],'Catalog member differs');cursor=hole['outputOffset']+hole['bytes']
  transfer(source,dest,game['bytes']-cursor);require(not source.read(1),'Extra template bytes')
 require(apk.stat().st_size==game['bytes'] and sha(apk)==game['sha256'],'Exact signed APK reconstruction failed')
 backup=m['sourceBackup'];require(backup['name']=='source.zip.enc' and backup['roundTripVerified'] is True and backup['keyUploaded'] is False,'Encrypted source backup contract differs')
 cipher=out/backup['name'];require(not cipher.exists(),'Source backup output exists')
 require(merge(backup['parts'],cipher)==(backup['bytes'],backup['sha256']),'Encrypted source backup differs')
 with zipfile.ZipFile(apk) as z,zipfile.ZipFile(base) as old:
  require(len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None,'APK ZIP/CRC differs')
  for name,row in m['reviewedEntries'].items():
   b=z.read(name);require(len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],'Reviewed APK component differs: '+name)
  for name in old.namelist():
   if name.startswith('lib/'):require(z.read(name)==old.read(name),'Native library changed')
  require(len([n for n in z.namelist() if n.startswith('assets/catalog/media/') and n.endswith('.webp')])==916,'Catalog image count differs')
 require(json.loads((HERE/'qa-android.json').read_text('utf8'))['passed'] is True,'Actual Android QA not passed')
 result={'schema':'rrp-resource-release-reconstruction-v1','version':m['version'],'versionCode':m['versionCode'],'gameSHA256':game['sha256'],'gameBytes':game['bytes'],'resourcePackSHA256':m['sources']['resourcepack']['sha256'],'signedArtifactByteExact':True,'nativeLibrariesPreserved':True,'catalogImages':916,'physicalARMGameVerified':False}
 (out/'reconstruction-verification.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps(result))
if __name__=='__main__':main()
