"""Bounded246 source/QA recovery closure; no keys, ZIP, execution or network.

Inventory mode may inspect the currently available seals. Final materialization
requires all five frozen seals plus the frozen current QA aggregate.
"""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import argparse,ast,hashlib,json,os,re,stat
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[1]
OUT=ROOT/'recovery-dependencies';V=ROOT/'validation/recovery'
BUILD_SHA='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'
QA_SHA='6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd'
CANON={'apk246-static-independent-qualification.json','graphics246-integration-independent-qualification.json','scene246-abi-independent-qualification.json','skin-normal-android-independent-qualification.json','skin-normal-independent-qualification.json'}
MAX_FILE=16*1024**2;MAX_TOTAL=128*1024**2;MAX_DEPS_HARD=2048
DENIED_PARTS={'.codex','private','.ssh','.aws','.git'}
EXTERNAL_PREFIXES=('work/unified-launch-20261206/toolchain/python/','work/unified-launch-20261206/toolchain/sdk/','work/unified-launch-20261206/toolchain/jdk/','work/unified-launch-20261206/toolchain/zstd-cli/')
MANUAL={
 'work/engine-perf-20261209/build_apk.py':'Exact parent input to246 builder derivation.',
 **{'work/engine-perf-20261209/release-tools/'+name:'Exact parent input to246 release helper derivation.'for name in('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')},
 'work/engine-perf-20261209/recovery-dependencies/manifest.json':'Immutable parent small replay closure; only its aliases are reused.',
 'work/engine-perf-20261209/recovery-dependencies/restore_workspace.py':'Exact reviewed parent restorer source.',
 'work/engine-graphics-20261209/lighting/car-next/pure_vm.py':'Concrete pure_vm prerequisite used by source-capture helpers.',
 'work/scene-upgrade-20261206/native-research/audit_shadows.py':'Transitive pure_vm ELF reader/disassembler.',
 'work/scene-upgrade-20261206/build_game.py':'Raw ZIP/AXML/signature boundary helper imported by builder.',
 'work/unified-launch-20261206/client/backend/axml.py':'Binary manifest parser, source only.',
 'work/unified-launch-20261206/client/backend/dex.py':'Transitive local parser source.',
 'work/unified-launch-20261206/toolchain/toolchain.json':'SDK/JDK/Python toolchain metadata, not installation bytes.'}
IMPORT_MAP={'pure_vm':'work/engine-graphics-20261209/lighting/car-next/pure_vm.py','audit_shadows':'work/scene-upgrade-20261206/native-research/audit_shadows.py','axml':'work/unified-launch-20261206/client/backend/axml.py','dex':'work/unified-launch-20261206/client/backend/dex.py'}
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
 t=str(p.absolute())
 return p if os.name!='nt'or t.startswith('\\\\?\\')else Path('\\\\?\\UNC\\'+t[2:]if t.startswith('\\\\')else'\\\\?\\'+t)
def logical(p):
 t=str(p)
 if t.startswith('\\\\?\\UNC\\'):t='\\\\'+t[8:]
 elif t.startswith('\\\\?\\'):t=t[4:]
 return Path(t)
def canonical(p):return logical(fs(Path(p).absolute()).resolve())
def safe_rel(value):
 assert isinstance(value,str)and 0<len(value)<=1024 and '\\'not in value and ':'not in value and '\0'not in value
 p=PurePosixPath(value);assert not p.is_absolute()and p.as_posix()==value and all(n not in('','.','..')for n in p.parts)
 assert p.parts[0]in('work','outputs')and not any(x.lower()in DENIED_PARTS for x in p.parts)
 assert p.suffix.lower()not in('.p12','.pfx','.jks','.keystore','.key')and p.name!='.env'
 for part in p.parts:
  assert not any(c in part for c in '<>"|?*')and not any(ord(c)<32 for c in part)and not part.endswith(('.', ' '))
  name=part.split('.')[0].upper();assert name not in('CON','PRN','AUX','NUL')and not(len(name)==4 and name[:3]in('COM','LPT')and name[3]in'123456789')
 return p.as_posix()
