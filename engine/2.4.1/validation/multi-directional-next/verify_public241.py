"""Unauthenticated public GET, bounded streaming hashes, no artifact files saved."""
import concurrent.futures,datetime,hashlib,json,pathlib,re,ssl,time,urllib.request,urllib.parse
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;R=E/'release241-tools';S=R/'publication/release/2.4.1';D=R/'recovery-check-20261208T033003Z';OUT=H/'public241';OUT.mkdir(exist_ok=True)
API='https://api.github.com/repos/kennethlaffelay-art/RUSSIA-RP/releases/tags/russia-rp-v2.4.1';BASE='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.1/';COMMIT='5ac572f672631ec618923e4b141719a699437a1d';CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
HEADERS={'User-Agent':'RUSSIA-RP-Independent-Release-QA','Accept':'application/octet-stream','Cache-Control':'no-cache'}
ALLOWED={'github.com','api.github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def digest(b):return hashlib.sha256(b).hexdigest()
def req(url,json_api=False):
 p=urllib.parse.urlparse(url);assert p.scheme=='https'and p.hostname in ALLOWED and p.username is None and p.password is None
 h=HEADERS.copy()
 if json_api:h['Accept']='application/vnd.github+json'
 return urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=30,context=ssl.create_default_context())
def public_json(url):
 with req(url,True)as r:assert r.status==200;return json.load(r)
def release_identity(a):return {k:a[k]for k in('id','name','size','digest','state','browser_download_url')}
meta=read(S/'metadata.json');qa=read(S/'qa.json');before=read(OUT/'api-before.json');assert before['id']==473200880 and before['tag_name']=='russia-rp-v2.4.1'and before['target_commitish']==COMMIT and before['draft']is False and before['prerelease']is True
assets=before['assets'];assert len(assets)==16 and len({a['name']for a in assets})==16
expected={};small={}
for k in('full','compat'):
 row=meta['profiles'][k];expected[row['name']]={'bytes':row['bytes'],'sha256':row['sha256'],'kind':'reviewed signed production APK'}
for k in('sourceBackup',):
 row=meta[k];expected[row['name']]={'bytes':row['bytes'],'sha256':row['sha256'],'kind':k}
for n in['metadata.json','qa.json','source-backup.json','RENDER-REPORT.txt','RECOVERY.txt','decrypt_source_backup.cjs']+[r['name']for r in qa['validations']]:
 p=S/n;expected[n]={'bytes':p.stat().st_size,'sha256':sha(p),'kind':'frozen staged proof/helper'}
generated={'verification.json','full-signature-verification.txt','compat-signature-verification.txt'}
assert set(expected)|generated=={a['name']for a in assets}
for a in assets:
 assert a['state']=='uploaded'and a['browser_download_url']==BASE+urllib.parse.quote(a['name'])and re.fullmatch(r'sha256:[a-f0-9]{64}',a.get('digest',''))
 if a['name']in expected:
  p=expected[a['name']];assert p['bytes']==a['size']and a['digest']=='sha256:'+p['sha256'],a['name']
workflow=public_json('https://api.github.com/repos/kennethlaffelay-art/RUSSIA-RP/actions/runs/47979889860');assert workflow['status']=='completed'and workflow['conclusion']=='success'and workflow['head_sha']==COMMIT
(OUT/'workflow-public.json').write_text(json.dumps(workflow,indent=2)+'\n',encoding='utf8')
started=now();started_clock=time.monotonic();rows=[]
def fetch(a):
 name=a['name'];h=hashlib.sha256();count=0;body=bytearray()if a['size']<=2*1024**2 else None;last=0;t=time.monotonic()
 with req(a['browser_download_url'])as r:
  assert r.status==200;end=urllib.parse.urlparse(r.geturl());assert end.scheme=='https'and end.hostname in ALLOWED
  declared=r.headers.get('Content-Length');assert declared is None or int(declared)==a['size'];encoding=r.headers.get('Content-Encoding');assert encoding in(None,'identity')
  while True:
   b=r.read(1024**2)
   if not b:break
   count+=len(b);assert count<=a['size'];h.update(b)
   if body is not None:body.extend(b)
   if count-last>=64*1024**2:print(json.dumps({'stream':name,'readMiB':round(count/1024**2,1)}),flush=True);last=count
 assert count==a['size']and 'sha256:'+h.hexdigest()==a['digest'],name
 row={'name':name,'assetID':a['id'],'url':a['browser_download_url'],'bytes':count,'sha256':h.hexdigest(),'GitHubDigest':a['digest'],'sizeAndDigestMatch':True,'HTTPStatus':200,'ContentLength':int(declared)if declared else None,'finalHost':end.hostname,'durationSeconds':round(time.monotonic()-t,3),'localArtifactFileCreated':False}
 if name in expected:assert h.hexdigest()==expected[name]['sha256'];row['expectedOrigin']=expected[name]['kind']
 return row,bytes(body)if body is not None else None
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 futures={pool.submit(fetch,a):a['name']for a in assets}
 for f in concurrent.futures.as_completed(futures):
  row,body=f.result();rows.append(row)
  if body is not None:small[row['name']]=body
  (OUT/'progress.json').write_text(json.dumps({'createdUTC':now(),'passedCompletedAssets':len(rows),'expectedAssets':16,'bytesStreamed':sum(r['bytes']for r in rows),'completed':rows},indent=2)+'\n',encoding='utf8');print(json.dumps({'asset':row['name'],'passed':True,'bytes':row['bytes'],'completed':len(rows)}),flush=True)
