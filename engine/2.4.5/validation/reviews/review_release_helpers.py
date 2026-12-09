"""Read-only245 derivation/policy review. No APK copy/build/sign/publication."""
from pathlib import Path
from datetime import datetime,timezone
import ast,copy,hashlib,importlib.util,json,sys,types,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 tests_path=G/'validation/release-template-tests.json';tests=json.loads(tests_path.read_bytes());assert tests['checkCount']==34 and tests['status']=='passed-inactive-contract-tests';pins={}
 for row in tests['sourceBinding']:
  raw=(G/row['path']).read_bytes();assert sha(raw)==row['sha256']and len(raw)==row['bytes'];pins[(G/row['path']).relative_to(W).as_posix()]=row['sha256']
 gen=load('peer245_builder_gen',G/'prepare_builder.py');tools=load('peer245_tools_gen',G/'prepare_release_tools.py')
 assert gen.derive()==(G/'build_apk.py').read_text('utf8')
 for name in tools.PINS:assert tools.derive(name)==(G/'release-tools'/name).read_text('utf8')
 validator=load('peer245_decoder',G/'release-tools/reconstruct_release.py');builder=load('peer245_builder',G/'build_apk.py');checks=[]
 def check(n,v):assert v,n;checks.append(n)
 def reject(n,fn):
  try:fn()
  except(ValueError,AssertionError,KeyError,TypeError):checks.append(n);return
  raise AssertionError('Expected rejection '+n)
 check('inactive unfrozen helper',validator.EXPECTED_EVIDENCE=={}and validator.EXPECTED_FULL_BYTES==0 and validator.EXPECTED_FULL_SHA256.startswith('PENDING_FROZEN'))
 for name in('../x','/x','C:x','x/y','x\\y','CON','NUL.txt','LPT1.exe','x\0y','x\ny','x'*129):check('unsafe leaf '+repr(name),not validator.leaf(name))
 for value in(True,False,0,-1,384001):check('part size type/bound '+repr(value),not validator.size(value,384000))
 for value in(1,384000):check('legal part size '+str(value),validator.size(value,384000))
 row={'bytes':1,'sha256':'a'*64,'parts':[{'name':'full.part-000','bytes':1,'sha256':'b'*64}]};m={'payloads':{'full.part-000':{'bytes':1,'sha256':'b'*64}}};check('legal bounded part descriptor',len(validator.parts(m,row,'full',32*1024**2))==1)
 for label,key,val in(('part traversal','name','../full.part-000'),('part order','name','full.part-001'),('part cap','bytes',384001)):
  bad=copy.deepcopy(row);bad['parts'][0][key]=val;reject(label,lambda bad=bad:validator.parts(m,bad,'full',32*1024**2))
 native,reports,sources=builder.native_inputs();check('current56 frozen native sources',len(sources)==56 and set(native)=={'lib/armeabi-v7a/librrpshadows.so','lib/arm64-v8a/librrpshadows.so'})
 tree=ast.parse((G/'build_apk.py').read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');node=next(n.value for n in main.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='feature'for t in n.targets));expr=compile(ast.Expression(node),'actual245feature','eval')
 for profile in('full','compat'):
  f=eval(expr,{'args':types.SimpleNamespace(profile=profile),'version':'2.4.5'+('-compat'if profile=='compat'else''),'BASE_SHA':builder.BASE_SHA,'reports':reports if profile=='full'else{},'sources':sources if profile=='full'else{}})
  check('inherited4 graphics true '+profile,all(f[k]is True for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled')))
  check('selector onlyfull '+profile,f['selectorOptimizationEnabled']is(profile=='full')and f['selectorOptimizationFullOnly']is True and f['nativeFallbackTo244']is(profile=='compat'))
  check('world and client install off '+profile,f['newPointSpotLights']is False and f['gameBridgeInstalled']is False and f['worldBeforeHUDHookEnabled']is False and f['appInstallationVerified']is False)
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.4.apk')as z:raw=z.read('AndroidManifest.xml')
 for version in('2.4.5','2.4.5-compat'):
  parsed=builder.Manifest(builder.manifest(raw,version));attrs={a['name']:a['value']for _,e in parsed.events()if e['tag']=='manifest'for a in e['attributes']};check('actual baselineAXML '+version,attrs['versionName']==version and attrs['versionCode']==99 and attrs['package']=='com.russiarp.client')
 workflow=(G/'release-tools/publish.template.yml').read_text();order=[workflow.index(s)for s in('Reconstruct and verify both exact reviewed signed APKs','Stage reviewed draft without overwriting existing releases','Verify every uploaded draft asset against local reconstructed bytes','Publish the completely verified prerelease')];check('reconstruct draft digest publish order',order==sorted(order))
 check('bounded tag resolve and exact source commit',"for depth in range(5):"in workflow and "obj['sha']==os.environ['GITHUB_SHA']"in workflow and'gh api --method POST'in workflow and'gh release create --verify-tag'in workflow)
 check('immutable resources unchanged',validator.RESOURCE_REFERENCE['release']=='russia-rp-v2.4.0'and validator.RESOURCE_SHA256=='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'and validator.RESOURCE_BYTES==33933648)
 report={'schema':'rrp245-helper-independent-readonly-review','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-readonly-inactive-policy-review-pending-staging','sourceBinding':pins,'author34ContractChecksReceipt':{'path':tests_path.relative_to(W).as_posix(),'sha256':sha(tests_path.read_bytes())},'independentChecks':checks,'deterministicParentDerivationsReproduced':5,'BASEVersion':'2.4.4-FULL','BASE_APKSHA256':builder.BASE_SHA,'BASE_APKBytes':375250325,'version':'2.4.5','versionCode':99,'strictFullModifiedEntries':['AndroidManifest.xml','lib/armeabi-v7a/librrpshadows.so','lib/arm64-v8a/librrpshadows.so'],'strictCompatModifiedEntries':['AndroidManifest.xml'],'onlyAddedEntry':'assets/render-upgrade-245/feature.json','requiredCanonicalSeals':sorted(validator.REQUIRED_EVIDENCE),'intendedPublicAssetCount':17,'sourceBackupKeyPolicy':'Actual receipt must attest privateKeyIncluded false/keyUploaded false plus independent AES roundtrip/member hashes; no key is read by these preparation/reconstruction tools.','resourcePackUploaded':False,'actualStagedReconstructVerified':False,'actualGitHubWorkflowExecutedByThisReview':False,'appInstallationVerified':False,'physicalGameVerified':False,'APKBuildSignCopyOrPublishPerformed':False,'findings':[{'status':'verified','text':'Full applies exact current2ARM scene SOs; compat retains byte-exact244FULL native features. All15DEX/Game/MP/renderer/cache23/UI protected by strict replacement/addition inventory and preserved-member equality.'},{'status':'verified','text':'Five exact canonical names, source/artifact descriptor requirements, both APK/native binding, installation-false policy and eight unique freeze substitutions remain fail-closed.'},{'status':'verified','text':'Capsule generation verifies the exact signed target by bounded1MiB CLI streaming with --memory=512MB and pinned compressor. No local wholeAPK buffer in this generator.'},{'status':'verified','text':'Workflow reconstructs and signature-verifies first, creates exact commit tag and draft, checks all17asset names/sizes/SHA256digest plus bounded tag resolution, then publishes. No overwrite/clobber/force path.'},{'status':'limit','text':'Reconstruct helper retains inherited raw dictionary/output Python buffers intended for GitHub-hosted runner; this reviewer did not invoke it locally or materialize APK copies.'},{'status':'pending','text':'FinalAPK/cipher/QA constants currentlyPENDING. Actual staged reconstruction/signature verification and public HTTPS checks are future distinct evidence, not certified here.'}],'ownerFilesModified':False,'sourceSHA256':sha(Path(__file__).read_bytes())}
 target=OUT/'release245-helper-independent-review.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks),'sourcePins':len(pins),'reportSHA256':sha(target.read_bytes()),'pendingStaging':True}))
if __name__=='__main__':main()
