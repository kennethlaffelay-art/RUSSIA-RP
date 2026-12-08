"""Public unauthenticated HTTPS only; bounded streams, no APK/cipher files saved."""
import argparse,concurrent.futures,datetime,hashlib,json,pathlib,re,ssl,time,urllib.request,urllib.parse,urllib.error,zipfile,uuid
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;W=V.parents[2];S=E/'release-tools/publication/release/2.4.2'
REPO='kennethlaffelay-art/RUSSIA-RP';TAG='russia-rp-v2.4.2';API='https://api.github.com/repos/'+REPO;DOWNLOAD='https://github.com/'+REPO+'/releases/download/'+TAG+'/'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939';QA_SHA='cdc9b0253e6827f0f0b15fdf559d79c80f68bbbb548050eb8d261832a4db756e'
ALLOWED={'github.com','api.github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}
HEADERS={'User-Agent':'RUSSIA-RP-Independent-Public-Release-QA','Accept':'application/octet-stream','Cache-Control':'no-cache'}
STANDARD=['metadata.json','qa.json','source-backup.json','RENDER-REPORT.txt','RECOVERY.txt','decrypt_source_backup.cjs']
GENERATED={'verification.json','full-signature-verification.txt','compat-signature-verification.txt'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(p.read_text('utf8'))
def bh(b):return hashlib.sha256(b).hexdigest()
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def allowed(url):
 p=urllib.parse.urlsplit(url);assert p.scheme=='https'and p.hostname in ALLOWED and p.port in(None,443)and p.username is None and p.password is None,url.split('?')[0]
class SafeRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,request,fp,code,msg,headers,newurl):allowed(newurl);return super().redirect_request(request,fp,code,msg,headers,newurl)
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),SafeRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def request(url,api=False):
 allowed(url);headers=dict(HEADERS)
 if api:headers['Accept']='application/vnd.github+json'
 return OPENER.open(urllib.request.Request(url,headers=headers),timeout=30)
def public_json(url):
 with request(url,True)as response:
  assert response.status==200;data=response.read(2*1024**2+1);assert len(data)<=2*1024**2;return json.loads(data)
def signature_body(text):
 result=[];warnings=[]
 known=('WARNING: A restricted method in java.lang.System has been called','WARNING: java.lang.System::loadLibrary has been called by org.conscrypt.NativeLibraryUtil in an unnamed module (file:','WARNING: Use --enable-native-access=ALL-UNNAMED to avoid a warning for callers in this module','WARNING: Restricted methods will be blocked in a future release unless native access is enabled')
 for line in text.splitlines():
  line=line.strip()
  if not line:continue
  if line.startswith(('Verifies','Verified ','Number of signers:','Signer #')):result.append(line)
  else:assert any(line.startswith(prefix)for prefix in known),'Unexpected non-signature report line';warnings.append(line.split('(file:')[0])
 assert 'Verified using v2 scheme (APK Signature Scheme v2): true'in result and 'Number of signers: 1'in result and 'Signer #1 certificate SHA-256 digest: '+CERT in result
 return result,warnings
def expected_verification(meta):
 # Only central-directory names are read. Full APK bytes were already independently
 # checked in frozen app/scene seals; no reconstruction or whole-APK RAM copy here.
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.1.apk')as z:names=z.namelist()
 assert len(names)==len(set(names));before={n for n in names if not re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I)};ui=sum(n.startswith('assets/unified/ui/')for n in before);assert ui>0 and sum(bool(re.fullmatch(r'classes\d*\.dex',n))for n in before)==15
 scene=read(E/'build/scene-build-report.json');results={}
 for profile in('full','compat'):
  row=meta['profiles'][profile];native={}
  if profile=='full':
   for abi in('armeabi-v7a','arm64-v8a'):
    lib=scene['artifacts'][abi];name='lib/'+abi+'/librrpshadows.so';assert lib['sha256']==row['modifiedEntries'][name]['sha256'];native[name]={'sha256':lib['sha256'],'elfMachine':lib['elfMachine'],'jniExports':sorted(lib['jniExports']),'loadAlignment':[int(x,0)if isinstance(x,str)else x for x in lib['loadAlignment']]}
  results[profile]={'strictPreservedEntries':len(before)-(3 if profile=='full'else 1),'all15DEXPreserved':True,'allCachePreserved':True,'cacheGeneration':23,'allBaseUIPreserved':True,'baseUIEntries':ui,'baseDEXEntries':15,'GameAndMultiplayerPreserved':True,'rendererByteExact24':True,'gameBridgeInstalled':False,'ownLibraries':native,'apkSHA256':row['sha256'],'apkBytes':row['bytes'],'signatureV2Verified':True,'certificateSHA256':CERT}
 return {'version':'2.4.2','versionCode':96,'profiles':results,'sourceBackup':{'sha256':meta['sourceBackup']['sha256'],'bytes':meta['sourceBackup']['bytes'],'authenticatedByPublisherRoundTrip':True,'privateKeyIncluded':False},'resourceReference':meta['resourceReference'],'gameBridgeInstalled':False,'physicalARMGameVerified':False,'resigned':False}
