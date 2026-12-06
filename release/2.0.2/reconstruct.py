"""Reproduce the signed install-fix APK without a private signing key."""
import hashlib,json,pathlib,subprocess,sys,zipfile,urllib.request
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 m=json.loads((HERE/'metadata.json').read_text('utf8'));work=pathlib.Path(sys.argv[1]).resolve();work.mkdir(parents=True,exist_ok=True)
 repo=pathlib.Path.cwd();sys.path.insert(0,str(repo/'android/russia-rp/unified-2.0.1/cache'))
 from download_pinned import download
 base=download(m['base']['url'],m['base']['bytes'],m['base']['sha256'],'base-2.0.1.apk',work)
 patch=HERE/'bootstrap.zst'
 if sha(patch)!=m['patch']['sha256']:raise ValueError('Patch hash mismatch')
 out=work/'RUSSIA-RP-2.0.2.apk';dictionary=zstandard.ZstdCompressionDict(base.read_bytes(),dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=2**29)
 n=0
 with patch.open('rb') as raw,decoder.stream_reader(raw) as stream,out.open('wb') as dst:
  while block:=stream.read(1024*1024):
   n+=len(block)
   if n>m['artifact']['bytes']:raise ValueError('Oversized reconstructed APK')
   dst.write(block)
 if n!=m['artifact']['bytes'] or sha(out)!=m['artifact']['sha256']:raise ValueError('APK reconstruction failed')
 # Match every backend entry, not only the whole-APK digest.
 with zipfile.ZipFile(base) as old,zipfile.ZipFile(out) as new:
  for name in old.namelist():
   if name=='AndroidManifest.xml' or name.startswith('META-INF/'):continue
   if old.read(name)!=new.read(name):raise ValueError('Backend content changed')
 sdk=download(m['tools']['url'],m['tools']['bytes'],m['tools']['sha1'],'build-tools.zip',work,algorithm='sha1')
 with zipfile.ZipFile(sdk) as z:
  files=[x for x in z.namelist() if x.endswith('/lib/apksigner.jar')]
  if len(files)!=1:raise ValueError('Ambiguous signature verifier')
  jar=work/'apksigner.jar';jar.write_bytes(z.read(files[0]))
 check=subprocess.run(['java','-jar',str(jar),'verify','--verbose','--print-certs',str(out)],capture_output=True,text=True,check=True).stdout
 if m['artifact']['certificateSHA256']not in check or 'Verified using v2 scheme (APK Signature Scheme v2): true'not in check:raise ValueError('Signature certificate mismatch')
 (work/'signature-verification.txt').write_text(check,encoding='utf8');print(json.dumps({'apkSHA256':sha(out),'bytes':n,'signatureVerified':True}))
if __name__=='__main__':main()
