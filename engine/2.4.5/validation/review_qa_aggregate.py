"""Read-only peer of frozen245 assembler, reviewed pins and actual QA."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,importlib.util,json
W=Path(__file__).resolve().parents[3];R=W/'work/engine-perf-20261209';OUT=R/'validation/reviews'
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def read(p):return json.loads(p.read_text('utf8'))
def main():
 qa=R/'qa.json';assert sha(qa)=='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b';q=read(qa)
 assembler=R/'assemble_qa.py';assert sha(assembler).startswith('cc833')
 spec=importlib.util.spec_from_file_location('frozen245_assembler_readonly',assembler);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 reviewed_path=R/'reviewed-qa-inputs.json';reviewed=read(reviewed_path);assert reviewed['reviewComplete']and set(reviewed['seals'])==m.REQUIRED
 assert q['status']=='passed'and q['versionCode']==99 and q['schema']=='rrp-render245-qa-v1'
 assert q['baseAPK_SHA256']==m.BASE and q['certificateSHA256']==m.CERT
 assert q['compatNativeBaselineVersion']=='2.4.4'and q['selectorCPUOptimizationFullOnly']is True and len(q['inheritedGraphicsBothProfiles'])==4
 for flag in ('appInstallationVerified','compatInstallationVerified','physicalARMGameVerified','actualGameFrameVerified','gameBridgeInstalled'):assert q[flag]is False
 assert 'transferred'in q['qualificationScope']and 'no new pixel oracle'in ' '.join(q['limits'])
 # Evaluate the actual frozen AST status expression in isolation; do not run
 # assembler main(), mutate QA, or substitute a looser hand-written policy.
 tree=ast.parse(assembler.read_text('utf8'));predicate=None
 for n in ast.walk(tree):
  if isinstance(n,ast.Assert)and any(isinstance(c,ast.Constant)and c.value=='passed-scoped-Android-noContext-and-publicES2-LAB'for c in ast.walk(n.test)):
   predicate=n.test.values[0];break
 assert predicate is not None
 predicate_code=compile(ast.Expression(predicate),'actual-frozen-status-predicate','eval');status_cases=[]
 for leaf in sorted(m.REQUIRED):
  for status in ('passed','passed-scoped-Android-noContext-and-publicES2-LAB','passed-unreviewed'):
   actual=eval(predicate_code,{'__builtins__':{}},{'leaf':leaf,'s':{'status':status}})
   want=status=='passed'or(leaf=='scene245-abi-independent-qualification.json'and status=='passed-scoped-Android-noContext-and-publicES2-LAB')
   assert actual==want;status_cases.append({'leaf':leaf,'status':status,'accepted':actual})
 rows={r['name']:r for r in q['validations']};assert set(rows)==m.REQUIRED;bound=0;original_status={}
 for name,pin in reviewed['seals'].items():
  path=R/'validation/qualification'/name;assert sha(path)==pin==rows[name]['reportSHA256'];s=read(path);original_status[name]=s['status']
  assert s['actualGame']is False and s['appInstallationVerified']is False and rows[name]['passed']is True
  for key in ('scope','limits','sourceBinding','artifactBinding'):assert rows[name][key]==s[key]
  for key in ('actualGame','actualES2Driver','actualAndroidDriver','androidNativeLoadVerified','appInstallationVerified','physicalPhone'):
   if key in s:assert rows[name][key]==s[key]
  bound+=m.verify_binding(s['sourceBinding'])+m.verify_binding(s['artifactBinding'])
 assert bound==q['verifiedSourceAndArtifactBindings']==639
 for profile,pin in reviewed['profiles'].items():
  path=R/('build/game/245-'+profile+'-build-report.json');d=read(path)
  assert sha(path)==pin['buildReportSHA256']and d['apkSHA256']==pin['sha256']==q['profileAPKSHA256'][profile]
  assert d['versionCode']==99 and d['baseAPK_SHA256']==m.BASE
  expected={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}if profile=='full'else set())
  assert set(d['modifiedEntries'])==expected and set(d['addedEntries'])=={'assets/render-upgrade-245/feature.json'}
 # Traverse actual aggregate bindings, including APK bytes, with the frozen
 # oneMiB hasher. This creates no outputs and does not repeat APK/GL tools.
 m.verify_binding(q['sourceBinding']);m.verify_binding(q['artifactBinding'])
 assert len(m.CACHE)==q['uniqueVerifiedFiles']==346
 assert sha(qa)=='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b'
 report={'schema':'rrp-245-qa-assembler-readonly-peer-review-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Read-only exact frozen assembler predicate, reviewed5seal pins, aggregate scope/flags and every actual referenced source/artifact SHA/bytes; no assembler main, GPU, APK tools or installation rerun.','sourceBinding':{assembler.relative_to(W).as_posix():sha(assembler),Path(__file__).relative_to(W).as_posix():sha(Path(__file__))},'artifactBinding':{'actualQA':bind(qa),'reviewedInputPins':bind(reviewed_path)},'checks':{'requiredCanonicalSeals':5,'actualFrozenStatusPredicateCases':status_cases,'canonicalOriginalStatuses':original_status,'verifiedCanonicalBindingRecords':639,'uniqueFrozenInputFiles':346,'aggregateRowScopeAndLimitsExact':True,'LABFlagsPreserved':True,'clientInstallAndGameFlagsFalse':True,'fourGraphicsComponentsInheritedBothProfiles':True,'selectorOptimizationFullOnly':True,'pixelEvidenceExplicitlyTransferredNotRerun':True},'counterClarification':{'frozenQAUniques':346,'printedConsoleUniques':347,'reason':'The frozen result records346 verified input files. Final print binding(target) subsequently adds the newly generated qa.json to the in-memory hash cache, producing347 including the output. This is a scope distinction, not a missing file/hash or failed integrity check.','frozenQAEdited':False},'limits':['Exact reviewed5report pins and ABI-only equality exception are qualified; no acceptance of arbitrary descriptive success statuses.','Main245 client installation, physicalARM/Game/FPS remain unverified. Historical244pixel evidence retains its original scope.','This supplements frozen QA without modifying the assembler, native sources, canonical seals or publication metadata.']}
 OUT.mkdir(parents=True,exist_ok=True);target=OUT/'qa-assembler-peer-review.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps(bind(target)))
if __name__=='__main__':main()
