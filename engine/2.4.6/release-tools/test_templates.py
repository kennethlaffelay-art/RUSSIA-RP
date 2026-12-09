"""Inactive-tool contract tests; no capsule creation, QA assembly or publication."""
from pathlib import Path
from datetime import datetime,timezone
import ast,copy,hashlib,importlib.util,json,re,sys,textwrap,zipfile
R=Path(__file__).resolve().parent;ROOT=R.parent;W=ROOT.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,p):s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 checks=[]
 def check(ok,name):
  if not ok:raise AssertionError(name)
  checks.append({'name':name,'passed':True})
 def rejects(fn,name):
  try:fn()
  except(ValueError,AssertionError,KeyError):check(True,name)
  else:raise AssertionError('Didnotreject: '+name)
 generator=load('rrp246_test_deriver',ROOT/'prepare_release_tools.py')
 for name in generator.PINS:check(generator.derive(name)==(R/name).read_bytes(),'Exactdeterministichelperderivation '+name)
 decoder=load('rrp246_test_decoder',R/'reconstruct_release.py');check(decoder.BASE_SHA256=='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'and decoder.BASE_BYTES==375270889,'ExactFULL245base descriptor')
 check(decoder.MAX_FRAME_BYTES==32*1024**2 and decoder.MAX_SOURCE_BYTES==512*1024**2 and decoder.MAX_PART_BYTES==384000,'Decoderframe/source/partboundsunchanged')
 check(decoder.REQUIRED_EVIDENCE==frozenset(generator.EVIDENCE)and len(decoder.REQUIRED_EVIDENCE)==5,'Exactly5canonical246seals')
 originalArgv=sys.argv[:];sys.argv=['reconstruct.py','missing-base.apk',str(R/'must-not-create-unfrozen-output'),'missing-signer.jar']
 try:rejects(decoder.main,'Actualunfrozenmainrefusesbeforemetadata/reassembly')
 finally:sys.argv=originalArgv
 check(not(R/'must-not-create-unfrozen-output').exists(),'Unfrozenmaincreatednooutput')
 tree=ast.parse((R/'reconstruct_release.py').read_bytes());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='validate_apk');predicates=[n.args[0]for n in ast.walk(fn)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='require'and n.args and any(isinstance(v,ast.Name)and v.id=='feature'for v in ast.walk(n.args[0]))];check(len(predicates)==7,'SevenactualfeaturepolicyASTpredicates selected')
 def feature_valid(feature,profile):
  env={'__builtins__':{'all':all},'feature':feature,'profile':profile,'BASE_SHA256':decoder.BASE_SHA256}
  return all(eval(compile(ast.Expression(p),'actualreconstructfeaturepredicate','eval'),env,env)for p in predicates)
 actual={};apkResults={}
 for profile,leaf in(('full','RUSSIA-RP-2.4.6.apk'),('compat','RUSSIA-RP-2.4.6-compat.apk')):
  path=W/'outputs'/leaf
  with zipfile.ZipFile(path)as z:actual[profile]=json.loads(z.read('assets/render-upgrade-246/feature.json'))
  check(feature_valid(actual[profile],profile),'Actualpackaged'+profile+'featurepassesall7predicates')
  report=json.loads((ROOT/'build/game'/('246-'+profile+'-build-report.json')).read_bytes());apkResults[profile]=decoder.validate_apk(W/'outputs/RUSSIA-RP-2.4.5.apk',path,{'profiles':{profile:report}},profile);check(apkResults[profile]['all15DEXPreserved']and apkResults[profile]['allCachePreserved'],'Actualdecoderfullpayloadvalidation '+profile)
 for profile,key,value in(('compat','newMattePerFragmentEnabled',False),('compat','selectorOptimizationEnabled',False),('compat','skinCombinedNormalCorrectionEnabled',True),('full','skinCombinedNormalCorrectionEnabled',False),('compat','increasedSkinVertexArithmetic',True),('full','nativeFallbackTo245',True),('compat','nativeFallbackTo245',False),('full','newPointSpotLights',True),('full','worldBeforeHUDHookEnabled',True),('full','skinCorrectionScope','arbitrary-weightremesh'),('full','versionCode',99),('full','physicalARMGameVerified',True)):
  f=copy.deepcopy(actual[profile]);f[key]=value;check(not feature_valid(f,profile),'Policyrejects '+profile+' '+key+'='+repr(value))
 check(not decoder.leaf('../evil')and not decoder.leaf('CON')and not decoder.leaf('/root')and decoder.leaf('skin-normal-independent-qualification.json'),'Actualleafnameguards')
 check(not decoder.size(True,2)and not decoder.size(0,2)and decoder.size(2,2),'Actualsizebool/zero/maxbounds')
 good={'bytes':2,'sha256':'a'*64,'parts':[{'name':'full.part-000','bytes':1,'sha256':'b'*64},{'name':'full.part-001','bytes':1,'sha256':'c'*64}]};m={'payloads':{p['name']:{'bytes':p['bytes'],'sha256':p['sha256']}for p in good['parts']}}
 check(decoder.parts(m,good,'full',32)==good['parts'],'Actualboundedpartdescriptor accepted')
 bad=copy.deepcopy(good);bad['parts'].reverse();rejects(lambda:decoder.parts(m,bad,'full',32),'Outoforderpartsrejected')
 bad=copy.deepcopy(good);bad['bytes']=3;rejects(lambda:decoder.parts(m,bad,'full',32),'Parttotalmismatchrejected')
 bad=copy.deepcopy(good);bad['parts'][0]['name']='../full.part-000';rejects(lambda:decoder.parts(m,bad,'full',32),'Unsafe partname rejected')
 # SyntheticQAfixtures exercisevalidator only, never rootqa.json orcanonicalseals.
 fixture=R/'test-fixtures';fixture.mkdir(exist_ok=True);decoder.HERE=fixture
 native={n:{'sha256':s}for n,s in {'lib/armeabi-v7a/librrpshadows.so':actual['full']['nativeModuleReports']['scene']['artifacts']['armeabi-v7a']['sha256'],'lib/arm64-v8a/librrpshadows.so':actual['full']['nativeModuleReports']['scene']['artifacts']['arm64-v8a']['sha256']}.items()}
 profiles={p:{'sha256':json.loads((ROOT/'build/game'/('246-'+p+'-build-report.json')).read_bytes())['apkSHA256']}for p in('full','compat')};expected={};payloads={};rows=[]
 for name in sorted(generator.EVIDENCE):
  b=(json.dumps({'syntheticTemplateFixture':name})+'\n').encode();(fixture/name).write_bytes(b);expected[name]=sha(b);payloads[name]={'bytes':len(b),'sha256':sha(b)};rows.append({'name':name,'passed':True,'reportSHA256':sha(b),'scope':'Syntheticvalidatorfixtureonly','limits':['Notarealqualificationseal'],'sourceBinding':{'fixture':'d'*64},'artifactBinding':{'fixture':{'sha256':'e'*64}}})
 decoder.EXPECTED_EVIDENCE=expected
 q={'schema':'rrp-render246-qa-v1','status':'passed','baseAPK_SHA256':decoder.BASE_SHA256,'profileAPKSHA256':{p:r['sha256']for p,r in profiles.items()},'physicalARMGameVerified':False,'gameBridgeInstalled':False,'nativeLibrarySHA256':{n:r['sha256']for n,r in native.items()},'validations':rows,'appInstallationVerified':False,'qualificationScope':'Synthetictemplatefixture','limits':['NotactualQAassembly']};metadata={'profiles':profiles,'payloads':payloads}
 def qa_trial(value):
  b=(json.dumps(value)+'\n').encode();(fixture/'qa.json').write_bytes(b);decoder.EXPECTED_QA_SHA256=sha(b);decoder.validate_qa(metadata,native)
 qa_trial(q);check(True,'ActualQAvalidatoraccepts canonical5fixtures')
 for field,value,label in(('appInstallationVerified',True,'unverifiedinstallationclaim'),('physicalARMGameVerified',True,'physicalGameclaim'),('appUpdate',{'passed':True},'unverifiedappupdateclaim'),('baseAPK_SHA256','0'*64,'wrongbaseline')):
  bad=copy.deepcopy(q);bad[field]=value;rejects(lambda b=bad:qa_trial(b),'QA rejects '+label)
 bad=copy.deepcopy(q);bad['validations']=bad['validations'][:-1];rejects(lambda:qa_trial(bad),'QA missingrequiredseal rejected')
 bad=copy.deepcopy(q);bad['validations'][-1]=copy.deepcopy(bad['validations'][0]);rejects(lambda:qa_trial(bad),'QA duplicatedseal rejected')
 bad=copy.deepcopy(q);bad['validations'][0]['sourceBinding']={};rejects(lambda:qa_trial(bad),'QA emptysourcebinding rejected')
 bad=copy.deepcopy(q);bad['nativeLibrarySHA256']={};rejects(lambda:qa_trial(bad),'QA wrongnativebinding rejected')
 originalExpected=decoder.EXPECTED_EVIDENCE;decoder.EXPECTED_EVIDENCE={**expected};decoder.EXPECTED_EVIDENCE.pop(next(iter(expected)));rejects(lambda:qa_trial(q),'QA expectedfingerprintsetmustbeexact5');decoder.EXPECTED_EVIDENCE=originalExpected
 workflow=(R/'publish.template.yml').read_text('utf8');check(workflow.count('codex/engine-night-20261210')==2,'Workflowbranchandconditional exact')
 check('release/2.4.6/**'in workflow and 'russia-rp-v2.4.5 --repo'in workflow and 'russia-rp-v2.4.6'in workflow and '375270889'in workflow and decoder.BASE_SHA256 in workflow,'Workflowbase/targetbyteshash/tagpaths exact')
 check('--clobber'not in workflow and '--force'not in workflow and '--draft --prerelease --latest=false'in workflow and 'if e.code!=404:raise'in workflow and "obj['sha']==os.environ['GITHUB_SHA']"in workflow,'Workflowrefuseoverwrite+draftdigest+HEADtaggates retained')
 blocks=re.findall(r"python - <<'PY'\n(.*?)\n\s*PY",workflow,re.S);check(len(blocks)==3,'ThreeworkflowPythonblocks found')
 for i,b in enumerate(blocks):ast.parse(textwrap.dedent(b));check(True,'WorkflowembeddedPythonAST '+str(i))
 check(2+4+6+len(generator.EVIDENCE)==17,'Exactly17plannedpublicassets')
 capsule=(R/'create_capsules.py').read_text('utf8');check("'-9','-T1','--long=29'"in capsule and '--memory=512MB'in capsule and "'decoderLimitKiB':524288"in capsule and 'frame_bytes<=32*1024**2'in capsule,'Capsulecompression/window/framepolicy exact')
 check(not(R/'capsules').exists()and not(R/'publication').exists()and not(ROOT/'qa.json').exists(),'Testscreatednocapsules/publicstaging/rootQA')
 output={'schema':'rrp-render246-template-tests-v1','status':'passed-inactive-contract-tests','createdUTC':datetime.now(timezone.utc).isoformat(),'checks':checks,'sourceSHA256':sha(Path(__file__).read_bytes()),'tools':{n:sha((R/n).read_bytes())for n in generator.PINS},'derivationReportSHA256':sha((R/'derivation-report.json').read_bytes()),'actualAPKValidation':apkResults,'syntheticQAValidatorFixtures':True,'rootQACreated':False,'capsulesCreated':False,'stagingCreated':False,'publicationPerformed':False,'SigningOrPrivateKeyRead':False,'limits':['Actualprepareddecoderpayloadpolicy and featurepredicates runagainstexisting246APKs; no reconstructedcopy/signing/install occurs.','QAvalidatorcasesareexplicitlysyntheticfixtures, notcanonicalqualificationsealsorrootQAassembly.','GitHubworkflow is syntax/policychecked but not triggered or published bythese tests.']};p=ROOT/'validation/release-template-tests.json';assert not p.exists();p.write_text(json.dumps(output,indent=2)+'\n');print(json.dumps({'checks':len(checks),'reportSHA256':sha(p.read_bytes()),'capsulesOrPublicationCreated':False}))
if __name__=='__main__':main()
