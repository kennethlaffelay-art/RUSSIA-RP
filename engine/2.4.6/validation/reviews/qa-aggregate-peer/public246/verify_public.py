"""Public unauthenticated HTTPS only; bounded streams, no APK/cipher files saved."""
import argparse,concurrent.futures,datetime,hashlib,json,pathlib,re,ssl,time,urllib.request,urllib.parse,urllib.error,zipfile,uuid,sys
sys.dont_write_bytecode=True
H=pathlib.Path(__file__).resolve().parent;E=H.parents[3];V=E/'validation';W=E.parents[1];S=E/'release-tools/publication/release/2.4.6'
REPO='kennethlaffelay-art/RUSSIA-RP';TAG='russia-rp-v2.4.6';API='https://api.github.com/repos/'+REPO;DOWNLOAD='https://github.com/'+REPO+'/releases/download/'+TAG+'/'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939';QA_SHA='6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd'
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
 # Base is published full2.4.5, while output/report identity is2.4.6.
 # Only central-directory names are read. Full APK bytes were already independently
 # checked in frozen app/scene seals; no reconstruction or whole-APK RAM copy here.
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.5.apk')as z:names=z.namelist()
 assert len(names)==len(set(names));before={n for n in names if not re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I)};ui=sum(n.startswith('assets/unified/ui/')for n in before);assert ui>0 and sum(bool(re.fullmatch(r'classes\d*\.dex',n))for n in before)==15
 scene=read(E/'build/scene-build-report.json');results={}
 for profile in('full','compat'):
  row=meta['profiles'][profile];native={}
  if profile=='full':
   for abi in('armeabi-v7a','arm64-v8a'):
    lib=scene['artifacts'][abi];name='lib/'+abi+'/librrpshadows.so';assert lib['sha256']==row['modifiedEntries'][name]['sha256'];native[name]={'sha256':lib['sha256'],'elfMachine':lib['elfMachine'],'jniExports':sorted(lib['jniExports']),'loadAlignment':[int(x,0)if isinstance(x,str)else x for x in lib['loadAlignment']]}
  results[profile]={'strictPreservedEntries':len(before)-(3 if profile=='full'else 1),'all15DEXPreserved':True,'allCachePreserved':True,'cacheGeneration':23,'allBaseUIPreserved':True,'baseUIEntries':ui,'baseDEXEntries':15,'GameAndMultiplayerPreserved':True,'rendererByteExact24':True,'gameBridgeInstalled':False,'ownLibraries':native,'apkSHA256':row['sha256'],'apkBytes':row['bytes'],'signatureV2Verified':True,'certificateSHA256':CERT}
 return {'version':'2.4.6','versionCode':100,'profiles':results,'sourceBackup':{'sha256':meta['sourceBackup']['sha256'],'bytes':meta['sourceBackup']['bytes'],'authenticatedByPublisherRoundTrip':True,'privateKeyIncluded':False},'resourceReference':meta['resourceReference'],'gameBridgeInstalled':False,'physicalARMGameVerified':False,'resigned':False,'appInstallationVerified':False}
