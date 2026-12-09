"""Finite read-only/template negatives; no APK copies, signing, network or publish."""
from pathlib import Path
import contextlib,copy,hashlib,importlib.util,io,json,subprocess,sys,zipfile
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT.parents[1]/'work/unified-launch-20261206/toolchain/python'))
spec=importlib.util.spec_from_file_location('rrp244_validator',P/'reconstruct_release.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 checks=[]
 def refused(name,fn,contains):
  try:fn()
  except (ValueError,KeyError)as e:
   assert contains in str(e),(name,str(e));checks.append({'name':name,'refused':True,'reason':str(e)})
  else:raise AssertionError(name)
 for n in ('reconstruct_release.py','prepare_publication.py','create_capsules.py'):compile((P/n).read_text('utf8'),n,'exec')
 compile((ROOT/'prepare_release_tools.py').read_text('utf8'),'prepare_release_tools.py','exec')
 for name in('prepare_builder.py','prepare_release_tools.py'):
  spec=importlib.util.spec_from_file_location('rrp244_'+name.replace('.','_'),ROOT/name);gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)
  with contextlib.redirect_stdout(io.StringIO()):gen.main();gen.main()
  checks.append({'name':name+'-idempotent-twice','accepted':True})
 spec=importlib.util.spec_from_file_location('rrp244_builder',ROOT/'build_apk.py');builder=importlib.util.module_from_spec(spec);spec.loader.exec_module(builder)
 with zipfile.ZipFile(ROOT.parents[1]/'outputs/RUSSIA-RP-2.4.3.apk')as z:baseline_manifest=z.read('AndroidManifest.xml')
 for version in('2.4.4','2.4.4-compat'):
  raw=builder.manifest(baseline_manifest,version);xml=builder.Manifest(raw);event=next(e for _,e in xml.events()if e['tag']=='manifest');attrs={a['name']:a['value']for a in event['attributes']}
  assert attrs['versionName']==version and attrs['versionCode']==98 and attrs['package']=='com.russiarp.client'
  refused('refuse-target-as-baseline-'+version,lambda:builder.manifest(raw,version),'baseline identity differs')
  checks.append({'name':'real243-AXML-to-'+version,'accepted':True})
 spec=importlib.util.spec_from_file_location('rrp244_capsules',P/'create_capsules.py');capsules=importlib.util.module_from_spec(spec);spec.loader.exec_module(capsules)
 fixture=P/'tiny-stream-fixture';fixture.mkdir(exist_ok=True)
 cli=ROOT.parents[1]/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe'
 assert capsules.file_sha(cli)=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111'
 base=fixture/'base.bin';target=fixture/'larger.bin';frame=fixture/'patch.zst'
 for path,raw in((base,bytes(range(256))*16),(target,bytes(range(256))*16+b'bounded-larger-than-dictionary-test'*1024)):
  if path.exists():assert path.read_bytes()==raw
  else:
   with path.open('xb')as f:f.write(raw)
 if not frame.exists():
  result=subprocess.run([str(cli),'--patch-from='+str(base),'-9','-T1','--long=29',str(target),'-o',str(frame)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));assert result.returncode==0
  (fixture/'compress.log').write_bytes(result.stdout+result.stderr)
 capsules.verify_stream(cli,base,frame,target.stat().st_size,capsules.file_sha(target),fixture/'decode.log')
 checks.append({'name':'actual-pinned-CLI-stream-target-larger-than-base','accepted':True})
 refused('stream-wrong-SHA',lambda:capsules.verify_stream(cli,base,frame,target.stat().st_size,'0'*64,fixture/'wrong-hash.log'),'roundtrip differs')
 refused('stream-overrun',lambda:capsules.verify_stream(cli,base,frame,target.stat().st_size-1,capsules.file_sha(target),fixture/'overrun.log'),'byte bound')
 assert m.BASE_SHA256=='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'and m.BASE_BYTES==374865217
 assert m.EXPECTED_EVIDENCE=={}
 args=sys.argv[:];sys.argv=['reconstruct.py','NONEXISTENT-base.apk','NONEXISTENT-output','NONEXISTENT-signer']
 try:refused('unfrozen-main',m.main,'pins are not frozen')
 finally:sys.argv=args
 refused('invalid-profile-allowlist',lambda:m.validate_apk('NONEXISTENT','NONEXISTENT',{'profiles':{'compat':{'modifiedEntries':{},'addedEntries':{}}}},'compat'),'allowlist')
 # An explicit in-memory QA descriptor tests the new component/static contract,
 # not the truth of any final real-world qualification.
 names=['matte-component-independent-qualification.json','prelit-component-independent-qualification.json','car-component-independent-qualification.json','secondary-specular-component-independent-qualification.json','graphics-integration-independent-qualification.json','scene244-abi-independent-qualification.json','apk244-static-independent-qualification.json','material-activation-independent-qualification.json']
 blobs={n:('synthetic-'+n).encode()for n in names};m.EXPECTED_EVIDENCE={n:sha(b)for n,b in blobs.items()}
 q={'schema':'rrp-render244-qa-v1','status':'passed','baseAPK_SHA256':m.BASE_SHA256,'profileAPKSHA256':{'full':'a'*64,'compat':'b'*64},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'nativeLibrarySHA256':{},'appInstallationVerified':False,'qualificationScope':'component/static only','limits':['No installation verified.'],'validations':[{'name':n,'passed':True,'reportSHA256':sha(blobs[n]),'scope':'synthetic descriptor','limits':['not real qualification'],'sourceBinding':{'source':'x'},'artifactBinding':{'artifact':'y'}}for n in names]}
 qa=copy.deepcopy(q)
 class MemoryPath:
  def __init__(self,name=''):self.name=name
  def __truediv__(self,name):return MemoryPath(name)
  def read_bytes(self):return json.dumps(qa,sort_keys=True).encode()if self.name=='qa.json'else blobs[self.name]
 m.HERE=MemoryPath();m.read=lambda p:copy.deepcopy(qa);m.sha=lambda p:sha(p.read_bytes())
 model={'profiles':{'full':{'sha256':'a'*64},'compat':{'sha256':'b'*64}},'payloads':{n:{}for n in names}}
 def verify():
  m.EXPECTED_QA_SHA256=sha(MemoryPath('qa.json').read_bytes());m.validate_qa(model,{})
 verify();checks.append({'name':'component-static-qa-without-install-claims','accepted':True})
 for name,change,reason in [
  ('unverified-install-claim',lambda v:v.update(appInstallationVerified=True),'scope differs'),
  ('false-app-update-claim',lambda v:v.update(appUpdate={'passed':True}),'cannot claim'),
  ('missing-seal',lambda v:v['validations'].pop(),'count differs'),
  ('foreign-native-binding',lambda v:v.update(nativeLibrarySHA256={'foreign':'c'*64}),'artifact binding'),
  ('empty-scope',lambda v:v.update(qualificationScope=''),'scope differs'),
  ('wrong-base',lambda v:v.update(baseAPK_SHA256='0'*64),'identity/scope'),
 ]:
  qa=copy.deepcopy(q);change(qa);refused(name,verify,reason)
 result={'schema':'rrp-render244-template-checks-v1','pythonSyntaxFiles':4,'checks':checks,'sourceSHA256':{n:sha((P/n).read_bytes())for n in ('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')},'testSourceSHA256':sha(Path(__file__).read_bytes()),'passed':True,'limits':['Inactive templates and synthetic in-memory descriptors only. No signed244 APK recovery, source encryption, device installation, Git write or publication was performed.']}
 (P/'template-checks.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'checks':len(checks),'passed':True,'reportSHA256':sha((P/'template-checks.json').read_bytes())}))
if __name__=='__main__':main()
