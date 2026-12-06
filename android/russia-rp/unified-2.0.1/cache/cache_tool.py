"""Read-only cache indexing and deterministic release packaging. No network/publishing."""
import argparse,hashlib,json,os,pathlib,re,shutil,tempfile,zipfile,zlib
ROOT=pathlib.Path(os.environ.get('RRP_WORKSPACE',pathlib.Path.cwd()));HERE=pathlib.Path(os.environ.get('RRP_CACHE_HOME',ROOT/'work/unified-launch-20261206/cache'))
REF=ROOT/'work/crmp-mobile-rebase-20261206/cache'
LOCAL={'Adjustable.cfg','SAMP/settings.ini','data/settings.ini','gta_sa.set','gtasatelem.set','stream.ini','wn_graphics.cfg'}
SKIP=LOCAL|{'SAMP/svlog.txt','SAMP/wn/goodbye you.txt','api.json','reBRClientLog.txt'}
MAX_PART=512*1024*1024
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def valid_path(s):
 if not isinstance(s,str) or not s or len(s)>320 or '\\' in s or ':' in s or re.search(r'[\x00-\x1f\x7f]',s):return False
 return all(x not in ('','.','..') and not x.endswith((' ','.')) and not re.fullmatch(r'(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?',x) for x in s.split('/'))
def write(p,j):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def load_manifest(p=None):
 j=json.loads((pathlib.Path(p) if p else HERE/'target-manifest.json').read_text('utf8'));seen=set()
 for x in j['files']:
  if not valid_path(x['path']) or x['path'].lower() in seen or not re.fullmatch('[0-9a-f]{64}',x['sha256']) or not isinstance(x['size'],int) or x['size']<0:raise ValueError('Unsafe/duplicate target manifest entry')
  if x['path'] in SKIP:raise ValueError('Local/private path in managed manifest')
  seen.add(x['path'].lower())
 return j
def plan():
 current=json.loads((REF/'current-manifest.json').read_text('utf8'));e=json.loads((REF/'evidence-manifest.json').read_text('utf8'))
 apk=ROOT/e['apk']['path']
 if sha(apk)!=e['apk']['sha256']:raise ValueError('Donor APK changed')
 with zipfile.ZipFile(apk) as z:stock=json.loads(z.read('assets/classic/weik-stock.json'))
 full={};patch={}
 for origin,items in [('apk',e['apk']['bundled_defaults_and_patches']),('legacy_defaults',e['separate_local_defaults_archive']['members'])]:
  for x in items:
   target=x['logical_target'];v={'source':origin,'member':x.get('apk_path',x.get('path')),'sha256':x['sha256'],'size':x['bytes']}
   (patch if x['kind']=='patch_payload' else full)[target]=v
 files=[];recipes=[];unresolved=[]
 for name,x in sorted(current['entries'].items()):
  if name in SKIP:continue
  if not valid_path(name):raise ValueError('Invalid known cache path')
  files.append({'path':name,'size':x['bytes'],'sha256':x['sha256']})
  base=stock['files'].get(name);recipe=None
  if name in current['signed_channel']['entries']:recipe={'source':'channel20','member':name}
  elif name in full and full[name]['sha256']==x['sha256'] and full[name]['size']==x['bytes']:recipe=full[name]
  elif base and base[0]==x['sha256'] and base[1]==x['bytes']:recipe={'source':'stock','member':name}
  elif base and name in patch:recipe={'source':'ws14_patch','base':{'source':'stock','member':name,'sha256':base[0],'size':base[1]},'patch':patch[name],'targetHashMustMatch':True}
  else:unresolved.append(name)
  recipes.append({'path':name,'size':x['bytes'],'sha256':x['sha256'],'recipe':recipe})
 target={'schema':'rrp-cache-targets-v1','generation':20,'baseGeneration':16,'publicPathPolicyRevision':2,'sourceManifestSHA256':sha(REF/'current-manifest.json'),'cacheFamily':'GTA-SA-mobile-Weik','runtimeCompatibilityProven':False,'files':files,'excludedLocalPaths':sorted(SKIP),'sourcePhonePathConfirmed':False}
 write(HERE/'target-manifest.json',target);load_manifest()
 sources={'stock':{'url':stock['url'],'size':stock['size'],'sha256':stock['sha256']},'apk':{'localPath':e['apk']['path'],'sha256':e['apk']['sha256']},'legacy_defaults':{'localPath':e['separate_local_defaults_archive']['path'],'sha256':e['separate_local_defaults_archive']['sha256'],'provenance':'Existing local donor overlay; do not imply this is already published'},'channel20':current['signed_channel']['asset_pack']}
 sources['apk'].update(url='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshud-rp-v1.7.40/RUSSIA-RP-1.7.40.apk',size=e['apk']['bytes'])
 sources['legacy_defaults'].update(url='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshd9-cache-v1.7.38/defaults-8786a549a92120c5a2204e6fae83f8439355b75ee24258a6d7a56ab20a2694d4.zip',size=e['separate_local_defaults_archive']['bytes'],provenance='Public immutable GitHub release, exact local SHA256 verified')
 write(HERE/'source-plan.json',{'schema':'rrp-cache-source-plan-v1','sources':sources,'files':recipes,'unresolved':unresolved,'phoneWakeInspected':False,'assembledOrUploaded':False,'requiredOrder':['stock bytes / exact verified phone reuse','APK/local donor defaults and WS14 patches to generation16 target hashes','signature-verified channel20 overlay','verify every final target hash','package new immutable release assets'],'limitations':['Recipes and known hashes are not a complete locally installed cache.','WS14 recipes must validate exact stock input, output size and target SHA; patch bytes are not final cache files.','Current SA mobile cache is not made reVC-compatible by renaming or repacking.']})
 print(json.dumps({'files':len(files),'bytes':sum(x['size'] for x in files),'excluded':len(SKIP),'unresolved':unresolved,'manifestSHA256':sha(HERE/'target-manifest.json')}))