def prepare():
 H.mkdir(exist_ok=True);reviewed=read(H/'reviewed-public-inputs.json');assert reviewed['reviewComplete']is True and re.fullmatch('[a-f0-9]{64}',reviewed['sourceBackup']['sha256'])and type(reviewed['sourceBackup']['bytes'])is int and 0<reviewed['sourceBackup']['bytes']<=256*1024**2;meta=read(S/'metadata.json');qa=read(S/'qa.json');assert meta['versionCode']==100 and meta['certificateSHA256']==CERT and sha(S/'qa.json')==QA_SHA and len(qa['validations'])==5 and qa['appInstallationVerified']is False
 assert {r['name']:r['reportSHA256']for r in qa['validations']}=={'apk246-static-independent-qualification.json': '185d282ad7fd2ab381b21fa7fba6d951ac2579b14992e6484e9fd428e3d1106c', 'graphics246-integration-independent-qualification.json': 'b11c0586a88fc0af8b10043f6d61ae9aaeeccd88d18181ec9de4d57790d06743', 'scene246-abi-independent-qualification.json': '9813958b7ceac1efe6f6cbd6064d377ee7c5a7b53ccb9094bc2bba1b7aebd267', 'skin-normal-independent-qualification.json': '57a70f09941000c41595cb1a996a4ef01be2309a85cccd5d2d94fd3d8e539c90', 'skin-normal-android-independent-qualification.json': '79b58fc06faf438f9ef642ddea22736c279de98e8d29718e01d453e06dc8d7e3'}
 expected={};fixed=STANDARD+[r['name']for r in qa['validations']]
 for profile,digest,count in [('full','0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7',375287357),('compat','526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948',375270973)]:
  row=meta['profiles'][profile];assert(row['sha256'],row['bytes'])==(digest,count);expected[row['name']]={'sha256':digest,'bytes':count,'origin':'frozen independently signed production APK'}
 row=meta['sourceBackup'];assert(row['sha256'],row['bytes'])==(reviewed['sourceBackup']['sha256'],reviewed['sourceBackup']['bytes']);expected[row['name']]={'sha256':row['sha256'],'bytes':row['bytes'],'origin':'frozen encrypted source backup; no key/decryption'}
 for name in fixed:
  p=S/name;expected[name]={'sha256':sha(p),'bytes':p.stat().st_size,'origin':'frozen staged proof/helper'}
 assert len(expected)==14 and len(set(expected)|GENERATED)==17
 result={'schema':'rrp-public246-prepared-expectations-v1','status':'prepared','networkVerificationPerformed':False,'createdUTC':now(),'fixedExpected':expected,'generatedAssetNames':sorted(GENERATED),'expectedAssetCount':17,'generatedVerificationExpectedBody':expected_verification(meta),'reviewedPublicPinsSHA256':sha(H/'reviewed-public-inputs.json'),'reconstructSourceSHA256':sha(S/'reconstruct.py'),'sceneBuildReportSHA256':sha(E/'build/scene-build-report.json'),'baseAPK':meta['base'],'stageMetadataSHA256':sha(S/'metadata.json'),'stageQASHA256':sha(S/'qa.json'),'notesSHA256':sha(S/'notes.txt'),'signatureCriticalBodies':{p:signature_body((V/'apk246-static-v2'/(p+'.signature.txt')).read_text('utf8'))[0]for p in('full','compat')},'appScope':{'appInstallationVerified':False,'compatInstallationVerified':False,'androidNativeLoadLABVerified':True,'actualSoftwareES2LABQualified':True,'physicalARMGameVerified':False},'noAPKFilesCreated':True}
 p=H/'prepared-expectations.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'prepared','networkProof':False,'expectedAssets':17,'expectationsSHA256':sha(p)}),flush=True)
