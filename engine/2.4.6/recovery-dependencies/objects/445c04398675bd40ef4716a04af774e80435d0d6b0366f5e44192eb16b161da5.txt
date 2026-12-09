"""Independent read-only selector review and explicit244 pixel-evidence transfer."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,statistics
W=Path(__file__).resolve().parents[3];R=W/'work/engine-perf-20261209';O=W/'work/engine-graphics-20261209';S=O/'research/selector-fastpath';OUT=R/'validation/qualification'
CHECKED={}
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def check(path,pin,count=None):
 p=W/path
 if path not in CHECKED:CHECKED[path]=bind(p)
 d=CHECKED[path];assert d['sha256']==pin,path
 if count is not None:assert d['bytes']==count,path
 return p
def read(p):return json.loads(p.read_text('utf8'))
def walk(d):
 if isinstance(d,dict):
  if isinstance(d.get('path'),str)and isinstance(d.get('sha256'),str):check(d['path'],d['sha256'],d.get('bytes'))
  if isinstance(d.get('sourceBinding'),dict):
   for k,v in d['sourceBinding'].items():
    if k.startswith('work/')and isinstance(v,str):check(k,v)
  for v in d.values():walk(v)
 elif isinstance(d,list):
  for v in d:walk(v)
def necessary(source,family):
 # Independent identifier/punctuation scan is sufficient for these already
 # compiled strict known-source pairs; comments cannot supply a required token.
 source=re.sub(r'/\*.*?\*/|//[^\n]*',' ',source,flags=re.S)
 t=re.findall(r'[A-Za-z_][A-Za-z_0-9]*|[^\s]',source)
 primary='DirLightDirection'in t;environment='EnvMapCoefficient'in t;bones='Bones'in t;reflection='Out_Refl'in t
 vertex=any(t[i:i+3]==['GlobalColor','.','xyz']for i in range(len(t)-2))
 return primary and not environment and not bones and (vertex if family=='prelit'else not vertex)if family!='car'else reflection and environment and not bones
def save(name,d):
 p=OUT/name;assert not p.exists();p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n','utf8');return bind(p)
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 scene=R/'build/scene-build-report.json';assert sha(scene)=='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'
 old=read(O/'build/scene-build-report.json');new=read(scene);assert set(old['sourceSHA256'])==set(new['sourceSHA256'])and len(new['sourceSHA256'])==56
 for k,v in new['sourceSHA256'].items():check((R/k).relative_to(W).as_posix(),v)
 changed={k for k in old['sourceSHA256']if old['sourceSHA256'][k]!=new['sourceSHA256'][k]}
 rels=['lighting/matte-next/matte_transform.cpp','lighting/prelit-next/prelit_transform.cpp','lighting/car-next/car_transform.cpp']
 assert changed==set(rels)|{'materials/material_bridge.cpp','build_scene.py'}
 assert (R/'materials/material_bridge.cpp').read_bytes().replace(b'graphicsVersion\\\":\\\"2.4.5',b'graphicsVersion\\\":\\\"2.4.4')==(O/'materials/material_bridge.cpp').read_bytes()
 transfer=S/'drop-in/transfer-receipt.json';assert sha(transfer)=='0fabdbe96c722cc601882acad31b2f3574cb24c13811d09fde3b78df73605abd';walk(read(transfer))
 build=S/'build-phase2-report.json';walk(read(build));execution=S/'result-6e1095b2/execution-receipt.json';assert sha(execution)=='4ce4a93e895179a65237a7ccc9d5657aedd2a1fceeec61dcdda4d570931f5a1d'
 executed=read(execution);suite=executed['executions'][0]['report'];assert executed['passed']and suite['passed']and suite['checks']==12539 and suite['comparisonCases']==2377 and suite['necessaryKnownPairCounts']==[60,60,24]and not suite['failures']
 assert suite['nativePositiveRows']==suite['rawExactHits']==216 and suite['whitespaceFallbackCases']==suite['commentFallbackCases']==216
 rows=[]
 for family,rel,count in zip(('matte','prelit','car'),rels,(60,60,24)):
  before=(O/rel).read_bytes();after=(R/rel).read_bytes();begin=after.index(b'bool necessary(');end=after.index(b'bool known(',begin)
  back=after[:begin]+after[end:];back=back.replace(b'(!rawKnown(vertex,fragment)&&(!necessary(v)||!known(v,f)))',b'!known(v,f)');assert back==before
  check((O/rel).relative_to(W).as_posix(),old['sourceSHA256'][rel])
  header=(R/rel).with_name('known_'+family+'_profiles.h');assert header.read_bytes()==(O/header.relative_to(R)).read_bytes()
  strings=re.findall(r'R"([^\s()]*)\((.*?)\)\1"',header.read_text('utf8'),re.S);assert len(strings)==2*count
  assert all(necessary(strings[i][1],family)for i in range(0,len(strings),2))
  rows.append({'family':family,'knownPairs':count,'independentNecessaryPredicateAcceptedAllKnownPairs':True,'exactBaselineRecoveredByRemovingOnlyTwoHelpersAndRestoringCondition':True,'baseline':bind(O/rel),'optimized':bind(R/rel),'knownHeader':bind(header)})
 source={p:d['sha256']for p,d in sorted(CHECKED.items())};source[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__))
 artifacts={'newSceneBuild':bind(scene),'dropInTransfer':bind(transfer),'actualCPUExecution':bind(execution),'actualCPUFixtureBuild':bind(build)}
 common={'createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':source,'artifactBinding':artifacts,'appInstallationVerified':False,'actualGame':False,'physicalPhone':False,'physicalARMGPUVerified':False,'worldPointPrototypeActivated':False}
 selector={**common,'schema':'rrp-selector245-optimization-independent-qualification-v1','scope':'Independent exact3CPP diff reversal, full144 allowlist necessary-predicate proof, source/artifact freshness and recorded actualAndroidx64 CPU old/new equivalence12539checks/2377cases. No new GL or performance execution by this reviewer.','checks':{'currentNativeInputsVerified':56,'changedNativeInputs':sorted(changed),'independentKnownPairs':144,'families':rows,'recordedCPUChecks':12539,'recordedOldNewCases':2377,'rawNativeRows':216,'whitespaceFallbackRows':216,'commentFallbackRows':216},'acceptanceArgument':['Both input stages are still lexed before the optimization; original size/NUL/quote/token bounds and prefix guard remain.','Exact raw pair membership implies old full-token membership because every known pair is valid and fixed. All144 known vertices independently satisfy the necessary predicate.','On a raw miss, canonical token equality to any known vertex implies the same necessary predicate result. Therefore the cheap necessary predicate cannot reject an old accepted known pair. Full original known() remains mandatory after a passing necessary predicate.','After these input validation checks, every edit, shader string, varying budget and Candidate mutation path is byte-for-byte identical to244. Raw-hit paths introduce no mutable ID/cache or external state.'],'performanceScope':'Recorded Androidx64 CPU selector timing/allocation requests only; warm results cover the captured workload, not liveGame/FPS/phone or every unknown-source workload.','actualAndroidCPUExecutedInBoundEvidence':True,'actualGLDriverExecutedForThisQualification':False,'limits':['Finite CPU tests supplement the exact code/allowlist argument; allocation failure/OOM, arbitrary foreign code or different C++ runtime conditions are not newly qualified.','Warm timings include scheduler/order uncertainty. Cold allocated bytes are cumulative malloc requests, not peak memory or resident allocation. No FPS/thermal claim.','This qualification does not itself verify the new combined wrapper or JNI library; separate245qualifications cover them.']}
 selector_pin=save('selector-optimization-independent-qualification.json',selector)
 seals=[]
 for stem in ('matte','prelit','car','secondary-specular'):
  p=O/'validation/qualification'/(stem+'-component-independent-qualification.json');d=read(p);assert d['status']=='passed';walk(d);seals.append({'component':stem,'report':bind(p),'scope':d['scope'],'limits':d['limits']})
 unchanged=['materials/material_link.cpp','materials/material_transform.cpp','normal_math/normal_adapter.cpp','lighting/secondary-next/secondary_specular.cpp']
 assert all((R/k).read_bytes()==(O/k).read_bytes()for k in unchanged)
 eqsource={p:d['sha256']for p,d in sorted(CHECKED.items())};eqsource[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__))
 equiv={**common,'schema':'rrp-shader245-byte-equivalence-independent-qualification-v1','scope':'Explicit transfer of four immutable244 component pixel-oracle qualifications to245, conditional on exact old/new generated GLSL/decision equivalence and unchanged normal/secondary/link stages. No pixel oracle or GPU draw was rerun for this transfer.','sourceBinding':eqsource,'artifactBinding':{**artifacts,'selectorIndependentQualification':selector_pin,**{x['component']+'244PixelQualification':x['report']for x in seals}},'transferredPixelQualifications':seals,'transferConditions':{'threeSelectorBodiesUnchangedAfterValidation':True,'allKnownPairPredicatesNecessary':True,'raw216AndFallback432OldNewOutputsByteExactInActualCPUFixture':True,'varyingBudgetsAndRejectReasonsAndImmutabilityMatch':True,'normalAdapterSourceByteExact':True,'secondaryOverlaySourceAndFingerprintHeadersByteExact':True,'combinedLinkerSourceByteExact':True,'allOtherNativeCodeInputsByteExactExceptDiagnosticVersionAndBuildMetadata':True},'actualNewGPUPixelOracleExecuted':False,'historicalHostGLES3PixelEvidenceTransferred':True,'historicalAndroidIntegratedFixtureNotSilentlyRebound':True,'limits':['This transfers only shader-input/output semantics for the qualified source families and conditions of the original four244seals. It does not assert universal source support, real scene frequency or improved graphics over244.','Historical pixel-oracle scripts/data/reports and244seals remain unchanged and retain their original scope, driver, numerical tolerances and limits.','Separate actual245Android wrapper/JNI/static APK checks are required; this is not physicalARM/Game/client-install proof.']}
 eqpin=save('shader-byte-equivalence-independent-qualification.json',equiv)
 print(json.dumps({'selector':selector_pin,'equivalence':eqpin,'uniqueVerifiedFiles':len(CHECKED)}))
if __name__=='__main__':main()
