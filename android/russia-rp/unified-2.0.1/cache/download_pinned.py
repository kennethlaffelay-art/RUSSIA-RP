"""Bounded HTTP ranges, resumable local chunks, final mandatory SHA-256."""
import concurrent.futures,hashlib,json,pathlib,time,urllib.request
CHUNK=16*1024*1024
def digest(p,algorithm='sha256'):
 if algorithm not in ('sha256','sha1'):raise ValueError('Unsupported digest algorithm')
 h=hashlib.new(algorithm)
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def download(url,size,sha,name,directory,workers=6,algorithm='sha256'):
 directory=pathlib.Path(directory);directory.mkdir(parents=True,exist_ok=True)
 final=directory/name;part=directory/(name+'.part');pieces=directory/(name+'.ranges');pieces.mkdir(exist_ok=True)
 if final.exists():
  if final.stat().st_size==size and digest(final,algorithm)==sha:return final
  raise ValueError('Completed pinned source hash mismatch')
 offset=part.stat().st_size if part.exists() else 0
 if offset>size:raise ValueError('Pinned partial exceeds source length')
 ranges=[(a,min(a+CHUNK,size)) for a in range(offset,size,CHUNK)]
 def fetch(bounds):
  a,b=bounds;n=b-a;p=pieces/(str(a)+'-'+str(b)+'.range')
  if p.is_file() and p.stat().st_size==n:return p
  for attempt in range(40):
   try:
    # Cache-busting keys contain only public offsets, never expiring redirect URLs.
    u=url+('&' if '?' in url else '?')+'rrp_range='+str(a)+'-'+str(b-1)+'&try='+str(attempt)
    req=urllib.request.Request(u,headers={'Range':'bytes='+str(a)+'-'+str(b-1),'Accept-Encoding':'identity','User-Agent':'RUSSIA-RP-CacheBuilder/1'})
    with urllib.request.urlopen(req,timeout=60) as r:
     expected='bytes '+str(a)+'-'+str(b-1)+'/'+str(size)
     if r.status!=206 or r.headers.get('Content-Range')!=expected:raise OSError('Range server did not honor exact bounded request')
     if r.headers.get('Content-Encoding','identity')!='identity':raise OSError('Encoded range response')
     pending=p.with_suffix('.pending');remaining=n
     with pending.open('wb') as f:
      while remaining:
       block=r.read(min(1024*1024,remaining))
       if not block:raise OSError('Truncated HTTP range')
       f.write(block);remaining-=len(block)
      if r.read(1):raise OSError('Oversized HTTP range')
    pending.replace(p);return p
   except (OSError,ValueError) as e:
    print(json.dumps({'rangeStart':a,'retry':attempt+1,'reason':type(e).__name__,'httpCode':getattr(e,'code',None)}),flush=True);time.sleep(min(attempt+1,10))
  raise OSError('Bounded download retries exhausted at '+str(a))
 with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool,part.open('ab') as out:
  for p in pool.map(fetch,ranges):
   with p.open('rb') as f:
    for block in iter(lambda:f.read(1024*1024),b''):out.write(block);offset+=len(block)
   out.flush();print(json.dumps({'download':name,'verifiedRangeBytes':offset,'total':size}),flush=True)
 if part.stat().st_size!=size or digest(part,algorithm)!=sha:raise ValueError('Full pinned source SHA mismatch; never use cache')
 part.rename(final);return final