def reject_links(p):
 p=Path(p).absolute();assert p.is_relative_to(W)
 for part in(p,*p.parents):
  q=fs(part);assert not q.is_symlink()and not(getattr(q,'is_junction',lambda:False)()),'Symlink/reparse path rejected'
  if part==W:break
def read_small(p):
 reject_links(p);q=fs(p);before=q.stat();assert stat.S_ISREG(before.st_mode)and before.st_size<=MAX_FILE
 with q.open('rb')as f:
  opened=os.fstat(f.fileno());assert (opened.st_dev,opened.st_ino,opened.st_size)==(before.st_dev,before.st_ino,before.st_size);b=f.read(MAX_FILE+1)
 after=q.stat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)and len(b)==before.st_size
 reject_links(p);return b
def public_text(path,b):
 if b.startswith((b'\x7fELF',b'MZ',b'\x89PNG',b'PK\x03\x04'))or path.suffix.lower()in('.so','.dll','.apk','.png','.rgba','.npz','.dff','.bin','.record','.zip','.enc','.zst'):return False
 if path.suffix.lower()=='.json'and len(b)>1024**2:return False
 try:b.decode('utf8')
 except UnicodeError:return False
 return True
def normalize(value,context):
 assert isinstance(value,str)and '\0'not in value;value=value.replace('\\','/');p=Path(value)
 if p.is_absolute():
  p=canonical(p)
  if not p.is_relative_to(W):return p
  return safe_rel(p.relative_to(W).as_posix())
 if value.startswith(('work/','outputs/')):return safe_rel(value)
 stage=next((x for x in(context.parent,*context.parents)if x.parent==W/'work'),None)
 candidates=[context.parent/value]+([stage/value]if stage else[]);found=[canonical(x)for x in candidates if fs(x).is_file()]
 assert found,'Unresolved relative binding: '+value;assert len(set(found))==1,'Ambiguous local binding: '+value
 return safe_rel(found[0].relative_to(W).as_posix())
def external_reason(rel,p,size):
 if isinstance(rel,Path):
  t=rel.as_posix().lower();assert '/.codex/private/'not in t and not any(x in t for x in('/.ssh/','/.aws/'))
  assert 'rrp-ndk-'in t or'codex-runtimes/'in t or'/java/'in t or'/android/'in t,'Unapproved outside-workspace binding'
  return 'External official toolchain/runtime/package; metadata pin only.'
 if rel.startswith(EXTERNAL_PREFIXES):return 'External SDK/JDK/package/tool installation; metadata pin only.'
 if p.name.lower()in('libgame.so','libmp.so','libgtasa.so','librenderer.so'):return 'Original pinned Game/MP/renderer binary; obtain from immutable baseline APK, not source backup.'
 if p.suffix.lower()=='.apk'and(rel.startswith('outputs/')or size>MAX_FILE or p.name.startswith('RUSSIA-RP-')):return 'Signed production APK is external; canonical size/hash pin retained, body not read.'
 if size>MAX_FILE and p.suffix.lower()in('.img','.dat','.txd','.zip','.7z','.enc','.zst','.exe','.dll','.jar','.bin'):return 'Original large bank/archive/tool artifact external; canonical pin retained, body not read.'
 return None
def write_exact(p,b):
 assert p.absolute().is_relative_to(ROOT);reject_links(p);fs(p.parent).mkdir(parents=True,exist_ok=True)
 if fs(p).exists():assert read_small(p)==b,'Bundled immutable bytes differ'
 else:
  with fs(p).open('xb')as f:f.write(b)
