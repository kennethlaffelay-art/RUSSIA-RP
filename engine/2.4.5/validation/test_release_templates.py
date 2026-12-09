"""Bounded inactive245 contract tests; no APK build/sign/release/large copies."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json,subprocess,sys,tempfile,types,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;W=ROOT.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 buildergen=load('perf_builder_generator',ROOT/'prepare_builder.py');toolsgen=load('perf_tools_generator',ROOT/'prepare_release_tools.py');builder=load('perf_packaging',ROOT/'build_apk.py');validator=load('perf_validator',ROOT/'release-tools/reconstruct_release.py');capsule=load('perf_capsules',ROOT/'release-tools/create_capsules.py');checks=[]
 def ok(name,value):assert value,name;checks.append({'name':name,'passed':True})
 def rejects(name,fn):
  try:fn()
  except(ValueError,AssertionError,KeyError):checks.append({'name':name,'passed':True});return
  raise AssertionError('Expected refusal: '+name)
 ok('builder deterministic derivation',buildergen.derive()==(ROOT/'build_apk.py').read_text('utf8'))
 for name in toolsgen.PINS:ok('helper deterministic derivation '+name,toolsgen.derive(name)==(ROOT/'release-tools'/name).read_text('utf8'))
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.4.apk')as z:raw=z.read('AndroidManifest.xml')
 for name in('2.4.5','2.4.5-compat'):
  manifest=builder.manifest(raw,name);m=builder.Manifest(manifest);attrs={a['name']:a['value']for _,e in m.events()if e['tag']=='manifest'for a in e['attributes']};ok('actual AXML '+name,attrs['versionCode']==99 and attrs['versionName']==name and attrs['package']=='com.russiarp.client')
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:wrong=z.read('AndroidManifest.xml')
 rejects('AXML rejects old243 baseline',lambda:builder.manifest(wrong,'2.4.5'))
 # Actual builder-generated feature dict -> actual validator policy predicates.
 # Nothing is reimplemented as an independently guessed feature assignment.
 tree=ast.parse((ROOT/'build_apk.py').read_text('utf8'));mainfn=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='main');feature_node=next(x.value for x in mainfn.body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='feature'for t in x.targets));feature_code=compile(ast.Expression(feature_node),'actual-builder-feature','eval')
 vtree=ast.parse((ROOT/'release-tools/reconstruct_release.py').read_text('utf8'));vfn=next(x for x in vtree.body if isinstance(x,ast.FunctionDef)and x.name=='validate_apk');preds=[]
 for node in ast.walk(vfn):
  if isinstance(node,ast.Call)and isinstance(node.func,ast.Name)and node.func.id=='require'and len(node.args)>1 and isinstance(node.args[1],ast.Constant)and any(s in str(node.args[1].value)for s in('feature identity/scope','inherited244 graphics','selector optimization','family-qualification counts')):preds.append(compile(ast.Expression(node.args[0]),'actual-validator-feature','eval'))
 ok('four actual feature policy predicates selected',len(preds)==4)
 native,reports,sources=builder.native_inputs();ok('actual frozen56 native inputs accepted',len(sources)==56 and set(native)=={'lib/armeabi-v7a/librrpshadows.so','lib/arm64-v8a/librrpshadows.so'})
 features={}
 def policy(f,p):
  for pred in preds:
   if not eval(pred,{'feature':f,'profile':p,'BASE_SHA256':builder.BASE_SHA}):raise ValueError('feature policy')
 for p in('full','compat'):
  feature=eval(feature_code,{'args':types.SimpleNamespace(profile=p),'version':'2.4.5'+('-compat'if p=='compat'else''),'BASE_SHA':builder.BASE_SHA,'reports':reports if p=='full'else{},'sources':sources if p=='full'else{}});features[p]=feature;policy(feature,p);ok('actual builder feature validates '+p,feature['selectorOptimizationEnabled']==(p=='full')and all(feature[k]is True for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled')))
 for name,p,key,value in [('compat incorrectly drops244matte','compat','newMattePerFragmentEnabled',False),('compat enables newselector','compat','selectorOptimizationEnabled',True),('full disables newselector','full','selectorOptimizationEnabled',False),('sampler missing','full','nativeSamplerAdapterPresent',False),('wrong versionCode','full','versionCode',98),('wrong profile','full','profile','compat')]:
  f=copy.deepcopy(features[p]);f[key]=value;rejects(name,lambda f=f,p=p:policy(f,p))
 with tempfile.TemporaryDirectory(prefix='release-policy-',dir=OUT)as temp:
  folder=Path(temp).resolve();assert folder.is_relative_to(OUT.resolve())and folder.parent==OUT.resolve()
  validator.HERE=folder;expected={};rows=[];payload={}
  for name in sorted(toolsgen.EVIDENCE):
   body=(json.dumps({'syntheticTestFixture':True,'name':name})+'\n').encode();(folder/name).write_bytes(body);h=sha(body);expected[name]=h;payload[name]={'bytes':len(body),'sha256':h};rows.append({'name':name,'passed':True,'reportSHA256':h,'scope':'synthetic policy test only','limits':['Not a real qualification'],'sourceBinding':{'fixture':'a'*64},'artifactBinding':{'fixture':'b'*64}})
  validator.EXPECTED_EVIDENCE=expected;profiles={'full':{'sha256':'a'*64},'compat':{'sha256':'b'*64}};m={'profiles':profiles,'payloads':payload};nmap={n:{'sha256':sha(b)}for n,b in native.items()};q={'schema':'rrp-render245-qa-v1','status':'passed','baseAPK_SHA256':builder.BASE_SHA,'profileAPKSHA256':{k:v['sha256']for k,v in profiles.items()},'nativeLibrarySHA256':{n:r['sha256']for n,r in nmap.items()},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'appInstallationVerified':False,'qualificationScope':'SYNTHETIC_POLICY_TEST_ONLY','limits':['Not production evidence'],'validations':rows}
  def checkqa(value):
   body=(json.dumps(value)+'\n').encode();(folder/'qa.json').write_bytes(body);validator.EXPECTED_QA_SHA256=sha(body);validator.validate_qa(m,nmap)
  checkqa(q);ok('actual validate_qa exact five synthetic descriptors',len(expected)==5)
  variants=[]
  for name,key,value in [('QA wrong schema','schema','rrp-render244-qa-v1'),('QA wrong base','baseAPK_SHA256','0'*64),('QA status pending','status','pending'),('QA claims client install','appInstallationVerified',True)]:
   bad=copy.deepcopy(q);bad[key]=value;variants.append((name,bad))
  bad=copy.deepcopy(q);bad['validations']=bad['validations'][:-1];variants.append(('QA missing one seal',bad))
  bad=copy.deepcopy(q);bad['validations'].append(copy.deepcopy(bad['validations'][0]));variants.append(('QA duplicate sixth seal',bad))
  bad=copy.deepcopy(q);bad['validations'][0]['sourceBinding']={};variants.append(('QA empty source binding',bad))
  bad=copy.deepcopy(q);bad['validations'][0]['passed']=False;variants.append(('QA failed component',bad))
  bad=copy.deepcopy(q);bad['nativeLibrarySHA256']={};variants.append(('QA missing native binding',bad))
  bad=copy.deepcopy(q);bad['appUpdate']={'passed':True};variants.append(('QA invented appUpdate pass',bad))
  for name,bad in variants:rejects(name,lambda bad=bad:checkqa(bad))
  original_expected=dict(validator.EXPECTED_EVIDENCE);first=sorted(original_expected)[0];validator.EXPECTED_EVIDENCE={('wrong-independent-qualification.json'if k==first else k):v for k,v in original_expected.items()};bad=copy.deepcopy(q);bad['validations'][0]['name']='wrong-independent-qualification.json';rejects('QA five wrong frozen seal names refused',lambda:checkqa(bad));validator.EXPECTED_EVIDENCE=original_expected
  cli=W/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe';ok('compressor official pinned local hash',capsule.file_sha(cli)=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111')
  base=folder/'tiny-base.bin';target=folder/'tiny-target.bin';frame=folder/'tiny.zst';base.write_bytes(bytes(range(256))*16);body=base.read_bytes()+bytes((i*37+11)&255 for i in range(32768));target.write_bytes(body)
  p=subprocess.run([str(cli),'--patch-from='+str(base),'-9','-T1','--long=29',str(target),'-o',str(frame)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));assert p.returncode==0
  capsule.verify_stream(cli,base,frame,len(body),sha(body),folder/'decode.log');ok('actual bounded CLI target larger than base roundtrip',len(body)>base.stat().st_size)
  rejects('actual streaming wrong target digest',lambda:capsule.verify_stream(cli,base,frame,len(body),'0'*64,folder/'wronghash.log'))
  rejects('actual streaming decoded-byte overrun',lambda:capsule.verify_stream(cli,base,frame,len(body)-1,sha(body),folder/'overrun.log'))
 result={'schema':'rrp-render245-template-tests-v1','status':'passed-inactive-contract-tests','checks':checks,'checkCount':len(checks),'nativeBuildReportSHA256':sha((ROOT/'build/scene-build-report.json').read_bytes()),'sourceBinding':[pin(p)for p in[ROOT/'prepare_builder.py',ROOT/'build_apk.py',ROOT/'prepare_release_tools.py',*[ROOT/'release-tools'/n for n in toolsgen.PINS],Path(__file__)]],'APKBuildPerformed':False,'APKSignPerformed':False,'releasePublished':False,'actualGame':False,'appInstallationVerified':False,'limits':['AXML tests read only manifest entries in existing signed bases; no signed APK is changed or materialized.','QA descriptor files are synthetic temporary test data, not real qualification seals or final aggregate. Final helper pins remain PENDING until root supplies reviewed APK/QA/source bindings.','CLI tests use only4096-byte base/36864-byte target and streaming output; actual large signed capsules are a later root step.']}
 out=OUT/'release-template-tests.json';out.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'status':result['status'],'checks':len(checks),'sha256':sha(out.read_bytes())}))
if __name__=='__main__':main()
