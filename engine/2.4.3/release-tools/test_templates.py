"""Finite read-only/template negatives; no APK copies, signing, network or publish."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT.parents[1]/'work/unified-launch-20261206/toolchain/python'))
spec=importlib.util.spec_from_file_location('rrp243_validator',P/'reconstruct_release.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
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
 assert m.BASE_SHA256=='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'and m.BASE_BYTES==374783213
 assert m.EXPECTED_EVIDENCE=={}
 args=sys.argv[:];sys.argv=['reconstruct.py','NONEXISTENT-base.apk','NONEXISTENT-output','NONEXISTENT-signer']
 try:refused('unfrozen-main',m.main,'pins are not frozen')
 finally:sys.argv=args
 refused('invalid-profile-allowlist',lambda:m.validate_apk('NONEXISTENT','NONEXISTENT',{'profiles':{'compat':{'modifiedEntries':{},'addedEntries':{}}}},'compat'),'allowlist')
 # An explicit in-memory QA descriptor tests the new component/static contract,
 # not the truth of any final real-world qualification.
 names=['sampler-component-independent-qualification.json','sampler-bridge-independent-qualification.json','gradient-version-independent-qualification.json','apk243-static-independent-qualification.json']
 blobs={n:('synthetic-'+n).encode()for n in names};m.EXPECTED_EVIDENCE={n:sha(b)for n,b in blobs.items()}
 q={'schema':'rrp-render243-qa-v1','status':'passed','baseAPK_SHA256':m.BASE_SHA256,'profileAPKSHA256':{'full':'a'*64,'compat':'b'*64},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'nativeLibrarySHA256':{},'appInstallationVerified':False,'qualificationScope':'component/static only','limits':['No installation verified.'],'validations':[{'name':n,'passed':True,'reportSHA256':sha(blobs[n]),'scope':'synthetic descriptor','limits':['not real qualification'],'sourceBinding':{'source':'x'},'artifactBinding':{'artifact':'y'}}for n in names]}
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
 result={'schema':'rrp-render243-template-checks-v1','pythonSyntaxFiles':4,'checks':checks,'sourceSHA256':{n:sha((P/n).read_bytes())for n in ('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')},'testSourceSHA256':sha(Path(__file__).read_bytes()),'passed':True,'limits':['Inactive templates and synthetic in-memory descriptors only. No signed243 APK recovery, source encryption, device installation, Git write or publication was performed.']}
 (P/'template-checks.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'checks':len(checks),'passed':True,'reportSHA256':sha((P/'template-checks.json').read_bytes())}))
if __name__=='__main__':main()