def ast_paths(path,raw):
 """Interpret only path literals/assignments. Never import or execute the script."""
 try:tree=ast.parse(raw.decode('utf8'))
 except(SyntaxError,UnicodeError):return [],[]
 env={'__file__':str(path)};search=[path.parent];local=[];unresolved=[]
 def ev(node):
  if isinstance(node,ast.Constant)and isinstance(node.value,(str,int)):return node.value
  if isinstance(node,ast.Name):return env.get(node.id)
  if isinstance(node,ast.BinOp):
   a,b=ev(node.left),ev(node.right)
   if isinstance(node.op,ast.Div)and isinstance(a,Path)and isinstance(b,str):return a/b
   if isinstance(node.op,ast.Add)and isinstance(a,str)and isinstance(b,str):return a+b
  if isinstance(node,ast.Attribute):
   a=ev(node.value)
   if isinstance(a,Path)and node.attr=='parent':return a.parent
   if isinstance(a,Path)and node.attr=='parents':return a.parents
  if isinstance(node,ast.Subscript):
   a,b=ev(node.value),ev(node.slice)
   if a is not None and type(b)is int:
    try:return a[b]
    except(TypeError,IndexError):return None
  if isinstance(node,ast.Call):
   if isinstance(node.func,ast.Name)and node.func.id in('Path','str')and len(node.args)==1:
    v=ev(node.args[0]);return Path(v)if node.func.id=='Path'and isinstance(v,(str,Path))else str(v)if node.func.id=='str'and isinstance(v,(str,Path))else None
   if isinstance(node.func,ast.Attribute):
    a=ev(node.func.value)
    if isinstance(a,Path)and node.func.attr in('resolve','absolute'):return canonical(a)
    if isinstance(a,Path)and node.func.attr=='as_posix':return a.as_posix()
  return None
 for node in tree.body:
  if isinstance(node,(ast.Assign,ast.AnnAssign)):
   value=ev(node.value)
   for target in(node.targets if isinstance(node,ast.Assign)else[node.target]):
    if isinstance(target,ast.Name)and value is not None:env[target.id]=value
 for node in ast.walk(tree):
  if isinstance(node,ast.Call)and isinstance(node.func,ast.Attribute):
   name=node.func.attr
   if name in('insert','append')and isinstance(node.func.value,ast.Attribute)and node.func.value.attr=='path':
    for arg in node.args:
     value=ev(arg)
     if isinstance(value,str):value=Path(value)
     if isinstance(value,Path)and value.is_absolute()and value.is_relative_to(W):search.append(value)
   if name=='spec_from_file_location'and len(node.args)>1:
    value=ev(node.args[1])
    if isinstance(value,Path):local.append((value,'Static importlib local module'))
    else:unresolved.append({'line':node.lineno,'kind':'dynamic-import-expression','text':ast.unparse(node.args[1])[:180]})
   if name in('read_bytes','read_text','open'):
    value=ev(node.func.value)
    if isinstance(value,Path):local.append((value,'Static literal local read/hash prerequisite'))
  if isinstance(node,(ast.Import,ast.ImportFrom)):
   modules=[x.name for x in node.names]if isinstance(node,ast.Import)else[node.module]if node.module else[]
   for module in modules:
    top=module.split('.')[0];found=[x/(top+'.py')for x in search if fs(x/(top+'.py')).is_file()]
    if not found and top in IMPORT_MAP:found=[W/IMPORT_MAP[top]]
    if found:local.append((canonical(found[0]),'Static local Python import '+top))
 return local,unresolved
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--inventory',action='store_true');args=ap.parse_args();V.mkdir(parents=True,exist_ok=True)
 seals={name:ROOT/'validation/qualification'/name for name in CANON};missing=[name for name,p in seals.items()if not fs(p).is_file()];qa=ROOT/'qa.json'
 if not args.inventory:assert not missing and fs(qa).is_file(),'Final closure requires five canonical seals and frozen qa.json'
 build=ROOT/'build/scene-build-report.json';native=json.loads(read_small(build));assert sha(read_small(build))==BUILD_SHA and len(native['sourceSHA256'])==56
 rows={};data_by_sha={};origins={};external={};pending=[];visited=set();binding_records=0;dynamic=[];drifts={};historical=[];discovered=[]
 rebind_path=W/'work/engine-graphics-20261209/validation/activation-independent/final-stats-rebind.json'
 assert sha(read_small(rebind_path))=='cacec3ecb211b55c73c47f84c5684f669a539fe846c519177c5ffd6ee699c737'
 rebind=json.loads(read_small(rebind_path));assert rebind['status']=='passed'and rebind['entireFileExactAfterRemovingFourStatsLines']
 def add(value,digest,context,purpose,expected_bytes=None,expand=True):
  nonlocal binding_records
  assert isinstance(digest,str)and re.fullmatch('[a-f0-9]{64}',digest);rel=normalize(value,context);p=rel if isinstance(rel,Path)else W/rel;binding_records+=1
  if isinstance(rel,Path):external[str(rel)]={'path':str(rel),'sha256':digest,'bytes':expected_bytes,'scope':external_reason(rel,p,0),'bodyRead':False};return
  if rel=='work/engine-graphics-20261209/materials/material_bridge.cpp'and digest=='94bc2de4e1e0b197feb2f56d4903e68ba14870e75bfa7d7e94c4b60374e63ce7':
   approved={rebind['artifactBinding'][key]['path']:rebind['artifactBinding'][key]['sha256']for key in('historicalNativeProof','historicalPeerReview')}
   assert approved=={'work/engine-graphics-20261209/research/material-activation-audit/activation-proof.json':'e370ba3747c0dd0d6f627517844f03d80a8dd45dc040e5ff978fc0d54fbcc974','work/engine-graphics-20261209/validation/reviews/material-activation-peer-review.json':'4c1d242ecea82fd068ae3932cc1571fdd8984749be9d07864fd9e31127ff9594'}
   assert approved.get(context.relative_to(W).as_posix())==sha(read_small(context)),('Unapproved historical alias context',context.relative_to(W).as_posix(),sha(read_small(context)))
   alias=rebind['historicalSourceAliases'][rel];assert alias['sha256']==digest and(expected_bytes is None or alias['bytes']==expected_bytes)
   historical.append({'recordedWorkspacePath':rel,'recordedSHA256':digest,'historicalContext':context.relative_to(W).as_posix(),'historicalContextSHA256':sha(read_small(context)),'validatedOrigin':alias,'reviewedRebind':{'path':rebind_path.relative_to(W).as_posix(),'sha256':sha(read_small(rebind_path))},'defaultCurrentAliasPreserved':True})
   rel=alias['path'];p=W/rel
  if rel in rows:
   if rows[rel]['sha256']!=digest:drifts[rel]={'path':rel,'expectedSHA256':digest,'actualSHA256':rows[rel]['sha256'],'context':context.relative_to(W).as_posix()};return
   if expected_bytes is not None:assert rows[rel]['bytes']==expected_bytes
   origins[rel].add(purpose);return
  reject_links(p);assert fs(p).is_file();size=fs(p).stat().st_size
  if expected_bytes is not None:
   assert type(expected_bytes)is int
   if size!=expected_bytes:
    actual=sha(read_small(p))if size<=MAX_FILE and not external_reason(rel,p,size)else None
    drifts[rel]={'path':rel,'expectedBytes':expected_bytes,'actualBytes':size,'expectedSHA256':digest,'actualSHA256':actual,'context':context.relative_to(W).as_posix()};return
  if rel in drifts:return
  reason=external_reason(rel,p,size)
  if reason:
   row={'path':rel,'bytes':size,'sha256':digest,'scope':reason,'bodyRead':False}
   match=re.search(r'(RUSSIA-RP-(\d+\.\d+\.\d+)(?:-compat)?\.apk)$',rel)
   if match:row['url']='https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v'+match[2]+'/'+match[1]
   assert rel not in external or external[rel]==row;external[rel]=row;return
  raw=read_small(p)
  if sha(raw)!=digest:drifts[rel]={'path':rel,'expectedBytes':expected_bytes,'actualBytes':size,'expectedSHA256':digest,'actualSHA256':sha(raw),'context':context.relative_to(W).as_posix()};return
  rows[rel]={'path':rel,'sha256':digest,'bytes':len(raw),'publicText':public_text(p,raw)};data_by_sha[digest]=raw;origins[rel]={purpose}
  if expand:pending.append((p,raw))
 def namespace(value,context,purpose):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):add(value['path'],value['sha256'],context,purpose,value.get('bytes'))
   for k,v in value.items():
    if isinstance(v,str)and re.fullmatch('[a-f0-9]{64}',v)and('/'in k or'\\'in k):add(k,v,context,purpose)
    namespace(v,context,purpose)
  elif isinstance(value,list):
   for v in value:namespace(v,context,purpose)
 def scan(value,context):
  if isinstance(value,dict):
   for k,v in value.items():
    if k in('sourceBinding','sourceBindings','artifactBinding','artifactBindings'):namespace(v,context,'Pinned '+k+' in '+context.relative_to(W).as_posix())
    else:scan(v,context)
  elif isinstance(value,list):
   for v in value:scan(v,context)
 for name,p in sorted(seals.items()):
  if fs(p).is_file():add(p.as_posix(),sha(read_small(p)),p,'Canonical246 seal')
 add(build.as_posix(),BUILD_SHA,build,'Current246 native56 source/build')
 for name,pin in native['sourceSHA256'].items():add((ROOT/name).as_posix(),pin,build,'Active246 compiler input')
 if fs(qa).is_file():
  assert sha(read_small(qa))==QA_SHA
  q=json.loads(read_small(qa));assert q['schema']=='rrp-render246-qa-v1'and{r['name']for r in q['validations']}==CANON;add(qa.as_posix(),QA_SHA,qa,'Frozen246 QA aggregate')
  for row in q['validations']:assert sha(read_small(seals[row['name']]))==row['reportSHA256']
 for rel,purpose in MANUAL.items():p=W/rel;add(rel,sha(read_small(p)),build,purpose,expand=False)
 parent=json.loads(read_small(W/'work/engine-perf-20261209/recovery-dependencies/manifest.json'))
 for row in parent['files']:add(row.get('originWorkspacePath',row['workspacePath']),row['sha256'],build,'Inherited exact small245 replay prerequisite',row['bytes'])
 # Explicitly retain current-stage native/tiny-LAB outputs even if a report
 # uses a nonstandard artifact key or an executable has no filename extension.
 for folder in(ROOT/'build',ROOT/'validation'):
  if not fs(folder).is_dir():continue
  for item in fs(folder).rglob('*'):
   p=logical(item);rel=p.relative_to(W).as_posix()
   if not item.is_file()or any(x.lower()in DENIED_PARTS for x in p.parts)or any(x in p.name.lower()for x in('key','password','credential','secret','token')):continue
   if p.suffix.lower()not in('.so','.dll','.apk',''):continue
   safe_rel(rel);reject_links(p);size=item.stat().st_size
   if size>MAX_FILE or p.name.startswith('RUSSIA-RP-'):continue
   with item.open('rb')as f:magic=f.read(4)
   if p.suffix.lower()!='.apk'and magic[:2]!=b'MZ'and magic!=b'\x7fELF':continue
   raw=read_small(p);pin=sha(raw);was_new=rel not in rows;add(rel,pin,build,'Explicit current-stage ELF/PE/tiny-LAB APK replay/build artifact',len(raw),expand=False)
   discovered.append({'path':rel,'bytes':len(raw),'sha256':pin,'newToPinnedClosure':was_new,'publicText':False,'scope':'Retained binary output; discovery alone does not claim that every unsigned/intermediate APK was installed or executed.'})
 while pending:
  p,raw=pending.pop(0);rel=p.relative_to(W).as_posix()
  if rel in visited:continue
  visited.add(rel)
  if p.suffix.lower()=='.json':
   try:scan(json.loads(raw),p)
   except(json.JSONDecodeError,UnicodeError):pass
  elif p.suffix.lower()=='.py':
   paths,unresolved=ast_paths(p,raw);dynamic.extend({'path':rel,**item}for item in unresolved)
   for candidate,purpose in paths:
    if candidate.is_absolute()and candidate.is_relative_to(W)and fs(candidate).is_file():
     crel=safe_rel(candidate.relative_to(W).as_posix());size=fs(candidate).stat().st_size
     if external_reason(crel,candidate,size):continue
     add(crel,sha(read_small(candidate)),p,purpose)
  elif p.suffix.lower()in('.cpp','.h','.inc'):
   for name in re.findall(rb'^\s*#\s*include\s*"([^"\r\n]+)"',raw,re.M):
    candidate=canonical(p.parent/name.decode('utf8'));assert candidate.is_relative_to(W)
    if fs(candidate).is_file():add(candidate.as_posix(),sha(read_small(candidate)),p,'Quoted local C++ include')
 # Detect late source replacements after the first read without repeatedly
 # opening the same small file for every repeated historical binding record.
 for rel,row in rows.items():
  raw=read_small(W/rel)
  if len(raw)!=row['bytes']or sha(raw)!=row['sha256']:drifts[rel]={'path':rel,'expectedBytes':row['bytes'],'actualBytes':len(raw),'expectedSHA256':row['sha256'],'actualSHA256':sha(raw),'context':'final source stability sweep'}
 prefix=ROOT.relative_to(W).as_posix()+'/';stage=[{**row,'bindingPurposes':sorted(origins[rel])}for rel,row in sorted(rows.items())if rel.startswith(prefix)];deps=[{**row,'bindingPurposes':sorted(origins[rel])}for rel,row in sorted(rows.items())if not rel.startswith(prefix)]
 cap=512 if len(deps)<=512 else 1024 if len(deps)<=1024 else 2048;assert len(deps)<=MAX_DEPS_HARD
 stage_by_hash={r['sha256']:r for r in stage};objects={};files=[]
 for row in deps:
  digest=row['sha256'];shared=stage_by_hash.get(digest)
  if shared:bundled=shared['path'][len(prefix):];kind='current-stage-member'
  else:
   raw=data_by_sha[digest];text=public_text(Path('data.txt'),raw);bundled='recovery-dependencies/objects/'+digest+('.txt'if text else'.bin');kind='deduplicated-blob';objects.setdefault(digest,{'bundledPath':bundled,'sha256':digest,'bytes':len(raw),'publicText':True,'aliases':[]});objects[digest]['aliases'].append(row['path']);objects[digest]['publicText']&=row['publicText']
  files.append({'workspacePath':row['path'],'originWorkspacePath':row['path'],'bundledPath':bundled,'bytes':row['bytes'],'sha256':digest,'publicText':row['publicText'],'sourceKind':kind,'purpose':'; '.join(row['bindingPurposes'])})
 unique_bytes=sum(r['bytes']for r in objects.values());stage_bytes=sum(r['bytes']for r in stage);alias_bytes=sum(r['bytes']for r in deps);minimum_restore=unique_bytes+stage_bytes+alias_bytes
 assert minimum_restore<=MAX_TOTAL,('Restored alias/member bytes exceed128MiB',minimum_restore)
 inventory={'schema':'rrp246-source-recovery-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'final':not args.inventory,'missingCanonicalSeals':missing,'QAAvailable':fs(qa).is_file(),'canonicalSealCount':len(CANON)-len(missing),'pinnedBindingDrifts':list(drifts.values()),'reviewedHistoricalAliasMappings':historical,'explicitCurrentStageBinaries':discovered,'bindingRecordsVisited':binding_records,'uniqueWorkspaceAliases':len(rows),'dependencyAliasCount':len(deps),'requiredStageFileCount':len(stage),'deduplicatedObjectCount':len(objects),'uniqueObjectBytes':unique_bytes,'dependencyAliasBytes':alias_bytes,'requiredStageBytes':stage_bytes,'minimumRestoredBytesIncludingBlobCopies':minimum_restore,'maxDependenciesJustified':cap,'maxArchiveMembers':4096,'maxTargets':4352,'maxFileBytes':MAX_FILE,'maxTotalBytes':MAX_TOTAL,'publicTextFalseDependencies':sum(not r['publicText']for r in files),'publicTextFalseStageFiles':sum(not r['publicText']for r in stage),'externalPrerequisites':list(external.values()),'dynamicImportExpressions':dynamic,'runtimeChanged':False,'privateKeysRead':False,'productionAPKBodyRead':False,'SDKOrPackagesCopied':False}
 (V/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
 if args.inventory:print(json.dumps({k:inventory[k]for k in('canonicalSealCount','missingCanonicalSeals','pinnedBindingDrifts','dependencyAliasCount','requiredStageFileCount','deduplicatedObjectCount','uniqueObjectBytes','minimumRestoredBytesIncludingBlobCopies','maxDependenciesJustified')}));return
 assert not drifts,'Pinned binding drifts remain; final closure refused'
 OUT.mkdir(parents=True,exist_ok=True)
 for row in objects.values():write_exact(ROOT/row['bundledPath'],data_by_sha[row['sha256']])
 manifest={'schema':'rrp-render246-deduplicated-recovery-dependencies-v1','files':files,'objects':sorted(objects.values(),key=lambda r:r['bundledPath']),'dependencyCount':len(files),'uniqueObjectCount':len(objects),'totalUniqueObjectBytes':unique_bytes,'restoredDependencyAliasBytes':alias_bytes,'maxDependencies':cap,'currentQA_SHA256':sha(read_small(qa)),'nativeBuildSHA256':BUILD_SHA,'reviewedHistoricalAliasMappings':historical,'scope':'Every current/default dependency alias is restored, identical bytes stored once or reused from a required current-stage member. Historical phase alias metadata resolves only to the independently reviewed origin snapshot; current/default Graph11e remains unchanged.','privateKeysRead':False,'originalStageFilesModified':False};(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 object_required=[{'path':prefix+r['bundledPath'],'sha256':r['sha256'],'bytes':r['bytes'],'publicText':r['publicText'],'bindingPurposes':['Explicit deduplicated recovery object; binary fixture or source must not be dropped by archive filtering.']}for r in objects.values()]
 required={'schema':'rrp-render246-required-stage-bound-files-v1','files':stage+object_required,'fileCount':len(stage)+len(object_required),'totalBytes':stage_bytes+unique_bytes,'boundStageFileCount':len(stage),'recoveryObjectFileCount':len(object_required),'scope':'All current-stage pinned compiler/QA/source/artifact files AND every deduplicated object, including extensionless ELF and tiny LAB APKs. No extension filter may drop them.'};(OUT/'required-stage-files.json').write_text(json.dumps(required,indent=2)+'\n')
 (OUT/'external-prerequisites.json').write_text(json.dumps({'schema':'rrp-render246-external-recovery-prerequisites-v1','files':list(external.values()),'privateMaterial':'Original signing key and owner AES key remain outside this source bundle; neither was opened. Newly signing an update requires the same original signing key.','toolchains':'Official NDK r27d/SDK/JDK/Python packages remain external. Their metadata and known pinned checksums are retained; installations are not copied.','sourceOnly':'Restoration copies sources and fixture data only; it does not execute build/test scripts, load native code, run Game or install APKs.'},indent=2)+'\n')
 report={**inventory,'schema':'rrp246-source-recovery-closure-v1','status':'passed-verified-source-artifact-and-static-prerequisite-closure','manifestSHA256':sha(read_small(OUT/'manifest.json')),'requiredStageManifestSHA256':sha(read_small(OUT/'required-stage-files.json')),'sourceSHA256':sha(Path(__file__).read_bytes()),'sourceOnly':True,'finalArchiveAuthenticated':False,'limits':['Final archive selection/encryption/member verification is a separate root-owned step.','Only explicit pinned source/artifact namespaces and concrete static local imports/read/include prerequisites are collected. Dynamic expressions remain listed for manual replay audit; toolchain/packages/Game banks remain external.']}
 (V/'closure-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in('status','dependencyAliasCount','requiredStageFileCount','deduplicatedObjectCount','uniqueObjectBytes','minimumRestoredBytesIncludingBlobCopies','maxDependenciesJustified')}))
if __name__=='__main__':main()