def verify(args):
 assert re.fullmatch('[a-f0-9]{40}',args.commit);expected=read(H/'prepared-expectations.json');assert expected['status']=='prepared'and sha(H/'reviewed-public-inputs.json')==expected['reviewedPublicPinsSHA256']and sha(S/'reconstruct.py')==expected['reconstructSourceSHA256']and sha(E/'build/scene-build-report.json')==expected['sceneBuildReportSHA256']and sha(S/'metadata.json')==expected['stageMetadataSHA256']and sha(S/'qa.json')==expected['stageQASHA256']and sha(S/'notes.txt')==expected['notesSHA256'];want=expected['fixedExpected'];started=now();clock=time.monotonic()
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
 assets=release['assets'];assert len(assets)==17 and len({a['name']for a in assets})==17 and {a['name']for a in assets}==set(want)|GENERATED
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
   (out/'progress.json').write_text(json.dumps({'createdUTC':now(),'passedCompletedAssets':len(rows),'expectedAssets':17,'completed':rows},indent=2)+'\n',encoding='utf8');print(json.dumps({'asset':row['name'],'passed':True,'bytes':row['bytes'],'completed':len(rows)}),flush=True)
 assert json.loads(small['verification.json'])==expected['generatedVerificationExpectedBody'],'Public generated report differs from independently derived frozen artifact model'
 signatures={}
 for profile in('full','compat'):
  name=profile+'-signature-verification.txt';lines,warnings=signature_body(small[name].decode('utf8'));assert lines==expected['signatureCriticalBodies'][profile];signatures[profile]={'allCriticalBodyFieldsExactToOfficialLocal':True,'v2Verified':True,'oneSigner':True,'certificateSHA256':CERT,'knownPlatformWarnings':warnings,'publicRawSHA256':bh(small[name])}
 for name,row in want.items():
  if row['origin']=='frozen staged proof/helper':assert small[name]==(S/name).read_bytes(),name
 publiclab=json.loads(small['scene246-abi-independent-qualification.json']);publicwrap=json.loads(small['graphics246-integration-independent-qualification.json']);assert publiclab['androidNativeLoadVerified']is True and publiclab['actualES2Driver']is True and publiclab['actualES3Driver']is False and publiclab['actualGame']is False and publiclab['physicalARMGPUVerified']is False and publiclab['appInstallationVerified']is False and publicwrap['actualES2Driver']is False and publicwrap['actualGame']is False
 publicskin=json.loads(small['skin-normal-android-independent-qualification.json']);assert publicskin['actualES2Driver']is True and publicskin['actualAndroidDriver']is True and publicskin['actualGame']is False and publicskin['physicalARMGPUVerified']is False and publicskin['appInstallationVerified']is False
 publicqa=json.loads(small['qa.json']);assert publicqa['appInstallationVerified']is False and publicqa['compatInstallationVerified']is False and publicqa['physicalARMGameVerified']is False and publicqa['actualGameFrameVerified']is False and publicqa['qualificationType']=='SKIN_NORMAL_EXACT_SOURCE_HOST_GPU_ANDROID_GLES2_ABI_SIGNED_STATIC' and publicqa['compatNativeBaselineVersion']=='2.4.5'and publicqa['selectorCPUOptimizationBothProfiles']is True and publicqa['skinCombinedNormalCorrectionFullOnly']is True and len(publicqa['inheritedGraphicsBothProfiles'])==4
 if args.recovery_dir:
  p=pathlib.Path(args.recovery_dir)/'verification.json';assert read(p)==json.loads(small['verification.json'])
 after=public_json(API+'/releases/tags/'+TAG);identity=lambda r:{k:r[k]for k in('id','name','size','digest','state','browser_download_url')};assert after['id']==release['id']and after['draft']is False and after['prerelease']is True and after['target_commitish']==args.commit and after['body']==release['body'];assert sorted(map(identity,after['assets']),key=lambda r:r['id'])==sorted(map(identity,assets),key=lambda r:r['id'])
 (out/'api-after.json').write_text(json.dumps(after,indent=2)+'\n',encoding='utf8')
 result={'schema':'rrp-public246-independent-streaming-verification-v1','status':'passed','startedUTC':started,'completedUTC':now(),'durationSeconds':round(time.monotonic()-clock,3),'releaseURL':release['html_url'],'releaseID':release['id'],'tag':TAG,'targetCommit':args.commit,'actualTagResolveCommit':obj['sha'],'tagChain':tagchain,'draft':False,'prerelease':True,'workflow':{'id':workflow['id'],'URL':workflow['html_url'],'conclusion':workflow['conclusion'],'headSHA':workflow['head_sha']},'expectedAssetCount':17,'passedAssets':len(rows),'totalStreamedBytes':sum(r['bytes']for r in rows),'assets':sorted(rows,key=lambda r:r['name']),'allPublicGitHubDigestsVerifiedAgainstDownloadedBodies':True,'all14FixedAssetsMatchLocalFrozenExpectations':True,'generatedVerificationJSONEqualsIndependentFrozenArtifactModel':True,'signatureReports':signatures,'releaseBodyExactFrozenNotes':True,'appInstallationVerified':False,'compatInstallationVerified':False,'inheritedFour244GraphicsBothProfiles':True,'selectorCPUOptimizationBothProfiles':True,'skinCombinedNormalCorrectionFullOnly':True,'hostAndAndroidSkinMathQualified':True,'combinedEnvSecondaryFogHostOnly':True,'androidNativeLoadLABVerified':True,'actualSoftwareES2LABQualified':True,'actualAndroidES3Qualified':False,'physicalARMGPUVerified':False,'beforeAfterAssetInventoryUnchanged':True,'noAuthTokenOrAuthorizationHeadersUsed':True,'proxyCredentialsUsed':False,'TLSCertificateVerificationEnabled':True,'APKResourceCipherFilesCreatedOnDisk':False,'maximumChunkBytes':1024**2,'parallelDownloads':2,'smallProofMemoryCapPerFile':2*1024**2,'localPins':{'expectations':sha(H/'prepared-expectations.json'),'metadata':sha(S/'metadata.json'),'QA':sha(S/'qa.json'),'verifier':sha(pathlib.Path(__file__))},'physicalARMGameVerified':False,'GameStarted':False,'findings':[],'limits':['Publication/transport integrity at verification time; no promise of future availability or unchanged remote state.','Only the Python verification helper executed. The base APK ZIP central directory was read; no APK/native-library/DEX/Game code was loaded or executed, Android device accessed, or signing/decryption key read. APK signing validity follows exact identity to independently verified signed APKs plus every official signature-report certificate/key/scheme/count field.','Generated signature raw log bytes are bound to GitHub digest; only known Java native-access warning and blank-line differences may differ from Windows local output.','Encrypted source matches frozen bytes; no decryption repeated. Resource pack remains a metadata-bound reference to unchanged2.4.0, not a2.4.6 asset and was not downloaded again.','Client installation/update, physical Game caller, phone and FPS remain unverified. Separate frozen LAB evidence qualifies three-ABI native/JNI loading and exact28skin software GLES2 programs with constant-weight matrices. Active combined EnvMap/secondary/fog evidence is host-only. ARM loading uses translation, not a physical ARM GPU.']}
 p=H/'public246-independent-review.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','assets':17,'bytes':result['totalStreamedBytes'],'receipt':str(p),'sha256':sha(p)}),flush=True)
def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True);sub.add_parser('prepare');v=sub.add_parser('verify');v.add_argument('--commit',required=True);v.add_argument('--release-id',required=True,type=int);v.add_argument('--workflow-id',required=True,type=int);v.add_argument('--recovery-dir');args=p.parse_args()
 if args.mode=='prepare':prepare()
 else:verify(args)
if __name__=='__main__':main()
