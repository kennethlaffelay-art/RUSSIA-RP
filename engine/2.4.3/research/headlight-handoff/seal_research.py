"""Freeze scoped transport research evidence; no new native execution or release edits."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=OUT.parents[3]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def bind(path):return {'path':path.relative_to(W).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def read(path):return json.loads(path.read_text('utf8'))
def main():
 target=OUT/'research-handoff.json';assert not target.exists()
 expectations={
  OUT/'handoff-proof.json':'f0e9a4a19e0e9b7c0adb61a5b37ea7cc75b3304f1d5bcc6f0076ee09c2bf7740',
  OUT/'uniform-queue-proof.json':'e8624462c250d3c370a747e617f050b19a07c1b230e86e48ee60764efa171353',
  OUT/'uniform-oracle-review.json':'9c91f977b740cc2f73b1c4d54618310736042941a1173ca47e8a4452360ef153',
  R/'validation/uniform-queue-peer-review.json':'24ca801aed1abc1d187a601cd3f5b0c0c1bb7e796d3770fd0f8d0dd6ebb71de9'}
 for path,pin in expectations.items():assert sha(path)==pin,path
 first=read(OUT/'handoff-proof.json');second=read(OUT/'uniform-queue-proof.json');oracle=read(OUT/'uniform-oracle-review.json')
 assert first['status']==second['status']==oracle['status']=='passed'
 assert first['caseCount']==14 and second['caseCount']==7 and oracle['scalarComponentsChecked']==108
 peer=read(R/'validation/uniform-queue-peer-review.json')
 assert peer['stagesReviewed']==7 and peer['unresolvedCodeBlockers']==[]
 assert peer['reviewedProbeSHA256']==sha(OUT/'probe_uniform_queue.py')
 assert peer['scopeClarificationSHA256']==sha(OUT/'SCOPE-CLARIFICATION.txt')
 peer14=read(R/'validation/headlight-handoff-peer-review.json')
 assert peer14['reviewedProofSHA256']==sha(OUT/'handoff-proof.json')
 assert peer14['probeSHA256']==sha(OUT/'probe_handoff.py')
 assert peer14['unresolvedCodeBlockers']==[] and peer14['reviewedCases']==14
 for report in(first,second,oracle):
  for path,pin in report['sourceBinding'].items():assert sha(W/path)==pin,path
  for obj in report['artifactBinding'].values():assert bind(W/obj['path'])==obj,obj
 for row in second['cases']:
  assert row['passed']
  for key,value in row['selectedUniformOracle'].items():assert len(value)==3
  for event in row['nativeGLBoundaryEvents']:
   if event['API']=='glUniform3fv':assert len(event['values'])==3*event['args'][1]
 sources={}
 for report in(first,second,oracle):sources.update(report['sourceBinding'])
 for name in ('inspect_native.py','inspect_uniforms.py','probe_handoff.py','probe_uniform_queue.py','check_uniform_oracle.py','seal_research.py'):
  path=OUT/name;sources[path.relative_to(W).as_posix()]=sha(path)
 sources['work/scene-upgrade-20261206/native-research/audit_shadows.py']=sha(W/'work/scene-upgrade-20261206/native-research/audit_shadows.py')
 artifacts={name:bind(OUT/name)for name in ('handoff-proof.json','native-slices.json','uniform-native-slices.json',
  'uniform-queue-proof.json','uniform-oracle-review.json','self-review.json','README.txt','UNIFORM-QUEUE.txt','SCOPE-CLARIFICATION.txt')}
 artifacts['peer14']=bind(R/'validation/headlight-handoff-peer-review.json')
 artifacts['peerUniform']=bind(R/'validation/uniform-queue-peer-review.json')
 result={'schema':'rrp-late-headlight-data-transport-research-handoff-v1','status':'research-qualified-scoped',
  'createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Source-only finite ARM64 data/state propagation across native generated RW lights, world-list conversion, EmuLight/flags, explicitly composed native shader cache and queue-snapshot/recorded uniform-consumer stages.',
  'sourceBinding':sources,'artifactBinding':artifacts,
  'GameSHA256':first['GameSHA256'],'RWBoundaryCases':14,'uniformSequentialStages':7,'independentlyRecomputedNumericComponents':108,
  'RWProofSourcePreserved':True,'nativeMapBytesPerSuite':0x4000000,'independentPeerReviewCompleted':True,
  'actualNativeUniformDataSnapshotExecuted':True,'liveNativeCallerSequenceProven':False,
  'shaderResourceLifetimeProven':False,'actualGLDriverExecuted':False,'GameFrameVerified':False,
  'productionRuntimeOrAPKChanged':False,'newHooksInstalled':0,
  'observations':['Existing native diffuse RGB reaches EmuLight with1.5 multiplier; an independent distance/radius/color/vector oracle matches108 source/recorded-consumer components.',
   'Native selected-light ordering and2/3 shader cap are observed under seeded sun-first list and controlled quality.',
   'A queued float snapshot survives subsequent source/cache-value poisoning; unchanged selection produces no light-uniform updates, and changed attenuation updates only the changed color constant.',
   'Removing/truncating lights changes native flags/selection while unused previous uniform values may remain cached.'],
  'remainingBoundaries':['Actual Game caller scheduling between Generate, RW conversion, shader selection and draw/queue submission; the fixture explicitly invokes these entry points.',
   'AssignShader/live program-family switching, shader/resource deletion, raw queued shader-pointer lifetime, context reset and concurrent queue ownership.',
   'Actual nonidentity world hierarchy/LOS/camera, GL driver consumption, rendering pixels, physical ARM phone and FPS.'],
  'resolvedHarnessSetupFinding':'The first uniform extension stopped on an unmodeled native memcmp boundary before qualification. The final fixture adds bounded standard byte semantics without changing native instructions or numeric tolerances; frozen14case proof remains unchanged.',
  'limits':['Research evidence is separate from the immutable4-seal2.4.3 component/static release QA. It neither activates a new light source nor changes a shipped hook.',
   'Native instruction/data flow is executed in Unicorn with named RW/quality/OS/libc/GL-recording stubs; it is not Android native loading or a live Game process.',
   'Sun precedence applies only to the fixture linked-list order. No universal actual-world sun/light precedence is claimed.',
   'Flags exclude unused slots from the intended shader family; without real program selection and driver images, no absence-of-ghost-light-pixels guarantee is established.']}
 assert all(sha(W/path)==pin for path,pin in sources.items())
 target.write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'RWcases':14,'uniformStages':7,'independentComponents':108}))
if __name__=='__main__':main()
