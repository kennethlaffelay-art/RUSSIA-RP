"""RO review: execute only AST-selected pure builder functions, never main/sign."""
from pathlib import Path
from datetime import datetime,timezone
import ast,copy,hashlib,importlib.util,json,pathlib,struct,types,zipfile
R=Path(__file__).resolve().parent;W=R.parents[3];S=W/'work/engine-skin-20261210';P=W/'work/engine-perf-20261209'
CURRENT_SHA='37a7fda856c75800e0ff8d3eb40ee33f2c935d9b5cb5320650c9d346663cdfde'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 checks=[]
 def check(v,n):
  if not v:raise AssertionError(n)
  checks.append(n)
 builder=S/'build_apk.py';raw=builder.read_bytes();check(sha(raw)==CURRENT_SHA,'Exact corrected246builder bytes')
 parent=P/'build_apk.py';old=parent.read_bytes();check(sha(old)=='0fdfccbcf62feb0959394d559be50f8b67d54586c74d09bbecab91c59be231c1','Exact reviewed245parent bytes')
 provenance=S/'provenance/apk-builder-derivation.json';d=json.loads(provenance.read_bytes());text=old.decode()
 check(len(d['changes'])==15,'Exactly15reviewedboundedsubstitution rules')
 for i,row in enumerate(d['changes']):check(text.count(row['old'])==row['count'],'Boundedderivationrule'+str(i));text=text.replace(row['old'],row['new'])
 check(text.encode()==raw and d['candidateSHA256']==CURRENT_SHA,'Allcandidatebytes explained by15rules')
 pre=raw.replace(b"'increasedSkinVertexArithmetic':args.profile=='full'",b"'increasedSkinVertexArithmetic':True")
 check(sha(pre)=='872f299fd70bd7c5bee53a7b14efd8746f634d8843a560d7924db7861f959911','Earliercompatcostmetadatafinding reconstructed exactly and resolved')
 tree=ast.parse(raw);mainNode=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');defs=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('bh','sha','require','manifest','native_inputs')];check(len(defs)==5,'Only5purebuilderfunctionASTnodes selected; no module/main executed')
 axmlPath=W/'work/unified-launch-20261206/client/backend/axml.py';spec=importlib.util.spec_from_file_location('rrp246_review_axml',axmlPath);axml=importlib.util.module_from_spec(spec);spec.loader.exec_module(axml)
 scope={'pathlib':pathlib,'hashlib':hashlib,'json':json,'struct':struct,'ROOT':S,'WS':W,'Manifest':axml.Manifest,'NO':axml.NO};exec(compile(ast.Module(body=defs,type_ignores=[]),str(builder),'exec'),scope)
 def semantics(data):return [{'tag':e['tag'],'attributes':[(a['namespace'],a['name'],a['type'],a['value'])for a in e['attributes']]}for _,e in axml.Manifest(data).events()]
 def identity(data):return {a['name']:a['value']for _,e in axml.Manifest(data).events()if e['tag']=='manifest'for a in e['attributes']}
 base=W/'outputs/RUSSIA-RP-2.4.5.apk';check(base.stat().st_size==375270889,'Actualfull245baselinebytecount')
 with zipfile.ZipFile(base)as z:manifest=z.read('AndroidManifest.xml');names=set(z.namelist());check(len(names)==len(z.namelist()),'BaselineuniqueZIPnames')
 check(identity(manifest)['package']=='com.russiarp.client'and identity(manifest)['versionName']=='2.4.5'and identity(manifest)['versionCode']==99,'Actualbaselinepackage/version99')
 manifests={}
 for profile,version in(('full','2.4.6'),('compat','2.4.6-compat')):
  result=scope['manifest'](manifest,version);check(identity(result)['versionName']==version and identity(result)['versionCode']==100,'Actual'+profile+'AXMLversion100')
  expected=semantics(manifest)
  for row in expected:
   if row['tag']=='manifest':row['attributes']=[(ns,n,t,version if n=='versionName'else 100 if n=='versionCode'else v)for ns,n,t,v in row['attributes']]
  check(expected==semantics(result),'All'+profile+'manifestcomponents/permissions/SDKmetadata semanticsexact except2versions')
  manifests[profile]={'bytes':len(result),'sha256':sha(result),'package':identity(result)['package'],'versionName':version,'versionCode':100,'eventCount':len(expected),'semanticsPreserved':True}
 for version in('2.4.4','2.4.5-compat'):
  p=W/'outputs'/('RUSSIA-RP-'+version+'.apk')
  with zipfile.ZipFile(p)as z:b=z.read('AndroidManifest.xml')
  try:scope['manifest'](b,'2.4.6')
  except ValueError as e:check(str(e)=='Signed baseline identity differs','Actual'+version+'manifest rejected')
  else:raise AssertionError('Old/compatmanifestaccepted')
 native,reports,sources=scope['native_inputs']();check(set(native)=={'lib/armeabi-v7a/librrpshadows.so','lib/arm64-v8a/librrpshadows.so'},'Actualnativeinputs exactly2productionARMreplacements');check(len(sources)==56,'Actualall56nativeinputs verified bybuilderfunction');check(reports['scene']['reportSHA256']=='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629','Frozen246nativereportSHA')
 check(sources['normal_math/normal_adapter.cpp']=='3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1'and sources['lighting/secondary-next/secondary_profiles.h']=='53421b6870704b10d2012a79cd789ddeecd45bc99dab4e07cf2d76e41b29f5da','ExactV3normaland56fingerprintinputs')
 feature=next(n.value for n in ast.walk(mainNode)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='feature'for t in n.targets));check(not any(isinstance(n,ast.Call)for n in ast.walk(feature)),'ActualfeatureASTcontains nocalls')
 profiles={}
 for profile in('full','compat'):
  env={'args':types.SimpleNamespace(profile=profile),'version':'2.4.6'if profile=='full'else'2.4.6-compat','BASE_SHA':'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','reports':reports if profile=='full'else{},'sources':sources if profile=='full'else{}}
  f=eval(compile(ast.Expression(feature),str(builder),'eval'),{'__builtins__':{}},env)
  check(f['versionCode']==100 and f['cacheGeneration']==23,'Actual'+profile+'featureversion/cachemetadata')
  check(f['skinCombinedNormalCorrectionEnabled']==(profile=='full')and f['increasedSkinVertexArithmetic']==(profile=='full'),'Actual'+profile+'skinfeature+vertexcostscope')
  check(all(f[n]is True for n in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled','selectorOptimizationEnabled')),'Actual'+profile+'all4graphicsandCPUoptimization inherited')
  check(f['nativeFallbackTo245']==(profile=='compat')and f['selectorOptimizationFullOnly']is False,'Actual'+profile+'compat usesFULL245optimization')
  check(f['gameAndMultiplayerBinariesChanged']is False and f['allDEXPreserved']and f['allCachePreserved']and f['worldBeforeHUDHookEnabled']is False and f['newPointSpotLights']is False,'Actual'+profile+'noexpandedruntime/cache/Gameclaim')
  check(f['physicalARMGameVerified']is False and f['appInstallationVerified']is False,'Actual'+profile+'noinstallation/Gameclaim')
  profiles[profile]={k:f[k]for k in('version','versionCode','skinCombinedNormalCorrectionEnabled','increasedSkinVertexArithmetic','nativeFallbackTo245','selectorOptimizationEnabled','selectorOptimizationFullOnly','newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled','cacheGeneration','appInstallationVerified','physicalARMGameVerified')}
 source=raw.decode();check("else:native,reports,sources={},{},{}"in source,'Actualcompatbranch supplieszero native replacements');check("require(args.overlay_plan is None"in source,'ActualCLIoverlayplanrejected');check("after==before|set(additions)"in source and "old.read(n)==b"in source,'Actualpostbuildinventory/preservation checks retained');check("Never replace an existing release artifact"in source,'Existingoutputoverwriteguard retained');check("'classes\\d*\\.dex'"in source,'DEXpreservationcheck retained')
 check(sha(builder.read_bytes())==CURRENT_SHA and sha((S/'build/scene-build-report.json').read_bytes())=='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629','Reviewedbuilderandnativeinputs unchanged atcompletion')
 report={'schema':'rrp246-apk-builder-independent-RO-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'checks':checks,'builderSHA256':CURRENT_SHA,'parentBuilderSHA256':sha(old),'provenanceSHA256':sha(provenance.read_bytes()),'sourceSHA256':sha(Path(__file__).read_bytes()),'pureFunctionASTNames':[n.name for n in defs],'axmlParserSHA256':sha(axmlPath.read_bytes()),'manifestResults':manifests,'profileMetadata':profiles,'nativeReplacementSHA256':{n:sha(b)for n,b in native.items()},'nativeSourceCount':len(sources),'previousFinding':{'oldBuilderSHA256':'872f299fd70bd7c5bee53a7b14efd8746f634d8843a560d7924db7861f959911','issue':'Compatmetadata incorrectly marked increasedSkinVertexArithmetic True','resolvedInCurrent':True},'mainExecuted':False,'APKWritten':False,'SigningOrPrivateKeyRead':False,'actualGame':False,'limits':['ROAST-selectedpurefunctions/actualAXML/nativefileinputs and actualfeaturedict evaluation; APK packaging/signing itself is not executed.','BaselinefullAPKhash is inherited from frozen245publicqualification; this review only checks itsstat/ZIPmanifest/inventory.','Postbuildsignature/alignment/CRC/fullpayloadpreservation need theactualpackagedAPKqualification.']};out=R/'apk-builder246-independent-review.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks),'reportSHA256':sha(out.read_bytes()),'blockers':[]}))
if __name__=='__main__':main()