def safe_file(root,name):
 if not valid_path(name):raise ValueError('Unsafe path')
 p=root
 for part in name.split('/'):
  p=p/part
  if p.is_symlink():raise ValueError('Symlink/reparse point rejected')
 if os.path.commonpath([str(root.resolve()),str(p.resolve())])!=str(root.resolve()):raise ValueError('Path leaves source root')
 return p
def index(root,out,manifest=None):
 root=root.resolve();j=load_manifest(manifest);rows=[]
 for x in j['files']:
  p=safe_file(root,x['path']);r={'path':x['path'],'expectedSize':x['size'],'expectedSHA256':x['sha256']}
  if not p.is_file():r['status']='missing'
  else:r.update(size=p.stat().st_size,sha256=sha(p));r['status']='match' if r['size']==x['size'] and r['sha256']==x['sha256'] else 'different'
  rows.append(r)
 result={'schema':'rrp-readonly-cache-index-v1','root':str(root),'sourceModified':False,'privateFilesReadOrCopied':False,'files':rows,'counts':{v:sum(r['status']==v for r in rows) for v in ['match','different','missing']},'unknownAndLocalFiles':'not read, copied or recorded; only pinned public allowlist considered'};write(out,result);return result
def pack(root,out,manifest=None,part_limit=MAX_PART,repo='kennethlaffelay-art/RUSSIA-RP',tag='rrp-cache-g20-r2',compress=False):
 if part_limit<1 or part_limit>MAX_PART:raise ValueError('Part limit must be1..512MiB')
 if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',tag):raise ValueError('Invalid repository/tag')
 root=root.resolve();out=out.resolve()
 if out.exists():raise ValueError('Output must be a NEW directory; source and prior output stay unchanged')
 if os.path.commonpath([str(root),str(out)]) in (str(root),str(out)):raise ValueError('Source/output must be disjoint')
 j=load_manifest(manifest)
 # Full verification before any bulk output. Unknown and local files are never opened.
 checked=[]
 for x in j['files']:
  p=safe_file(root,x['path'])
  if not p.is_file() or p.stat().st_size!=x['size'] or sha(p)!=x['sha256']:raise ValueError('Incomplete/different cache: '+x['path'])
  checked.append((x,p))
 out.mkdir(parents=True);assets={};files=[]
 for x,p in checked:
  segments=[];filehash=hashlib.sha256();offset=0
  with p.open('rb') as src:
   while offset<x['size']:
    n=min(part_limit,x['size']-offset);h=hashlib.sha256();temp=out/'part.pending'
    with temp.open('xb') as dst:
     left=n
     while left:
      b=src.read(min(1024*1024,left))
      if not b:raise ValueError('Source changed during packaging')
      dst.write(b);h.update(b);filehash.update(b);left-=len(b)
    decoded_hash=h.hexdigest();encoding='raw';decoded_size=n
    if compress:
     packed=temp.with_suffix('.deflate');encoder=zlib.compressobj(6,zlib.DEFLATED,-15)
     with temp.open('rb') as raw,packed.open('xb') as dst:
      for block in iter(lambda:raw.read(1024*1024),b''):dst.write(encoder.compress(block))
      dst.write(encoder.flush())
     if packed.stat().st_size<n:temp.unlink();packed.rename(temp);encoding='deflate'
     else:packed.unlink()
    packed_size=temp.stat().st_size;digest=sha(temp);name='cache-'+digest+'.bin';final=out/name
    if final.exists():
     if final.stat().st_size!=packed_size or sha(final)!=digest:raise ValueError('Content hash collision or corrupt output')
     temp.unlink()
    else:temp.rename(final)
    assets[name]={'name':name,'size':packed_size,'sha256':digest,'url':'https://github.com/'+repo+'/releases/download/'+tag+'/'+name}
    segments.append({'asset':name,'assetOffset':0,'fileOffset':offset,'size':packed_size,'decodedSize':decoded_size,'encoding':encoding,'sha256':digest,'decodedSHA256':decoded_hash});offset+=n
   if src.read(1) or filehash.hexdigest()!=x['sha256']:raise ValueError('Source changed during packaging')
  files.append({**x,'segments':segments})
 if len(assets)+2>1000:raise ValueError('GitHub release asset count exceeds1000')
 release={'schema':'rrp-cache-release-v1','generation':j['generation'],'repository':repo,'tag':tag,'targetManifestSHA256':sha(pathlib.Path(manifest) if manifest else HERE/'target-manifest.json'),'assets':sorted(assets.values(),key=lambda x:x['name']),'files':files,'signatureStatus':'unsigned-local-draft-not-for-live-channel','sourceModified':False}
 write(out/'manifest.json',release);(out/'manifest.sha256').write_text(sha(out/'manifest.json')+'  manifest.json\n',encoding='ascii');return release