def prepare():
 H.mkdir(exist_ok=True);meta=read(S/'metadata.json');qa=read(S/'qa.json');assert meta['versionCode']==96 and meta['certificateSHA256']==CERT and sha(S/'qa.json')==QA_SHA and len(qa['validations'])==6
 expected={};fixed=STANDARD+[r['name']for r in qa['validations']]
 for profile,digest,count in [('full','bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f',374783213),('compat','d0d14738698147343513e7f7f7183db6df292034d0b0a0711bbe9abfe64fb3c3',374566125)]:
  row=meta['profiles'][profile];assert(row['sha256'],row['bytes'])==(digest,count);expected[row['name']]={'sha256':digest,'bytes':count,'origin':'frozen independently signed production APK'}
 row=meta['sourceBackup'];assert(row['sha256'],row['bytes'])==('33c10c9060eee317bddeaa888260ab29f34ca892d397d6aa1832e18b215ed76d',2545296);expected[row['name']]={'sha256':row['sha256'],'bytes':row['bytes'],'origin':'frozen encrypted source backup; no key/decryption'}
 for name in fixed:
  p=S/name;expected[name]={'sha256':sha(p),'bytes':p.stat().st_size,'origin':'frozen staged proof/helper'}
 app=read(S/'apk242-update-independent-qualification.json');assert app['verifiedChain']==['2.4.1','2.4.2 full']and app['compatInstallationVerified']is False
 assert len(expected)==15 and len(set(expected)|GENERATED)==18
 result={'schema':'rrp-public242-prepared-expectations-v1','status':'prepared','networkVerificationPerformed':False,'createdUTC':now(),'fixedExpected':expected,'generatedAssetNames':sorted(GENERATED),'expectedAssetCount':18,'generatedVerificationExpectedBody':expected_verification(meta),'stageMetadataSHA256':sha(S/'metadata.json'),'stageQASHA256':sha(S/'qa.json'),'notesSHA256':sha(S/'notes.txt'),'signatureCriticalBodies':{p:signature_body((V/'apk242'/('RUSSIA-RP-2.4.2'+('-compat'if p=='compat'else'')+'.apk.signature.txt')).read_text('utf8'))[0]for p in('full','compat')},'appScope':{'verifiedChain':app['verifiedChain'],'compatInstallationVerified':False},'noAPKFilesCreated':True}
 p=H/'prepared-expectations.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'prepared','networkProof':False,'expectedAssets':18,'expectationsSHA256':sha(p)}),flush=True)