assert len(rows)==16
verification=json.loads(small['verification.json']);local_verification=read(D/'verification.json');assert verification==local_verification,'Generated public verification body differs from actual local validated reconstruction'
assert verification['versionCode']==95 and verification['version']=='2.4.1'and not verification['gameBridgeInstalled']and not verification['physicalARMGameVerified']and not verification['resigned']
signature_details={}
def critical_lines(text):return [s.strip()for s in text.splitlines()if s.startswith(('Verifies','Verified ','Number of signers:','Signer #'))]
for k in('full','compat'):
 name=k+'-signature-verification.txt';text=small[name].decode('utf8');local=(D/name).read_text('utf8');assert critical_lines(text)==critical_lines(local),'Critical signature report differs: '+k
 assert 'Verified using v2 scheme (APK Signature Scheme v2): true'in text and 'Number of signers: 1'in text and 'Signer #1 certificate SHA-256 digest: '+CERT in text
 extra_public=[s for s in text.splitlines()if s and s not in critical_lines(text)];extra_local=[s for s in local.splitlines()if s and s not in critical_lines(local)];assert all(s.startswith('WARNING:')for s in extra_public+extra_local)
 norm=lambda x:re.sub(r'\(file:[^\r\n)]*/apksigner\.jar\)','(file:<platform-apksigner.jar>)',x.replace('\r\n','\n'))
 assert norm(text)==norm(local),'Non-platform full signature log body difference'
 signature_details[k]={'criticalBodyIdenticalToLocal':True,'certificateSHA256':CERT,'v2Verified':True,'oneSigner':True,'criticalLines':critical_lines(text),'rawByteIdentityToWindowsLocal':small[name]==(D/name).read_bytes(),'rawDifferenceScope':'OS line endings and Java native-access warning with platform-specific apksigner path; all certificate/key/scheme/count fields identical.','publicRawSHA256':digest(small[name]),'localRawSHA256':sha(D/name)}
# The seventeen fixed small proofs must have exact byte identity, not merely equal JSON.
for n,e in expected.items():
 if e['kind']=='frozen staged proof/helper':assert small[n]==(S/n).read_bytes(),n
after=public_json(API);assert after['id']==before['id']and after['draft']is False and after['prerelease']is True and after['target_commitish']==COMMIT
assert sorted(map(release_identity,after['assets']),key=lambda r:r['id'])==sorted(map(release_identity,before['assets']),key=lambda r:r['id']),'Public asset inventory changed during verification'
(OUT/'api-after.json').write_text(json.dumps(after,indent=2)+'\n',encoding='utf8')
result={'schema':'rrp-public241-independent-streaming-verification-v1','status':'passed','startedUTC':started,'completedUTC':now(),'durationSeconds':round(time.monotonic()-started_clock,3),'releaseURL':before['html_url'],'releaseID':before['id'],'tag':before['tag_name'],'targetCommit':COMMIT,'draft':False,'prerelease':True,'workflow':{'id':workflow['id'],'URL':workflow['html_url'],'conclusion':workflow['conclusion'],'headSHA':workflow['head_sha']},'expectedAssetCount':16,'passedAssets':16,'totalStreamedBytes':sum(r['bytes']for r in rows),'assets':sorted(rows,key=lambda r:r['name']),'allPublicGitHubDigestsVerifiedAgainstDownloadedBodies':True,'allThreeMajorHashesMatchFrozenProduction':True,'allTenFixedSmallProofsByteExact':True,'generatedVerificationJSONEqualsLocalRecoveredBody':True,'signatureReports':signature_details,'beforeAfterAssetInventoryUnchanged':True,'noAuthTokenOrApplicationAuthorizationHeadersUsed':True,'APKResourceCipherFilesCreatedOnDisk':False,'maximumChunkBytes':1024**2,'parallelDownloads':2,'smallProofMemoryCapPerFile':2*1024**2,'localPins':{n:{'file':str(p.relative_to(E)),'sha256':sha(p)}for n,p in{'metadata':S/'metadata.json','QA':S/'qa.json','stagedReview':H/'staged241-reconstruction-independent-review.json','localVerification':D/'verification.json'}.items()},'physicalARMGameVerified':False,'GameStarted':False,'findings':[],'limits':['Public bytes were streamed over ordinary unauthenticated HTTPS GETs and matched frozen hashes plus public GitHub digests at verification time. Future availability or replacement is not guaranteed.','No artifact file was saved or executable launched. APK signing validity is inherited from exact byte identity to previously independently verified signed APKs; public generated signature logs were also checked for every certificate/key/scheme/count field.','Source cipher matched exact reviewed encrypted bytes; no key was read and no decryption repeated.','This verifies publication/transport integrity only, not physical-phone/Game graphics or performance.']}
target=H/'public241-independent-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','assets':16,'bytes':result['totalStreamedBytes'],'receipt':str(target),'sha256':sha(target)}),flush=True)
