"""Reconstruct the exact signed integration APK; never build or execute donor code."""
import hashlib,json,pathlib,re,subprocess,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
BASE_SHA='f96f2156060a39b6c7436adcfa8f7120767070eae4d68e3e4b86051656588c03'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
GAME_SHA='4b798893fc5ae2bcb09c158018e3e0336132be515b2770b9e5f5299c450a0804'
SOURCE_SHA='74dfd4e58f12faed7f570c8c269e105c01a382761019f70c7a91ce1fc0b1b391'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def bh(b):return hashlib.sha256(b).hexdigest()
def require(ok,why):
 if not ok:raise ValueError(why)
def leaf(name):
 return isinstance(name,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',name) is not None and re.fullmatch(r'(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?',name) is None
def main():
 require(zstandard.__version__=='0.25.0','Pinned decoder required')
 m=json.loads((HERE/'metadata.json').read_text('utf8'))
 require(m['version']=='2.2.1' and m['versionCode']==90 and m['base']['sha256']==BASE_SHA and m['base']['bytes']==233666765,'Unexpected version/base')
 require(m['certificateSHA256']==CERT,'Unexpected signing identity')
 require(m['game']['name']=='RUSSIA-RP-2.2.1.apk','Unexpected output name')
 require(m['game']['sha256']==GAME_SHA and m['game']['bytes']==233687327,'Unexpected reviewed game')
 for name,row in m['payloads'].items():
  require(leaf(name),'Payload path rejected')
  p=HERE/name;require(not p.is_symlink() and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Payload changed: '+name)
 base=pathlib.Path(sys.argv[1]).resolve();outdir=pathlib.Path(sys.argv[2]).resolve();outdir.mkdir(parents=True,exist_ok=True)
 require(sha(base)==BASE_SHA and base.stat().st_size==m['base']['bytes'],'Baseline bytes differ')
 require(len(m['compressed']['parts'])>0,'Missing transport parts')
 require(len({r['name'] for r in m['compressed']['parts']})==len(m['compressed']['parts']),'Duplicate transport part')
 for r in m['compressed']['parts']:
  require(leaf(r['name']) and r['name'] in m['payloads'] and m['payloads'][r['name']]=={k:v for k,v in r.items() if k!='name'},'Transport part path/digest rejected')
 frame=b''.join((HERE/r['name']).read_bytes() for r in m['compressed']['parts'])
 require(len(frame)==m['compressed']['bytes'] and bh(frame)==m['compressed']['sha256'],'Transport parts differ')
 dictionary=zstandard.ZstdCompressionDict(base.read_bytes(),dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 # API units are KiB. Check the frame before any decompression allocation.
 params=zstandard.get_frame_parameters(frame)
 require(params.content_size==m['game']['bytes'] and params.window_size<=512*1024**2,'Transport frame allocation contract differs')
 decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=512*1024)
 target=outdir/m['game']['name'];require(target.resolve().parent==outdir and not target.exists() and not target.is_symlink(),'Output exists or unsafe name')
 raw=decoder.decompress(frame,max_output_size=m['game']['bytes'],allow_extra_data=False)
 require(len(raw)==m['game']['bytes'] and bh(raw)==m['game']['sha256'],'Signed APK reconstruction differs')
 target.write_bytes(raw);del raw
 signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I))
 with zipfile.ZipFile(base) as old,zipfile.ZipFile(target) as new:
  require(len(set(new.namelist()))==len(new.namelist()) and new.testzip() is None,'APK ZIP integrity failed')
  before={n for n in old.namelist() if not signature(n)};after={n for n in new.namelist() if not signature(n)}
  replaced={'AndroidManifest.xml','classes15.dex'};added={'assets/donor-adaptation/feature.json'}
  require(set(m['modifiedEntries'])==replaced and set(m['addedEntries'])==added and after==before|added,'APK change boundary differs')
  for n in sorted(before-replaced):require(old.read(n)==new.read(n),'Preserved component changed: '+n)
  for n,row in {**m['modifiedEntries'],**m['addedEntries']}.items():
   b=new.read(n);require(len(b)==row['bytes'] and bh(b)==row['sha256'],'Reviewed component differs')
  require(len([n for n in before-replaced if n.startswith('assets/unified/ui/')])==191,'Winter UI count differs')
 qa=json.loads((HERE/'qa-client.json').read_text('utf8'))
 require(qa['apkSHA256']==m['game']['sha256'] and qa['passed'] is True and qa['sameAppUID'] is True and qa['preferencesPreserved'] is True,'Actual Android install-update not verified')
 require(qa['forcedGameStart'] is False,'Game force is outside QA scope')
 dialog=json.loads((HERE/'qa-dialog.json').read_text('utf8'))
 require(dialog['passed'] is True,'Android dialog harness not passed')
 backup=json.loads((HERE/'source-backup.json').read_text('utf8'))
 source=m['sourceBackup']
 require(source['name']=='source.zip.enc' and 76<source['bytes']<=512*1024**2,'Source backup contract differs')
 require(source['sha256']==SOURCE_SHA and source['bytes']==25425046,'Unexpected frozen source checkpoint')
 require(backup['roundTripVerified'] is True and backup['keyUploaded'] is False and backup['sha256']==source['sha256'] and backup['bytes']==source['bytes'],'Source backup differs')
 require(len(source['parts'])>0 and len({r['name'] for r in source['parts']})==len(source['parts']),'Missing/duplicate source part')
 for r in source['parts']:
  require(leaf(r['name']) and r['name'].startswith('source.part-') and r['name'] in m['payloads'] and m['payloads'][r['name']]=={k:v for k,v in r.items() if k!='name'},'Source part path/digest rejected')
 require(sum(r['bytes'] for r in source['parts'])==source['bytes'],'Source size differs')
 source_out=outdir/'source.zip.enc';pending=outdir/'source.zip.enc.pending'
 require(not source_out.exists() and not source_out.is_symlink() and not pending.exists() and not pending.is_symlink(),'Source output already exists')
 with pending.open('xb') as f:
  for r in source['parts']:
   with (HERE/r['name']).open('rb') as part:
    for block in iter(lambda:part.read(1048576),b''):f.write(block)
 require(pending.stat().st_size==source['bytes'] and sha(pending)==source['sha256'],'Reassembled source differs')
 with pending.open('rb') as f:require(f.read(8)==b'RRPBK01\0','Source backup encryption header differs')
 pending.replace(source_out)
 verifier=pathlib.Path(sys.argv[3]).resolve()
 p=subprocess.run(['java','-jar',str(verifier),'verify','--verbose','--print-certs',str(target)],capture_output=True,text=True)
 output=p.stdout+p.stderr
 require(p.returncode==0 and CERT in output.lower() and 'Verified using v2 scheme (APK Signature Scheme v2): true' in output,'Signature/certificate failed')
 (outdir/'signature-verification.txt').write_text(output,encoding='utf8')
 report={'version':'2.2.1','apkSHA256':sha(target),'apkBytes':target.stat().st_size,'strictPreservedEntries':len(before-replaced),'allNativeLibrariesPreserved':True,'allCachePreserved':True,'all191WinterUIPreserved':True,'signatureV2Verified':True,'physicalARMGameVerified':False}
 (outdir/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
