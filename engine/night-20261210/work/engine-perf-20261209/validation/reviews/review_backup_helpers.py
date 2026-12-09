"""Read-only245 backup helper/ZIP/checkpoint review; writes only own JSON.

No canary/private credential/key code, encrypt/decrypt, upload, Git or release runs.
"""
from pathlib import Path
import ast,hashlib,json,os,zipfile
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];W=ROOT.parents[1];OLD=ROOT.parent/'engine-graphics-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 checks=[]
 def ok(n,v):assert v,n;checks.append(n)
 deriv=json.loads((ROOT/'backup-helper-derivation.json').read_text('utf8'));helpers=[r['file']for r in deriv['files']];ok('eight declared helpers',len(helpers)==8)
 capture={}
 # Replay only the generator's pure transform loop. Its save callback is
 # replaced by a memory capture and its final report/print statements removed.
 tree=ast.parse((ROOT/'prepare_backup_helpers.py').read_text('utf8'));node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
 node.body=[n for n in node.body if not(isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and((isinstance(n.value.func,ast.Attribute)and n.value.func.attr=='write_text')or(isinstance(n.value.func,ast.Name)and n.value.func.id=='print')))]
 ns={'Path':Path,'hashlib':hashlib,'json':json,'R':ROOT,'OLD':OLD,'sha':sha,'save':lambda name,s:capture.__setitem__(name,s.encode())};exec(compile(ast.Module(body=[node],type_ignores=[]),'read-only-memory-derivation','exec'),ns);ns['main']()
 for row in deriv['files']:
  n=row['file'];ok('parent pin '+n,file_sha(OLD/n)==row['parentSHA256']);ok('candidate pin '+n,file_sha(ROOT/n)==row['candidateSHA256']);ok('memory-only exact derivation '+n,capture[n]==(ROOT/n).read_bytes())
 selected=['archive_source.py','prepare_checkpoint.py','verify_encrypted_release.py','upload_encrypted_backup.py']
 for name in selected:
  text=(ROOT/name).read_text('utf8');t=ast.parse(text);f=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='fs');s={'os':os};exec(compile(ast.Module(body=[f],type_ignores=[]),'fs-only','exec'),s);fs=s['fs'];raw=ROOT.resolve();long=fs(raw)
  ok(name+' current root extended',str(long).startswith('\\\\?\\')if os.name=='nt'else long==raw);ok(name+' extended idempotence',fs(long)==long)
  if os.name=='nt':
   unc=fs(Path('\\\\server\\share\\folder\\file.py'));ok(name+' UNC encoding',str(unc)=='\\\\?\\UNC\\server\\share\\folder\\file.py')
   w=long.parents[1];ok(name+' required relative path containment',(w/ROOT.relative_to(W)/'recovery-dependencies/manifest.json').resolve().is_relative_to(long.resolve()))
 ok('decrypt helper byte-identical pinned033cc',file_sha(ROOT/'backup-tools/decrypt_source_backup.cjs')=='033cc292d067cf159668aed94be6919f115c905108e898742cac69bd13c09fdd')
 req=json.loads((ROOT/'recovery-dependencies/required-stage-files.json').read_text('utf8'));dep=json.loads((ROOT/'recovery-dependencies/manifest.json').read_text('utf8'));ok('required147 dependencies266',len(req['files'])==147 and len(dep['files'])==266)
 receipts=[]
 for p in(ROOT/'backup').glob('release-input-*.json'):
  d=json.loads(p.read_bytes())
  if d['bytes']==8301105 and d['members']==541:receipts.append((p,d))
 ok('unique declared candidate8301105/541',len(receipts)==1);receipt,d=receipts[0];archive=Path(d['privateZIP']);ok('candidate ZIP byteSHA',archive.stat().st_size==d['bytes']and file_sha(archive)==d['sha256'])
 with zipfile.ZipFile(archive)as z:
  names=z.namelist();ok('541 unique safe members',len(names)==len(set(names))==541 and all(not n.startswith(('/','\\'))and'..'not in Path(n).parts for n in names));manifest=json.loads(z.read('RECOVERY-MANIFEST.json'));prefix='work/engine-perf-20261209/';rows={r['path']:r for r in manifest['members']};ok('exact manifest inventory',set(names)=={'RECOVERY-MANIFEST.json'}|{prefix+n for n in rows})
  total=0
  for name,row in rows.items():
   h=hashlib.sha256();count=0
   with z.open(prefix+name)as f:
    for b in iter(lambda:f.read(1048576),b''):count+=len(b);h.update(b)
   ok('member '+name,count==row['bytes']and h.hexdigest()==row['sha256']);total+=count
  ok('candidate source total below128MiB',total<=128*1024**2)
  for row in req['files']:
   local=Path(row['path']).relative_to(ROOT.relative_to(W)).as_posix();ok('required coverage '+local,local in rows and(rows[local]['bytes'],rows[local]['sha256'])==(row['bytes'],row['sha256']))
  for row in dep['files']:
   n=row['bundledPath'];ok('dependency coverage '+row['originWorkspacePath'],n in rows and(rows[n]['bytes'],rows[n]['sha256'])==(row['bytes'],row['sha256']))
  for n in ['prepare_backup_helpers.py',*helpers]:ok('reviewed helper in candidate '+n,n in rows and rows[n]['sha256']==file_sha(ROOT/n))
 # Check the ACTUAL current public checkpoint's inclusion/exclusion, without
 # running the canary scanner (which would need private material).
 checkpoint=ROOT/'source-checkpoint-public.json';cp=json.loads(checkpoint.read_text('utf8'));public={r['path']:r for r in cp['files']};ok('public checkpoint unique paths',len(public)==len(cp['files']))
 for row in dep['files']:
  n=row['bundledPath'];ok('public dependency policy '+row['originWorkspacePath'],(n in public)==row['publicText'])
 for row in req['files']:
  n=Path(row['path']).relative_to(ROOT.relative_to(W)).as_posix();ok('public stage policy '+n,(n in public)==row['publicText'])
 report={'schema':'rrp245-backup-helper-independent-readonly-review-v1','status':'passed-current-pinned-scope','checkCount':len(checks),'checks':checks,'sourceBinding':{n:file_sha(ROOT/n)for n in['prepare_backup_helpers.py',*helpers]},'artifactBinding':{'derivationSHA256':file_sha(ROOT/'backup-helper-derivation.json'),'requiredStageSHA256':file_sha(ROOT/'recovery-dependencies/required-stage-files.json'),'dependencyManifestSHA256':file_sha(ROOT/'recovery-dependencies/manifest.json'),'checkpointSHA256':file_sha(checkpoint),'candidateZIP_SHA256':d['sha256'],'candidateZIPBytes':d['bytes'],'candidateZIPMembers':d['members']},'privateKeysRead':False,'privateCredentialFilesRead':False,'AESRepeated':False,'FTPConnected':False,'GitChanged':False,'runtimeChanged':False,'archiveExtracted':False,'productionAPKRead':False,'reviewSourceSHA256':file_sha(Path(__file__)),'findings':[],'limits':['Source/generator/fs and actual local candidate ZIP/public checkpoint coverage only. No encrypt/decrypt/canary or upload helper main was run; canary and AES authentication remain parent evidence.','The uploaded-helper authorization relies on the parent pipeline verifying the cipher first; uploader itself checks owned path, cipher magic, local hash and full remote hash, not AES authenticity. No live FTP rename/concurrency test was performed.','Filesystem scope assumes an authenticated private source and unshared destination/backup namespace. fs handles extended drive/UNC syntax, not arbitrary concurrent writers or Windows component-length changes.','Generic file/cipher size assertions in historical helpers can occur after read_bytes; current bounded candidate sizes were checked, but hostile oversized-input allocation behavior is not qualified.','Candidate contains the reviewed helpers and413 required stage/dependency files; later follow-up reports are outside that already-frozen candidate and belong to final snapshot.']}
 p=OUT/'backup245-helper-independent-review.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'checks':len(checks),'sha256':file_sha(p)}))
if __name__=='__main__':main()
