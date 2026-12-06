"""Copy only reviewed public cache recipes into the NEW launcher source tree."""
import hashlib,json,pathlib,zipfile
ROOT=pathlib.Path.cwd();BASE=ROOT/'work/unified-launch-20261206';CACHE=BASE/'cache';ASSETS=BASE/'client/src/main/assets'
plan=json.loads((CACHE/'source-plan.json').read_text('utf8'));target=json.loads((CACHE/'target-manifest.json').read_text('utf8'))
legacy=ROOT/plan['sources']['legacy_defaults']['localPath']
def sha(b):return hashlib.sha256(b).hexdigest()
if sha(legacy.read_bytes())!=plan['sources']['legacy_defaults']['sha256']:raise ValueError('Legacy overlay archive changed')
members={}
def item(x):
 if not isinstance(x,dict):return
 if x.get('source')=='apk':x['androidAsset']=x['member'].removeprefix('assets/')
 if x.get('source')=='legacy_defaults':
  name=x['member'];prefix='assets/weik-defaults/'
  if not name.startswith(prefix):raise ValueError('Unexpected donor path')
  rel=name[len(prefix):]
  if any(k in ('','.','..') for k in rel.split('/')) or '\\' in rel or ':' in rel:raise ValueError('Unsafe asset name')
  x['androidAsset']='unified/defaults/'+rel;members[name]=x
 for v in x.values():
  if isinstance(v,dict):item(v)
for f in plan['files']:item(f['recipe'])
with zipfile.ZipFile(legacy) as z:
 for name,x in members.items():
  entry=z.getinfo(name)
  if (entry.external_attr>>16)&0o170000==0o120000:raise ValueError('Symlink donor member')
  b=z.read(entry)
  if len(b)!=x['size'] or sha(b)!=x['sha256']:raise ValueError('Donor member mismatch')
  p=ASSETS/x['androidAsset'];p.parent.mkdir(parents=True,exist_ok=True)
  if p.exists() and p.read_bytes()!=b:raise ValueError('Refuse to replace an unexpected existing asset')
  p.write_bytes(b)
stock_apk=ROOT/plan['sources']['apk']['localPath']
with zipfile.ZipFile(stock_apk) as z:stock=json.loads(z.read('assets/classic/weik-stock.json'))
plan['stockEntries']=stock['files'];plan['sources']['legacy_defaults']['bundledPublicMembers']=len(members)
for name,j in [('source-plan.json',plan),('target-manifest.json',target)]:
 p=ASSETS/'unified'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
report={'copiedPublicAssets':len(members),'bytes':sum(x['size'] for x in members.values()),'donorModified':False,'privateOrLocalSettingsCopied':False,'files':[{'androidAsset':x['androidAsset'],'size':x['size'],'sha256':x['sha256']} for x in members.values()]}
(CACHE/'android-asset-bundle.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps({'members':len(members),'bytes':report['bytes']}))
