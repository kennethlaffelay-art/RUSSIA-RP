"""Publish only byte-verified artifacts; keep the release draft until every asset exists."""
import hashlib,json,os,pathlib,subprocess,sys,time,urllib.parse,urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
REPO='kennethlaffelay-art/RUSSIA-RP';TAG='russia-rp-v2.2.2'
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def run(*cmd,allowed=False,stdin=None):
 p=subprocess.run(cmd,capture_output=True,text=True,input=stdin)
 if p.returncode and not allowed:raise ValueError('GitHub release command failed: '+p.stderr[-1000:])
 return p
def main():
 out=pathlib.Path(sys.argv[1]).resolve();m=json.loads((ROOT/'metadata.json').read_text('utf8'));expected={}
 for name,row in m['publishAssets'].items():
  p=(out if row['location']=='output' else ROOT)/name
  if p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:raise ValueError('Publication asset differs: '+name)
  expected[name]=(p,row)
 metadata=ROOT/'metadata.json';expected['metadata.json']=(metadata,{'bytes':metadata.stat().st_size,'sha256':sha(metadata)})
 # The tag endpoint omits drafts without a published Git tag. Select by ID instead.
 candidates=json.loads(run('gh','api','repos/'+REPO+'/releases?per_page=100').stdout)
 matches=[r for r in candidates if r['tag_name']==TAG]
 if len(matches)>1:raise ValueError('Ambiguous existing release; no overwrite')
 if matches:release=matches[0]
 else:
  payload={'tag_name':TAG,'target_commitish':os.environ['GITHUB_SHA'],'name':'RUSSIA RP 2.2.2 — ресурсы и прежний магазин','body':(ROOT/'notes.md').read_text('utf8'),'draft':True,'prerelease':True,'make_latest':'false'}
  release=json.loads(run('gh','api','--method','POST','repos/'+REPO+'/releases','--input','-',stdin=json.dumps(payload)).stdout)
 releasePath='repos/'+REPO+'/releases/'+str(release['id']);existing={a['name']:a for a in release['assets']}
 for name,(p,row) in expected.items():
  if name in existing:
   a=existing[name]
   if a['size']!=row['bytes'] or a.get('digest')!='sha256:'+row['sha256']:raise ValueError('Existing release asset conflicts; no overwrite: '+name)
  else:
   if not release['draft']:raise ValueError('Published release is incomplete; do not mutate it automatically')
   upload=release['upload_url'].split('{',1)[0]+'?name='+urllib.parse.quote(name,safe='')
   if not upload.startswith('https://uploads.github.com/'):raise ValueError('Unexpected asset upload host')
   contentType='application/vnd.android.package-archive' if name.endswith('.apk') else 'application/zip' if name.endswith('.zip') else 'application/json' if name.endswith('.json') else 'text/plain; charset=utf-8' if name.endswith(('.txt','.md')) else 'application/octet-stream'
   request=urllib.request.Request(upload,data=p.read_bytes(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','Content-Type':contentType},method='POST')
   with urllib.request.urlopen(request,timeout=300) as response:uploaded=json.load(response)
   if uploaded['name']!=name or uploaded['size']!=row['bytes']:raise ValueError('Asset upload acknowledgement differs')
   del request
 for attempt in range(10):
  actual=json.loads(run('gh','api',releasePath).stdout);assets={a['name']:a for a in actual['assets']}
  if all(n in assets and assets[n]['size']==row['bytes'] and assets[n].get('digest')=='sha256:'+row['sha256'] for n,(p,row) in expected.items()):break
  if attempt==9:raise ValueError('Release asset readback differs')
  time.sleep(2)
 if actual['draft']:run('gh','api','--method','PATCH',releasePath,'--input','-',stdin=json.dumps({'draft':False,'prerelease':True,'make_latest':'false'}))
 final=json.loads(run('gh','api',releasePath).stdout)
 if final['draft']:raise ValueError('Release stayed draft')
 print(json.dumps({'published':True,'tag':TAG,'url':final['html_url'],'assetDigestsVerified':len(expected),'privateKeysUploaded':False}))
if __name__=='__main__':main()
