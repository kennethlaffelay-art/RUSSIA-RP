"""Pinned public-cache reconstruction. Writes only the new unified cache workspace."""
import hashlib,json,os,pathlib,shutil,struct,sys,time,urllib.request,urllib.error,zipfile
ROOT=pathlib.Path(os.environ.get('RRP_WORKSPACE',pathlib.Path.cwd()));HERE=pathlib.Path(os.environ.get('RRP_CACHE_HOME',ROOT/'work/unified-launch-20261206/cache'));PLAN=json.loads((HERE/'source-plan.json').read_text('utf8'))
DL=HERE/'downloads';OUT=HERE/'materialized-g20';DL.mkdir(exist_ok=True);OUT.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def download(url,size,digest,name):
 final=DL/name;part=DL/(name+'.part');last=0
 if final.exists():
  if final.stat().st_size==size and sha(final)==digest:return final
  raise ValueError('Existing completed download hash mismatch: '+name)
 for attempt in range(12):
  offset=part.stat().st_size if part.exists() else 0
  if offset>size:raise ValueError('Partial download exceeds pinned size')
  if offset==size:
   if sha(part)!=digest:raise ValueError('Complete download SHA mismatch; never activate')
   part.rename(final);return final
  req=urllib.request.Request(url,headers={'User-Agent':'RUSSIA-RP-CacheBuilder/1','Accept-Encoding':'identity','Range':'bytes='+str(offset)+'-'})
  try:
   with urllib.request.urlopen(req,timeout=60) as r:
    code=r.status
    if offset and code!=206:
     if code!=200:raise ValueError('Unexpected HTTP status')
     offset=0
    if code==206:
     wanted='bytes '+str(offset)+'-';actual=r.headers.get('Content-Range','')
     if not actual.startswith(wanted) or actual.split('/')[-1]!=str(size):raise ValueError('Invalid resumed Content-Range')
    if r.headers.get('Content-Encoding','identity')!='identity':raise ValueError('Encoded HTTP response')
    with part.open('ab' if offset else 'wb') as f:
     while True:
      b=r.read(1024*1024)
      if not b:break
      if offset+len(b)>size:raise ValueError('Response exceeds pinned download size')
      f.write(b);offset+=len(b)
      if time.monotonic()-last>10:print(json.dumps({'download':name,'bytes':offset,'total':size}),flush=True);last=time.monotonic()
   if offset!=size:raise OSError('Incomplete HTTP body')
  except (OSError,urllib.error.URLError) as e:
   print(json.dumps({'download':name,'retry':attempt+1,'reason':type(e).__name__}),flush=True);time.sleep(min(attempt+1,5));continue
 raise OSError('Download retry limit reached: '+name)
def safe(name):
 if not name or ':' in name or '\\' in name or any(x in ('','.','..') for x in name.split('/')):raise ValueError('Unsafe target')
 p=OUT.joinpath(*name.split('/'))
 for parent in [p,*p.parents]:
  if parent==HERE:break
  if parent.is_symlink():raise ValueError('Symlink in output')
 p.parent.mkdir(parents=True,exist_ok=True);return p
def checked_copy(stream,path,size,digest):
 h=hashlib.sha256();n=0
 with path.open('wb') as f:
  for b in iter(lambda:stream.read(1024*1024),b''):
   n+=len(b)
   if n>size:raise ValueError('Payload larger than pinned target')
   h.update(b);f.write(b)
 if n!=size or h.hexdigest()!=digest:raise ValueError('Payload SHA/size mismatch: '+path.name)
def patch_ws14(path,payload,expected_size):
 if len(payload)<16 or payload[:4]!=b'WS14':raise ValueError('Invalid WS14 magic')
 size,count=struct.unpack_from('>QI',payload,4)
 if size!=expected_size or count>1000000:raise ValueError('Invalid WS14 target header')
 pos=16
 with path.open('r+b') as f:
  f.truncate(size)
  for _ in range(count):
   if pos+12>len(payload):raise ValueError('Truncated WS14 record')
   offset,n=struct.unpack_from('>QI',payload,pos);pos+=12
   if offset+n>size or pos+n>len(payload):raise ValueError('Out-of-range WS14 record')
   f.seek(offset);f.write(payload[pos:pos+n]);pos+=n
 if pos!=len(payload):raise ValueError('Trailing WS14 bytes')
 return count
from download_pinned import download as ranged_download
def download(url,size,digest,name):return ranged_download(url,size,digest,name,DL)
sources=PLAN['sources'];stock=sources['stock'];channel=sources['channel20']
stockzip=download(stock['url'],stock['size'],stock['sha256'],'Weik-'+stock['sha256']+'.zip')
channelzip=download(channel['url'],channel['bytes'],channel['sha256'],'channel20-'+channel['sha256']+'.zip')
local={k:ROOT/sources[k]['localPath'] for k in ['apk','legacy_defaults']}
for k,p in local.items():
 if sha(p)!=sources[k]['sha256']:raise ValueError('Pinned local source changed: '+k)
archives={'stock':zipfile.ZipFile(stockzip),'channel20':zipfile.ZipFile(channelzip),**{k:zipfile.ZipFile(p) for k,p in local.items()}}
counts={};records=[]
try:
 for i,x in enumerate(PLAN['files']):
  dst=safe(x['path']);recipe=x['recipe'];kind=recipe['source'];counts[kind]=counts.get(kind,0)+1
  if dst.is_file() and dst.stat().st_size==x['size'] and sha(dst)==x['sha256']:records.append({'path':x['path'],'sha256':x['sha256'],'size':x['size'],'reused':True});continue
  temp=dst.with_name(dst.name+'.rrp-pending')
  if kind=='ws14_patch':
   b=recipe['base'];p=recipe['patch'];
   with archives[b['source']].open(b['member']) as stream:checked_copy(stream,temp,b['size'],b['sha256'])
   payload=archives[p['source']].read(p['member'])
   if len(payload)!=p['size'] or hashlib.sha256(payload).hexdigest()!=p['sha256']:raise ValueError('Patch SHA mismatch')
   patch_ws14(temp,payload,x['size'])
   if temp.stat().st_size!=x['size'] or sha(temp)!=x['sha256']:raise ValueError('WS14 final target SHA mismatch: '+x['path'])
  else:
   with archives[kind].open(recipe['member']) as stream:checked_copy(stream,temp,x['size'],x['sha256'])
  os.replace(temp,dst);records.append({'path':x['path'],'sha256':x['sha256'],'size':x['size'],'reused':False})
  if i%20==0 or i+1==len(PLAN['files']):print(json.dumps({'materialized':i+1,'total':len(PLAN['files']),'path':x['path']}),flush=True)
finally:
 for z in archives.values():z.close()
report={'schema':'rrp-materialized-cache-v1','complete':len(records)==314,'files':records,'fileCount':len(records),'bytes':sum(x['size'] for x in records),'recipeKinds':counts,'stockSHA256':stock['sha256'],'channelSHA256':channel['sha256'],'sourcePhoneWakeRead':False,'privatePathsCopied':False,'runtimeTested':False}
(HERE/'materialize-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps({'complete':report['complete'],'files':len(records),'bytes':report['bytes'],'kinds':counts}),flush=True)
