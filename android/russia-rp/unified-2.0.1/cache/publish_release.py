"""Explicit approved CI publication only: draft, bounded assets, SHA readback, publish."""
import argparse,hashlib,json,pathlib,re,subprocess,time,os,urllib.parse
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def gh(args,missing=False):
 for attempt in range(12):
  r=subprocess.run(['gh',*args],capture_output=True,text=True)
  if r.returncode==0:return r.stdout
  if missing and ('HTTP 404' in r.stderr or 'release not found' in r.stderr.lower()):return None
  if any(s in r.stderr.lower() for s in ['secondary rate limit','rate limit exceeded','http 429','http 502','http 503','http 504']):
   print(json.dumps({'githubRetry':attempt+1,'delaySeconds':60}),flush=True)
   for _ in range(6):time.sleep(10)
   continue
  raise RuntimeError('GitHub command failed: '+r.stderr[:500])
 raise RuntimeError('GitHub retry budget exhausted; draft retained for resume')

def find_release(repo,tag):
 found=[]
 for page in range(1,11):
  rows=json.loads(gh(['api','repos/'+repo+'/releases?per_page=100&page='+str(page)]))
  if not isinstance(rows,list):raise ValueError('Unexpected authenticated releases collection')
  found.extend(x for x in rows if x.get('tag_name')==tag)
  if len(rows)<100:break
 else:raise ValueError('Release collection bound exceeded')
 if len(found)>1:raise ValueError('Ambiguous draft release tag')
 return found[0] if found else None
def main():
 p=argparse.ArgumentParser();p.add_argument('directory',type=pathlib.Path);p.add_argument('--approved',action='store_true');a=p.parse_args()
 if not a.approved:raise SystemExit('Publication requires the authorized workflow gate')
 root=a.directory.resolve();m=json.loads((root/'manifest.json').read_text('utf8'));repo=m['repository'];tag=m['tag']
 proof=json.loads((root/'verification.json').read_text('utf8'))
 if not proof.get('pass') or proof.get('files')!=len(m['files']):raise ValueError('Missing successful reconstruction proof')
 if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo) or not re.fullmatch(r'rrp-cache-[A-Za-z0-9_.-]+',tag):raise ValueError('Invalid cache release identity')
 files={x['name']:{'size':x['size'],'sha256':x['sha256']}for x in m['assets']}
 for name in ['manifest.json','manifest.sha256','verification.json']:files[name]={'size':(root/name).stat().st_size,'sha256':sha(root/name)}
 if len(files)>16:raise ValueError('Use consolidated bundles; refusing upload request burst')
 for name,x in files.items():
  if '/' in name or '\\' in name or (root/name).stat().st_size!=x['size'] or sha(root/name)!=x['sha256']:raise ValueError('Publish input integrity mismatch')
 marker='Manifest SHA256: '+files['manifest.json']['sha256']
 release=find_release(repo,tag)
 if release is None:
  notes=root/'publish-notes.txt';notes.write_text(str(len(m['files']))+' hash-verified public files. Native runtime compatibility is not established by this data release.\n'+marker+'\n',encoding='utf8')
  target=os.environ.get('GITHUB_SHA','')
  if target and not re.fullmatch(r'[0-9a-f]{40}',target):raise ValueError('Invalid source commit')
  gh(['release','create',tag,'--repo',repo,'--draft','--latest=false','--title','RUSSIA RP cache '+tag,'--notes-file',str(notes)]+(['--target',target] if target else []))
  for _ in range(6):
   release=find_release(repo,tag)
   if release is not None:break
   time.sleep(1)
  if release is None:raise ValueError('Created draft is not visible in authenticated release collection')
 release_id=int(release['id'])
 if release_id<1:raise ValueError('Invalid draft release ID')
 endpoint='repos/'+repo+'/releases/'+str(release_id)
 release=json.loads(gh(['api',endpoint]))
 if not release.get('draft') or marker not in release.get('body',''):raise ValueError('Refuse to replace published or differently built release')
 actual={x['name']:x for x in release.get('assets',[])}
 if set(actual)-set(files):raise ValueError('Unexpected existing draft assets; root review required')
 for name,want in files.items():
  x=actual.get(name)
  if x:
   if x.get('state')=='starter' and x.get('size',-1)==0:
    gh(['api','--method','DELETE','repos/'+repo+'/releases/assets/'+str(int(x['id']))])
   elif x.get('size')==want['size'] and x.get('digest')=='sha256:'+want['sha256']:continue
   else:raise ValueError('Existing draft asset differs; never clobber')
  upload='https://uploads.github.com/repos/'+repo+'/releases/'+str(release_id)+'/assets?name='+urllib.parse.quote(name,safe='')
  gh(['api','--method','POST','--header','Content-Type: application/octet-stream','--input',str(root/name),upload]);print(json.dumps({'uploaded':name,'bytes':want['size']}),flush=True);time.sleep(2)
 readback=json.loads(gh(['api',endpoint]));got={x['name']:x for x in readback.get('assets',[])}
 if set(got)!=set(files) or any(got[n].get('size')!=x['size'] or got[n].get('digest')!='sha256:'+x['sha256'] for n,x in files.items()):raise ValueError('Remote asset digest readback failed; draft retained')
 gh(['api','--method','PATCH',endpoint,'--field','draft=false','--raw-field','make_latest=false']);print(json.dumps({'published':tag,'releaseID':release_id,'assets':len(files),'latest':False}),flush=True)
if __name__=='__main__':main()
