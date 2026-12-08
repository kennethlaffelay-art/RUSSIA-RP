import pathlib,json,hashlib,re,datetime
V=pathlib.Path(__file__).resolve().parent;W=V.parents[2];cache={};count=0
def digest(p):
 p=p.resolve()
 if str(p)not in cache:
  with p.open('rb')as f:cache[str(p)]=hashlib.file_digest(f,'sha256').hexdigest()
 return cache[str(p)]
def refs(x):
 global count
 if isinstance(x,dict):
  if all(k in x for k in ['path','sha256','bytes']):
   p=W/x['path'];assert p.stat().st_size==x['bytes']and digest(p)==x['sha256'],x['path'];count+=1
  else:
   for y in x.values():refs(y)
 elif isinstance(x,list):
  for y in x:refs(y)
def sources(x):
 global count
 if isinstance(x,dict):
  if all(k in x for k in ['path','sha256','bytes']):refs(x);return
  for p,d in x.items():
   if isinstance(d,str)and re.fullmatch('[0-9a-f]{64}',d):assert digest(W/p)==d,p;count+=1
   elif isinstance(d,(dict,list)):sources(d)
 elif isinstance(x,list):
  for y in x:sources(y)
rows=[]
for p in sorted((V/'qualification').glob('*qualification.json')):
 s=json.loads(p.read_text());assert s['status']=='passed';sources(s['sourceBinding']);refs(s['artifactBinding']);refs(s.get('evidence',[]));rows.append({'file':p.name,'sha256':digest(p),'scope':s['scope']})
assert len(rows)==6;qa=W/'work/engine-evening-20261208/qa.json';aggregate=json.loads(qa.read_text());assert digest(qa)=='cdc9b0253e6827f0f0b15fdf559d79c80f68bbbb548050eb8d261832a4db756e'and aggregate['status']=='passed'
assert {x['name']:x['reportSHA256']for x in aggregate['validations']}=={x['file']:x['sha256']for x in rows};assert aggregate['physicalARMGameVerified']is False and aggregate['gameBridgeInstalled']is False
app=json.loads((V/'qualification/apk242-update-independent-qualification.json').read_text());assert app['verifiedChain']==['2.4.1','2.4.2 full']and app['compatInstallationVerified']is False
r={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'passed','qaSHA256':digest(qa),'seals':rows,'checkedBindingsIncludingEvidence':count,'uniqueFilesHashed':len(cache),'scope':'Independent exact current6seal source/artifact/evidence byte hashes and aggregate identity; no GPU or app test repeated','limits':['GPU proof is isolated EGL host driver, ARMload proof is Android native translation; no running Game frame or physical phone qualification.','Actual client update proof is241→242full only. Compatibility received official static certificate/manifest/byte verification and its device installation remains unverified.','Source/result/archive helpers stay available, while temporary emulator images and private laboratory keys may be retired without affecting any bound file.']};out=V/'seals-current-binding-check.json';assert not out.exists();out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'status':'passed','checkedBindings':count,'uniqueFilesHashed':len(cache)}))