def selftest():
 count=0
 for p in ['data/gta.dat','texdb/gta3.img','SAMP/TIMECYC.DAT']:
  assert valid_path(p);count+=1
 for p in ['../x','/x','C:/x','a\\b','a//b','a/./b','a/../b','a\x00b','a\nb','nul.txt','a.','a ']:
  assert not valid_path(p);count+=1
 with tempfile.TemporaryDirectory() as t:
  d=pathlib.Path(t);src=d/'src';src.mkdir();(src/'a.bin').write_bytes(b'abcdefghij');(src/'private').write_bytes(b'ACCOUNT SECRET')
  m=d/'targets.json';write(m,{'schema':'rrp-cache-targets-v1','generation':20,'files':[{'path':'a.bin','size':10,'sha256':sha(src/'a.bin')}]})
  r=pack(src,d/'parts',m,4);assert [s['size'] for s in r['files'][0]['segments']]==[4,4,2];count+=1
  restored=b''.join((d/'parts'/s['asset']).read_bytes() for s in r['files'][0]['segments']);assert restored==b'abcdefghij';count+=1
  assert sha(src/'private')==hashlib.sha256(b'ACCOUNT SECRET').hexdigest() and all(x['name'].endswith('.bin') for x in r['assets']);count+=1
  assert all(x['size']<=4 and sha(d/'parts'/x['name'])==x['sha256'] for x in r['assets']);count+=1
  (src/'a.bin').write_bytes(b'corrupted!')
  try:pack(src,d/'bad',m,4);raise AssertionError('accepted invalid source')
  except ValueError:assert not (d/'bad').exists();count+=1
 write(HERE/'tool-checks.json',{'pass':True,'checks':count,'onlySyntheticFixturePacked':True,'wakeInspected':False,'networkOrPublicationPerformed':False});print(json.dumps({'pass':True,'checks':count}))
if __name__=='__main__':
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);sub.add_parser('plan');sub.add_parser('selftest')
 for c in ['index','pack']:
  q=sub.add_parser(c);q.add_argument('--root',required=True,type=pathlib.Path);q.add_argument('--out',required=True,type=pathlib.Path);q.add_argument('--manifest',type=pathlib.Path)
 a=p.parse_args()
 if a.cmd=='plan':plan()
 elif a.cmd=='selftest':selftest()
 elif a.cmd=='index':print(json.dumps(index(a.root,a.out,a.manifest)['counts']))
 else:print(json.dumps({'assets':len(pack(a.root,a.out,a.manifest)['assets'])}))
