"""Reuse immutable public bytes when only the managed path policy changes."""
import copy,hashlib,json,os,pathlib,shutil
HERE=pathlib.Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def link(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():
  if sha(src)!=sha(dst):raise ValueError('Existing revision output differs')
  return
 try:os.link(src,dst)
 except OSError:shutil.copyfile(src,dst)
target=json.loads((HERE/'target-manifest.json').read_text('utf8'));expected={x['path']:x for x in target['files']};old=json.loads((HERE/'release/manifest.json').read_text('utf8'))
root=HERE/'materialized-g20-r2';root.mkdir(exist_ok=True)
for path,x in expected.items():
 if any(c in ('','.','..')for c in path.split('/')) or '\\' in path or ':' in path:raise ValueError('Unsafe target')
 source=HERE/'materialized-g20'/path;dest=root/path
 if source.stat().st_size!=x['size'] or sha(source)!=x['sha256']:raise ValueError('Source no longer matches pinned public target')
 link(source,dest)
 if dest.stat().st_size!=x['size'] or sha(dest)!=x['sha256']:raise ValueError('Revision readback failed')
plan=json.loads((HERE/'source-plan.json').read_text('utf8'));kinds={}
for x in plan['files']:kind=x['recipe']['source'];kinds[kind]=kinds.get(kind,0)+1
report={'schema':'rrp-materialized-cache-v1','complete':len(expected)==313,'fileCount':len(expected),'bytes':sum(x['size']for x in expected.values()),'files':list(expected.values()),'recipeKinds':kinds,'sourcePhoneWakeRead':False,'runtimeLogExcluded':True,'privatePathsCopied':False,'runtimeTested':False,'verifiedReuseOfIdenticalPublicR1Bytes':True}
(HERE/'materialize-r2-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
release=copy.deepcopy(old);release['tag']='rrp-cache-g20-r2';release['targetManifestSHA256']=sha(HERE/'target-manifest.json');release['publicPathPolicyRevision']=2
release['files']=[x for x in old['files']if x['path']in expected]
if len(release['files'])!=len(expected):raise ValueError('Prior release does not cover new target set')
for x in release['files']:
 if (x['size'],x['sha256'])!=(expected[x['path']]['size'],expected[x['path']]['sha256']):raise ValueError('Changed bytes require actual repacking')
used={s['asset']for x in release['files']for s in x['segments']};release['assets']=[x for x in release['assets']if x['name']in used]
out=HERE/'release-r2';out.mkdir(exist_ok=True)
for x in release['assets']:
 x['url']=x['url'].replace('/rrp-cache-g20-r1/','/rrp-cache-g20-r2/')
 link(HERE/'release'/x['name'],out/x['name'])
(out/'manifest.json').write_text(json.dumps(release,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(out/'manifest.sha256').write_text(sha(out/'manifest.json')+'  manifest.json\n',encoding='ascii')
from verify_release import verify
print(json.dumps(verify(out)))
