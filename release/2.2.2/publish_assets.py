"""Publish only byte-verified artifacts; keep the release draft until every asset exists."""
import hashlib,json,pathlib,subprocess,sys,time
ROOT=pathlib.Path(__file__).resolve().parent
REPO='kennethlaffelay-art/RUSSIA-RP';TAG='russia-rp-v2.2.2'
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def run(*cmd,allowed=False):
 p=subprocess.run(cmd,capture_output=True,text=True)
 if p.returncode and not allowed:raise ValueError('GitHub release command failed: '+p.stderr[-1000:])
 return p
def main():
 out=pathlib.Path(sys.argv[1]).resolve();m=json.loads((ROOT/'metadata.json').read_text('utf8'));expected={}
 for name,row in m['publishAssets'].items():
  p=(out if row['location']=='output' else ROOT)/name
  if p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:raise ValueError('Publication asset differs: '+name)
  expected[name]=(p,row)
 metadata=ROOT/'metadata.json';expected['metadata.json']=(metadata,{'bytes':metadata.stat().st_size,'sha256':sha(metadata)})
 response=run('gh','api','repos/'+REPO+'/releases/tags/'+TAG,allowed=True)
 if response.returncode:
  run('gh','release','create',TAG,'--repo',REPO,'--draft','--prerelease','--latest=false','--target',__import__('os').environ['GITHUB_SHA'],'--title','RUSSIA RP 2.2.2 — ресурсы и прежний магазин','--notes-file',str(ROOT/'notes.md'))
  response=run('gh','api','repos/'+REPO+'/releases/tags/'+TAG)
 release=json.loads(response.stdout);existing={a['name']:a for a in release['assets']}
 for name,(p,row) in expected.items():
  if name in existing:
   a=existing[name]
   if a['size']!=row['bytes'] or a.get('digest')!='sha256:'+row['sha256']:raise ValueError('Existing release asset conflicts; no overwrite: '+name)
  else:
   if not release['draft']:raise ValueError('Published release is incomplete; do not mutate it automatically')
   run('gh','release','upload',TAG,str(p),'--repo',REPO)
 for attempt in range(10):
  actual=json.loads(run('gh','api','repos/'+REPO+'/releases/tags/'+TAG).stdout);assets={a['name']:a for a in actual['assets']}
  if all(n in assets and assets[n]['size']==row['bytes'] and assets[n].get('digest')=='sha256:'+row['sha256'] for n,(p,row) in expected.items()):break
  if attempt==9:raise ValueError('Release asset readback differs')
  time.sleep(2)
 if actual['draft']:run('gh','release','edit',TAG,'--repo',REPO,'--draft=false','--prerelease','--latest=false')
 final=json.loads(run('gh','api','repos/'+REPO+'/releases/tags/'+TAG).stdout)
 if final['draft']:raise ValueError('Release stayed draft')
 print(json.dumps({'published':True,'tag':TAG,'url':final['html_url'],'assetDigestsVerified':len(expected),'privateKeysUploaded':False}))
if __name__=='__main__':main()
