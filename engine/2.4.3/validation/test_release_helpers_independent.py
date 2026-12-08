"""Independent bounded descriptor/template review; never opens APK bodies."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,io,json,os,re,sys,textwrap,types
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parent;WS=LATE.parents[1];TOOLS=LATE/'release-tools'
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
FULL='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
COMPAT='34b1b59168d76be4f69ec1e708392e5935757f7452abbe5c6d58e0861401d066'
def sha(b):return hashlib.sha256(b).hexdigest()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 reviewed=[LATE/'prepare_release_tools.py',*(TOOLS/n for n in('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml'))];start={str(p.relative_to(WS)).replace('\\','/'):sha(p.read_bytes())for p in reviewed};checks=[]
 def check(name,value):assert value,name;checks.append({'name':name,'passed':True})
 def refused(name,fn):
  try:fn()
  except (ValueError,KeyError,AssertionError,TypeError,RuntimeError):checks.append({'name':name,'passed':True,'refused':True})
  else:raise AssertionError(name)
 deriv=module('rrp243_independent_derivation',LATE/'prepare_release_tools.py');v=module('rrp243_independent_validator',TOOLS/'reconstruct_release.py')
 for name in deriv.NAMES:check('exact deterministic derivation '+name,deriv.derive(name)==(TOOLS/name).read_text('utf8'))
 for p in reviewed:
  if p.suffix=='.py':compile(p.read_text('utf8'),str(p),'exec')
 check('base242 bytes/hash',v.BASE_SHA256=='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'and v.BASE_BYTES==374783213)
 check('immutable resources240',v.RESOURCE_REFERENCE=={'release':'russia-rp-v2.4.0','url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854.zip','bytes':33933648,'sha256':'bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'})
 argv=sys.argv;sys.argv=['reconstruct.py','MUST_NOT_OPEN_BASE.apk','MUST_NOT_WRITE_OUT','MUST_NOT_OPEN_SIGNER']
 try:refused('unfrozen main before any APK read',v.main)
 finally:sys.argv=argv
 for x in('../x','a/b','a\\b','C:bad','/abs','NUL','nul.txt','CON','com1.exe','LPT9','x\0y','x'*129,'é.txt',''):
  check('unsafe leaf rejected '+repr(x),not v.leaf(x))
 for x in('qa.json','full.part-000','source.zip.enc','sampler-component-independent-qualification.json'):check('safe leaf '+x,v.leaf(x))
 row={'bytes':20,'sha256':'a'*64,'parts':[{'name':'full.part-000','bytes':20,'sha256':'a'*64}]};m={'payloads':{'full.part-000':{'bytes':20,'sha256':'a'*64}}}
 check('valid bounded parts',v.parts(m,row,'full',v.MAX_FRAME_BYTES)==row['parts'])
 for name,change in(('out-of-order',lambda x:x['parts'][0].update(name='full.part-001')),('traversal',lambda x:x['parts'][0].update(name='../x')),('zero-byte',lambda x:x['parts'][0].update(bytes=0)),('boolean-byte',lambda x:x['parts'][0].update(bytes=True)),('bad-digest',lambda x:x['parts'][0].update(sha256='G'*64)),('extra-key',lambda x:x['parts'][0].update(secret='x')),('part-hash-not-bound',lambda x:x['parts'][0].update(sha256='b'*64))):
  q=copy.deepcopy(row);change(q);refused('part descriptor '+name,lambda q=q:v.parts(m,q,'full',v.MAX_FRAME_BYTES))
 q=copy.deepcopy(row);q['bytes']=384001;q['parts'][0]['bytes']=384001;mm={'payloads':{'full.part-000':{'bytes':384001,'sha256':'a'*64}}};refused('384001-byte part refused',lambda:v.parts(mm,q,'full',v.MAX_FRAME_BYTES))
 q=copy.deepcopy(row);q['bytes']=v.MAX_FRAME_BYTES+1;refused('frame byte bound',lambda:v.parts(m,q,'full',v.MAX_FRAME_BYTES))
 q=copy.deepcopy(row);q['parts']*=1025;refused('part count bound',lambda:v.parts(m,q,'full',v.MAX_FRAME_BYTES))
 # Actual payload validator with memory-backed files; no filesystem traversal.
 blobs={'qa.json':b'qa','source-backup.json':b'backup'}
 class MemoryFile:
  def __init__(self,name=''):self.name=name
  def __truediv__(self,name):return MemoryFile(name)
  def is_symlink(self):return False
  def is_file(self):return self.name in blobs
  def stat(self):return types.SimpleNamespace(st_size=len(blobs[self.name]))
  def open(self,mode):return io.BytesIO(blobs[self.name])
 v.HERE=MemoryFile();v.sha=lambda p:sha(blobs[p.name]);pm={'payloads':{n:{'bytes':len(b),'sha256':sha(b)}for n,b in blobs.items()}}
 v.payloads(pm);check('payload inventory real validator positive',True)
 for name,model in(('missing-required',{'payloads':{'qa.json':pm['payloads']['qa.json']}}),('unsafe-name',{'payloads':{'../x':{'bytes':1,'sha256':'a'*64}}}),('wrong-hash',{'payloads':{'qa.json':{'bytes':2,'sha256':'0'*64},'source-backup.json':pm['payloads']['source-backup.json']}})):
  refused('payload '+name,lambda model=model:v.payloads(model))
 # Source flags must refuse before creating target output or reading parts.
 backup={'sha256':'a'*64,'bytes':100,'roundTripVerified':True,'independentDecryptionVerified':True,'allMemberHashesVerified':True,'privateKeyIncluded':False,'keyUploaded':False};v.EXPECTED_SOURCE_SHA256='a'*64;v.EXPECTED_SOURCE_BYTES=100;model={'sourceBackup':{'name':'source.zip.enc','sha256':'a'*64,'bytes':100}}
 for name,key,value in(('private-key','privateKeyIncluded',True),('key-upload','keyUploaded',True),('no-roundtrip','roundTripVerified',False),('no-independent-decrypt','independentDecryptionVerified',False),('missing-member-verification','allMemberHashesVerified',False)):
  bad=copy.deepcopy(backup);bad[key]=value;v.read=lambda p,bad=bad:bad;refused('source backup '+name,lambda:v.source_backup(model,None))
 # Execute the actual eight-substitution AST, no prepare.main, no staging write.
 prepare=(TOOLS/'prepare_publication.py').read_text('utf8');tree=ast.parse(prepare);loop=next(n for n in ast.walk(tree)if isinstance(n,ast.For)and isinstance(n.iter,ast.List)and len(n.iter.elts)==8)
 helper=(TOOLS/'reconstruct_release.py').read_text('utf8');reports={'full':{'apkSHA256':FULL,'apkBytes':374865217},'compat':{'apkSHA256':COMPAT,'apkBytes':374799681}};evidence={n:b'independent synthetic metadata'for n in deriv.EVIDENCE}
 def need(ok,message):
  if not ok:raise ValueError(message)
 ns={'helper':helper,'reports':reports,'backup':{'sha256':'1'*64,'bytes':100},'qbytes':b'qa','evidence':evidence,'sha':sha,'need':need};exec(compile(ast.Module(body=[loop],type_ignores=[]),'actual-eight-freeze-substitutions','exec'),ns)
 frozen=ns['helper'];check('eight exact freeze markers resolved','PENDING_FROZEN'not in frozen and 'EXPECTED_EVIDENCE={}'not in frozen and FULL in frozen and COMPAT in frozen)
 duplicate=ns.copy();duplicate['helper']=helper+"\nEXPECTED_FULL_BYTES=0\n";refused('duplicate freeze marker refuses',lambda:exec(compile(ast.Module(body=[loop],type_ignores=[]),'actual-eight-freeze-substitutions','exec'),duplicate))
 # Execute actual tag-resolver and asset-check snippets with finite synthetic API.
 wf=(TOOLS/'publish.template.yml').read_text('utf8');tagstart=wf.index("          obj=api('git/ref/tags/");tagend=wf.index("          assets=release['assets']",tagstart);resolver=textwrap.dedent(wf[tagstart:tagend]);expectedCommit='c'*40
 def resolve(objects,first):
  def api(path):return {'object':first}if path.startswith('git/ref/')else{'object':objects[path.split('/')[-1]]}
  exec(resolver,{'api':api,'re':re,'os':types.SimpleNamespace(environ={'GITHUB_SHA':expectedCommit})})
 resolve({}, {'type':'commit','sha':expectedCommit});check('tag direct reviewed commit',True)
 resolve({'a'*40:{'type':'tag','sha':'b'*40},'b'*40:{'type':'commit','sha':expectedCommit}},{'type':'tag','sha':'a'*40});check('bounded annotated tag resolves',True)
 refused('tag foreign commit',lambda:resolve({},{'type':'commit','sha':'d'*40}))
 refused('tag invalid sha',lambda:resolve({},{'type':'commit','sha':'bad'}))
 refused('tag cycle',lambda:resolve({'a'*40:{'type':'tag','sha':'a'*40}},{'type':'tag','sha':'a'*40}))
 refused('tag unexpected object type',lambda:resolve({},{'type':'tree','sha':expectedCommit}))
 chain={str(i)*40:{'type':'tag','sha':str(i+1)*40}for i in range(1,6)};chain['6'*40]={'type':'commit','sha':expectedCommit};refused('tag chain depth bound',lambda:resolve(chain,{'type':'tag','sha':'1'*40}))
 assetend=wf.index("          print('Verified every draft",tagend);assetcode=textwrap.dedent(wf[tagend:assetend]);expectedAssets={'a.apk':(1,'sha256:'+'1'*64),'b.apk':(2,'sha256:'+'2'*64)};assets=[{'name':n,'size':s,'digest':d,'state':'uploaded'}for n,(s,d)in expectedAssets.items()]
 def verify(aa):exec(assetcode,{'release':{'assets':aa},'expected':expectedAssets,'paths':[1,2]})
 verify(assets);check('every draft asset name size digest positive',True)
 for name,mutate in(('wrong-digest',lambda a:a[0].update(digest='sha256:'+'0'*64)),('no-digest',lambda a:a[0].pop('digest')),('wrong-size',lambda a:a[0].update(size=999)),('not-uploaded',lambda a:a[0].update(state='new')),('duplicate-name',lambda a:a[0].update(name='b.apk'))):
  aa=copy.deepcopy(assets);mutate(aa);refused('uploaded asset '+name,lambda aa=aa:verify(aa))
 refused('uploaded asset missing',lambda:verify(assets[:1]));refused('uploaded asset extra',lambda:verify(assets+assets[:1]))
 check('workflow reconstruct before any tag POST',wf.index('python release/2.4.3/reconstruct.py')<wf.index('gh api --method POST'))
 check('workflow POST before verify-tag draft before digest before publish',wf.index('gh api --method POST')<wf.index('gh release create --verify-tag')<wf.index('Verify every uploaded draft asset')<wf.index('gh release edit'))
 check('non404 errors fail closed','if e.code!=404:raise'in wf);check('no overwrite CLI','--clobber'not in wf and '--force'not in wf)
 check('source digest flags/private key gate preserved',"backup['privateKeyIncluded'] is False"in prepare and "backup['keyUploaded'] is False"in prepare)
 # Actual final streaming helper with tiny pre-existing synthetic fixture only.
 capsule=module('rrp243_independent_capsule',TOOLS/'create_capsules.py');cli=WS/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe';fixture=TOOLS/'stream-fixtures'
 assert capsule.file_sha(cli)=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111'
 assert (fixture/'base.bin').stat().st_size==32768 and(fixture/'target.bin').stat().st_size==46784 and(fixture/'frame.zst').stat().st_size<=65536
 count=(fixture/'target.bin').stat().st_size;digest=capsule.file_sha(fixture/'target.bin')
 capsule.verify_stream(cli,fixture/'base.bin',fixture/'frame.zst',count,digest,ROOT/'release-review-stream-ok.log');check('actual pinned CLI streaming helper positive tiny fixture',True)
 refused('actual pinned CLI streaming helper wrong count',lambda:capsule.verify_stream(cli,fixture/'base.bin',fixture/'frame.zst',count-1,digest,ROOT/'release-review-stream-count.log'))
 refused('actual pinned CLI streaming helper wrong digest',lambda:capsule.verify_stream(cli,fixture/'base.bin',fixture/'frame.zst',count,'0'*64,ROOT/'release-review-stream-digest.log'))
 end={str(p.relative_to(WS)).replace('\\','/'):sha(p.read_bytes())for p in reviewed};check('reviewed helper files unchanged throughout',start==end)
 result={'schema':'rrp-late-release-helper-independent-checks-v1','passed':True,'checks':len(checks),'assertions':checks,'reviewedPins':start,'testSourceSHA256':sha(Path(__file__).read_bytes()),'APKFilesOpened':0,'wholeAPKBuffers':0,'helperFilesModified':False,'publicationPerformed':False,'actualStagedReconstructionPerformed':False,'scope':'pure deterministic derivation, actual validator/AST/snippet descriptor models and structural review; no cryptographic APK recovery or GitHub mutation'}
 (ROOT/'release-helper-independent-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('assertions','reviewedPins')}))
if __name__=='__main__':main()
