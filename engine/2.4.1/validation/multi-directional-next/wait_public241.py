import pathlib,json,urllib.request,urllib.error,datetime,time
H=pathlib.Path(__file__).resolve().parent;O=H/'public241';O.mkdir(exist_ok=True)
API='https://api.github.com/repos/kennethlaffelay-art/RUSSIA-RP/';HEAD='5ac572f672631ec618923e4b141719a699437a1d';deadline=datetime.datetime(2026,12,8,3,45,tzinfo=datetime.timezone.utc);history=[];last=None
def fetch(path):
 req=urllib.request.Request(API+path,headers={'User-Agent':'RUSSIA-RP-Independent-Release-QA','Accept':'application/vnd.github+json','Cache-Control':'no-cache'})
 try:
  with urllib.request.urlopen(req,timeout=25)as r:return json.load(r)
 except urllib.error.HTTPError as ex:
  if ex.code==404:return None
  raise
while datetime.datetime.now(datetime.timezone.utc)<deadline:
 w=fetch('actions/runs/47979889860');assert w and w['head_sha']==HEAD
 row={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'workflowStatus':w['status'],'workflowConclusion':w['conclusion']}
 if w['status']=='completed'and w['conclusion']!='success':
  row['failed']=True;(O/'workflow-failure.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8');print(json.dumps(row),flush=True);raise SystemExit(2)
 release=fetch('releases/tags/russia-rp-v2.4.1');row['publicReleaseAvailable']=release is not None;history.append(row);(O/'wait-history.json').write_text(json.dumps(history,indent=2)+'\n',encoding='utf8')
 state=(w['status'],w['conclusion'],release is not None)
 if state!=last:print(json.dumps(row),flush=True);last=state
 if release is not None:
  assert not release['draft']and release['prerelease']and release['target_commitish']==HEAD and release['tag_name']=='russia-rp-v2.4.1'
  if w['status']=='completed':
   (O/'api-before.json').write_text(json.dumps(release,indent=2)+'\n',encoding='utf8');(O/'workflow-public.json').write_text(json.dumps(w,indent=2)+'\n',encoding='utf8');print(json.dumps({'public':True,'releaseID':release['id'],'assets':len(release['assets']),'workflow':'success'}),flush=True);break
 time.sleep(30)
else:print(json.dumps({'public':False,'deadlineUTC':deadline.isoformat(),'status':'not_published_by_deadline'}),flush=True);raise SystemExit(3)
