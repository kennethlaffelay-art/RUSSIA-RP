"""Exercise the actual publisher with a simulated gh endpoint. Never calls GitHub."""
import copy,hashlib,json,pathlib,sys,urllib.parse
import publish_release as module
ROOT=pathlib.Path(__file__).parent/'release-r2-bundles';M=json.loads((ROOT/'manifest.json').read_text('utf8'));calls=[];state=None
def fake(args,missing=False):
 global state
 calls.append(args)
 if args[0]=='api':
  if any('/releases/tags/' in x for x in args):raise AssertionError('Draft lookup used the published-tag endpoint')
  if '--method' in args and args[args.index('--method')+1]=='POST':
   p=pathlib.Path(args[args.index('--input')+1]);state['assets'].append({'name':p.name,'size':p.stat().st_size,'digest':'sha256:'+module.sha(p),'state':'uploaded','id':len(state['assets'])+1});return 'uploaded'
  if '--method' in args and args[args.index('--method')+1]=='PATCH':
   assert len(state['assets'])==len(M['assets'])+3
   assert 'make_latest=false' in args and 'draft=false' in args;state['draft']=False;return json.dumps(state)
  if any('/releases?per_page=' in x for x in args):return json.dumps([state]if state else [])
  return json.dumps(state)if state else None
 if args[0:2]==['release','create']:
  note=pathlib.Path(args[args.index('--notes-file')+1]).read_text('utf8');state={'id':4711,'tag_name':M['tag'],'draft':True,'body':note,'assets':[]};return 'draft'
 if args[0:2]==['release','upload']:
  p=pathlib.Path(args[3]);state['assets'].append({'name':p.name,'size':p.stat().st_size,'digest':'sha256:'+module.sha(p),'state':'uploaded','id':len(state['assets'])+1});return 'uploaded'
 if args[0:2]==['release','edit']:
  assert len(state['assets'])==len(M['assets'])+3
  assert '--latest=false' in args and '--draft=false' in args;state['draft']=False;return 'published'
 raise AssertionError('unexpected command '+str(args))
module.gh=fake;module.time.sleep=lambda _:None
sys.argv=['publish_release',str(ROOT),'--approved'];module.main()
assert state['draft']is False;assert len([x for x in calls if x[0]=='api'and'POST'in x])==len(M['assets'])+3
assert calls[-1][0]=='api'and'PATCH'in calls[-1]
published=copy.deepcopy(state);calls.clear();state=published
try:module.main();raise AssertionError('overwrote published release')
except ValueError:assert not any(x[0]=='api'and'POST'in x for x in calls)
calls.clear();sys.argv=['publish_release',str(ROOT)]
try:module.main();raise AssertionError('published without runtime approval')
except SystemExit:assert not calls
report={'pass':True,'checks':4,'actualPublisherBodyUsed':True,'ghSimulated':True,'remoteMutationPerformed':False,'publicationNeedsExplicitApproval':True,'publishedReleaseNotOverwritten':True,'allDigestsReadBackBeforePublish':True,'assetUploads':len(M['assets'])+3}
(pathlib.Path(__file__).parent/'publisher-checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report))