def verify(args):
 assert re.fullmatch('[a-f0-9]{40}',args.commit);expected=read(H/'prepared-expectations.json');assert expected['status']=='prepared'and sha(S/'metadata.json')==expected['stageMetadataSHA256']and sha(S/'qa.json')==expected['stageQASHA256']and sha(S/'notes.txt')==expected['notesSHA256'];want=expected['fixedExpected'];started=now();clock=time.monotonic()
 out=H/('run-'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
 release=public_json(API+'/releases/tags/'+TAG);assert release['id']==args.release_id and release['tag_name']==TAG and release['target_commitish']==args.commit and release['draft']is False and release['prerelease']is True
 assert release['body'].replace('\r\n','\n').strip()==(S/'notes.txt').read_text('utf8').replace('\r\n','\n').strip(),'Release body differs from frozen notes'
 obj=public_json(API+'/git/ref/tags/'+TAG)['object'];seen=set();tagchain=[]
 for depth in range(5):
  assert re.fullmatch('[a-f0-9]{40}',obj['sha'])and obj['sha']not in seen;seen.add(obj['sha']);tagchain.append(obj)
  if obj['type']=='commit':break
  assert obj['type']=='tag';obj=public_json(API+'/git/tags/'+obj['sha'])['object']
 else:raise AssertionError('Annotated tag chain exceeds bound')
 assert obj['type']=='commit'and obj['sha']==args.commit,'Actual tag does not resolve to expected source commit'
 workflow=public_json(API+'/actions/runs/'+str(args.workflow_id));assert workflow['status']=='completed'and workflow['conclusion']=='success'and workflow['head_sha']==args.commit
 assets=release['assets'];assert len(assets)==18 and len({a['name']for a in assets})==18 and {a['name']for a in assets}==set(want)|GENERATED
 for a in assets:
  assert a['state']=='uploaded'and a['browser_download_url']==DOWNLOAD+urllib.parse.quote(a['name'])and re.fullmatch('sha256:[a-f0-9]{64}',a.get('digest',''))
  if a['name']in want:assert(a['size'],a['digest'])==(want[a['name']]['bytes'],'sha256:'+want[a['name']]['sha256']),a['name']
 for n,j in [('api-before.json',release),('workflow-public.json',workflow)]:p=out/n;assert not p.exists();p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf8')
 def fetch(a):
  name=a['name'];h=hashlib.sha256();count=0;last=0;body=bytearray()if a['size']<=2*1024**2 else None;t=time.monotonic()
  with request(a['browser_download_url'])as response:
   assert response.status==200;end=urllib.parse.urlsplit(response.geturl());allowed(response.geturl());declared=response.headers.get('Content-Length');assert declared is None or int(declared)==a['size'];assert response.headers.get('Content-Encoding')in(None,'identity')
   while True:
    b=response.read(1024**2)
    if not b:break
    count+=len(b);assert count<=a['size'];h.update(b)
    if body is not None:body.extend(b)
    if count-last>=64*1024**2:print(json.dumps({'stream':name,'readMiB':round(count/1024**2,1)}),flush=True);last=count
  assert count==a['size']and 'sha256:'+h.hexdigest()==a['digest'],name
  if name in want:assert h.hexdigest()==want[name]['sha256']
  return {'name':name,'assetID':a['id'],'bytes':count,'sha256':h.hexdigest(),'GitHubDigest':a['digest'],'sizeAndDigestMatch':True,'HTTPStatus':200,'ContentLength':int(declared)if declared else None,'finalHost':end.hostname,'durationSeconds':round(time.monotonic()-t,3),'localArtifactFileCreated':False},bytes(body)if body is not None else None
 rows=[];small={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
  futures=[pool.submit(fetch,a)for a in assets]
  for future in concurrent.futures.as_completed(futures):
   row,body=future.result();rows.append(row)
   if body is not None:small[row['name']]=body
   (out/'progress.json').write_text(json.dumps({'createdUTC':now(),'passedCompletedAssets':len(rows),'expectedAssets':18,'completed':rows},indent=2)+'\n',encoding='utf8');print(json.dumps({'asset':row['name'],'passed':True,'bytes':row['bytes'],'completed':len(rows)}),flush=True)
 assert json.loads(small['verification.json'])==expected['generatedVerificationExpectedBody'],'Public generated report differs from independently derived frozen artifact model'
 signatures={}
 for profile in('full','compat'):
  name=profile+'-signature-verification.txt';lines,warnings=signature_body(small[name].decode('utf8'));assert lines==expected['signatureCriticalBodies'][profile];signatures[profile]={'allCriticalBodyFieldsExactToOfficialLocal':True,'v2Verified':True,'oneSigner':True,'certificateSHA256':CERT,'knownPlatformWarnings':warnings,'publicRawSHA256':bh(small[name])}
 for name,row in want.items():
  if row['origin']=='frozen staged proof/helper':assert small[name]==(S/name).read_bytes(),name
 publicqa=json.loads(small['qa.json']);publicapp=json.loads(small['apk242-update-independent-qualification.json']);assert publicqa['appUpdate']==publicapp['appUpdate']and publicapp['verifiedChain']==['2.4.1','2.4.2 full']and publicapp['compatInstallationVerified']is False
 if args.recovery_dir:
  p=pathlib.Path(args.recovery_dir)/'verification.json';assert read(p)==json.loads(small['verification.json'])
 after=public_json(API+'/releases/tags/'+TAG);identity=lambda r:{k:r[k]for k in('id','name','size','digest','state','browser_download_url')};assert after['id']==release['id']and after['draft']is False and after['prerelease']is True and after['target_commitish']==args.commit and after['body']==release['body'];assert sorted(map(identity,after['assets']),key=lambda r:r['id'])==sorted(map(identity,assets),key=lambda r:r['id'])
 (out/'api-after.json').write_text(json.dumps(after,indent=2)+'\n',encoding='utf8')
 result={'schema':'rrp-public242-independent-streaming-verification-v1','status':'passed','startedUTC':started,'completedUTC':now(),'durationSeconds':round(time.monotonic()-clock,3),'releaseURL':release['html_url'],'releaseID':release['id'],'tag':TAG,'targetCommit':args.commit,'actualTagResolveCommit':obj['sha'],'tagChain':tagchain,'draft':False,'prerelease':True,'workflow':{'id':workflow['id'],'URL':workflow['html_url'],'conclusion':workflow['conclusion'],'headSHA':workflow['head_sha']},'expectedAssetCount':18,'passedAssets':len(rows),'totalStreamedBytes':sum(r['bytes']for r in rows),'assets':sorted(rows,key=lambda r:r['name']),'allPublicGitHubDigestsVerifiedAgainstDownloadedBodies':True,'all15FixedAssetsMatchLocalFrozenExpectations':True,'generatedVerificationJSONEqualsIndependentFrozenArtifactModel':True,'signatureReports':signatures,'releaseBodyExactFrozenNotes':True,'actualAppUpdateScope':['2.4.1','2.4.2 full'],'compatInstallationVerified':False,'beforeAfterAssetInventoryUnchanged':True,'noAuthTokenOrAuthorizationHeadersUsed':True,'proxyCredentialsUsed':False,'TLSCertificateVerificationEnabled':True,'APKResourceCipherFilesCreatedOnDisk':False,'maximumChunkBytes':1024**2,'parallelDownloads':2,'smallProofMemoryCapPerFile':2*1024**2,'localPins':{'expectations':sha(H/'prepared-expectations.json'),'metadata':sha(S/'metadata.json'),'QA':sha(S/'qa.json'),'verifier':sha(pathlib.Path(__file__))},'physicalARMGameVerified':False,'GameStarted':False,'findings':[],'limits':['Publication/transport integrity at verification time; no promise of future availability or unchanged remote state.','No executable, Game, Android device or signing/decryption key was opened. APK signing validity follows exact identity to independently verified signed APKs plus every official signature-report certificate/key/scheme/count field.','Generated signature raw log bytes are bound to GitHub digest; only known Java native-access warning and blank-line differences may differ from Windows local output.','Encrypted source matches frozen bytes; no decryption repeated. Resource pack remains a metadata-bound reference to unchanged2.4.0, not a2.4.2 asset and was not downloaded again.','Compatibility device installation is explicitly unverified; actual update preservation proof covers241→242full only.']}
 p=H/'public242-independent-review.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','assets':18,'bytes':result['totalStreamedBytes'],'receipt':str(p),'sha256':sha(p)}),flush=True)
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True);sub.add_parser('prepare');v=sub.add_parser('verify');v.add_argument('--commit',required=True);v.add_argument('--release-id',required=True,type=int);v.add_argument('--workflow-id',required=True,type=int);v.add_argument('--recovery-dir');args=p.parse_args()
 if args.mode=='prepare':prepare()
 else:verify(args)
if __name__=='__main__':main()
