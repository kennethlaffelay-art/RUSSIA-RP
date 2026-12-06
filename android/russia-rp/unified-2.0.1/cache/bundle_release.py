"""Consolidate encoded ranges without recompressing or changing target bytes."""
import copy,hashlib,json,pathlib,re
LIMIT=512*1024*1024
def bundle(source,out):
 source=pathlib.Path(source).resolve();out=pathlib.Path(out).resolve()
 if out.exists():raise ValueError('Bundle output must be a NEW directory')
 m=json.loads((source/'manifest.json').read_text('utf8'));groups=[];group=[];size=0
 for a in sorted(m['assets'],key=lambda x:x['name']):
  if not re.fullmatch(r'cache-[0-9a-f]{64}\.bin',a['name']) or not 0<a['size']<=LIMIT:raise ValueError('Invalid input asset')
  if size+a['size']>LIMIT:groups.append(group);group=[];size=0
  group.append(a);size+=a['size']
 if group:groups.append(group)
 out.mkdir(parents=True);mapping={};assets=[]
 for number,items in enumerate(groups):
  temp=out/('bundle-'+str(number)+'.pending');whole=hashlib.sha256();offset=0;locations=[]
  with temp.open('xb') as dst:
   for a in items:
    p=source/a['name'];h=hashlib.sha256();n=0
    if p.is_symlink() or p.stat().st_size!=a['size']:raise ValueError('Unsafe/changed input asset')
    with p.open('rb') as src:
     for block in iter(lambda:src.read(1024*1024),b''):dst.write(block);h.update(block);whole.update(block);n+=len(block)
    if n!=a['size'] or h.hexdigest()!=a['sha256']:raise ValueError('Encoded input asset hash mismatch')
    locations.append((a['name'],offset));offset+=n
  digest=whole.hexdigest();name='cache-'+digest+'.bin';temp.rename(out/name)
  assets.append({'name':name,'size':offset,'sha256':digest,'url':'https://github.com/'+m['repository']+'/releases/download/'+m['tag']+'/'+name})
  for old,start in locations:mapping[old]=(name,start)
 result=copy.deepcopy(m);result['assets']=assets;result['packLayout']='bounded-concatenated-segments-v1'
 for f in result['files']:
  for s in f['segments']:
   name,start=mapping[s['asset']];s['asset']=name;s['assetOffset']+=start
 (out/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');digest=hashlib.sha256((out/'manifest.json').read_bytes()).hexdigest();(out/'manifest.sha256').write_text(digest+'  manifest.json\n',encoding='ascii')
 return result
if __name__=='__main__':
 import sys
 r=bundle(sys.argv[1],sys.argv[2]);print(json.dumps({'bundles':len(r['assets']),'files':len(r['files']),'bytes':sum(x['size']for x in r['assets'])}))
