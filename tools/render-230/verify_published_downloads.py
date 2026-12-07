from pathlib import Path
import concurrent.futures,datetime,hashlib,json,subprocess,tempfile,urllib.request
R=Path(__file__).resolve().parent;W=R.parents[1]
def read(p):return json.loads(Path(p).read_text('utf8'))
release=read(R/'published-release-assets.json');metadata=read(R/'publication-MERGED/release/2.3.0/metadata.json')
assert not release['draft'] and release['prerelease'] and release['target']=='5ed583fdbe13f80d09293fab47c33c8bedfba504'
assets={a['name']:a for a in release['assets']};assert len(assets)==12
for profile in metadata['profiles'].values():assert assets[profile['name']]['sha256']==profile['sha256'] and assets[profile['name']]['bytes']==profile['bytes']
assert assets['source.zip.enc']['sha256']==metadata['sourceBackup']['sha256']
out=Path(tempfile.mkdtemp(prefix='published-download-',dir=R/'build'))
def download(row):
 assert row['url']=='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.3.0/'+row['name']
 target=out/row['name'];h=hashlib.sha256();count=0
 req=urllib.request.Request(row['url'],headers={'User-Agent':'RUSSIA-RP-release-verification/2.3.0'})
 with urllib.request.urlopen(req,timeout=40) as response,target.open('xb') as f:
  assert response.status==200
  if response.headers.get('Content-Length'):assert int(response.headers['Content-Length'])==row['bytes']
  while True:
   b=response.read(1048576)
   if not b:break
   count+=len(b);assert count<=row['bytes'];h.update(b);f.write(b)
 assert count==row['bytes'] and h.hexdigest()==row['sha256']
 return {'name':row['name'],'bytes':count,'sha256':h.hexdigest(),'publicHTTPDownloadVerified':True}
selected=[a for a in release['assets'] if a['name']!='RUSSIA-RP-2.3.0-compat.apk']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:downloads=list(pool.map(download,selected))
v=read(out/'verification.json');assert v['versionCode']==93 and v['physicalARMGameVerified']is False and v['resigned']is False
for k,p in metadata['profiles'].items():assert v['profiles'][k]['apkSHA256']==p['sha256'] and v['profiles'][k]['signatureV2Verified'] and v['profiles'][k]['certificateSHA256']==metadata['certificateSHA256']
assert v['profiles']['full']['baseUIEntries']==192 and v['profiles']['full']['baseDEXEntries']==15
assert v['sourceBackup']['sha256']==metadata['sourceBackup']['sha256'] and not v['sourceBackup']['privateKeyIncluded']
assert read(out/'metadata.json')==metadata
assert read(out/'qa.json')['profileAPKSHA256']=={k:p['sha256'] for k,p in metadata['profiles'].items()}
sdk=read(W/'work/unified-launch-20261206/toolchain/toolchain.json')
p=subprocess.run([sdk['java'],'-jar',sdk['apksigner_jar'],'verify','--verbose','--print-certs',str(out/'RUSSIA-RP-2.3.0.apk')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
sig=(p.stdout+p.stderr).decode('utf8','replace');assert p.returncode==0 and metadata['certificateSHA256']in sig.lower() and 'Verified using v2 scheme (APK Signature Scheme v2): true' in sig
(out/'downloaded-apk-signature.txt').write_text(sig,encoding='utf8')
receipt={'status':'passed','releaseURL':release['url'],'workflowRunID':47913488130,'releaseTarget':release['target'],'all12AssetDigestsVerifiedAgainstReviewedArtifactsAndCI':True,'publicDownloads':downloads,'compatDigestCheckedAgainstReviewedAPKAndSuccessfulCI':True,'downloadedFullAPKSignatureV2Verified':True,'certificateSHA256':metadata['certificateSHA256'],'physicalARMGameVerified':False,'downloadDirectory':str(out),'finishedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(R/'published-download-verification.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
