"""Independent saved-output, signed-area/SVD and compiler audit; no GL/ADB."""
from pathlib import Path
from datetime import datetime, timezone
import ast, hashlib, json, math, re, sys
import numpy as np
sys.dont_write_bytecode = True
R=Path(__file__).resolve().parent; N=R.parents[1]; W=N.parents[1]
A=N/'lights/translation-research/proposal-v7'
def sha(b): return hashlib.sha256(b).hexdigest()

def main():
 pins={}
 def pin(path, expected=None):
  raw=path.read_bytes(); digest=sha(raw)
  assert expected is None or digest==expected,(str(path),digest,expected)
  try: name=path.relative_to(W).as_posix()
  except ValueError: name=str(path)
  assert name not in pins or pins[name]==digest
  pins[name]=digest; return raw
 def load(path, expected=None): return json.loads(pin(path,expected))
 def bindings(value):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str):
    raw=pin(W/value['path'],value['sha256']); assert 'bytes' not in value or len(raw)==value['bytes']
   for k,v in value.items():
    if k.startswith('work/') and isinstance(v,str) and re.fullmatch('[a-f0-9]{64}',v): pin(W/k,v)
    elif isinstance(v,(dict,list)): bindings(v)
  elif isinstance(value,list):
   for x in value: bindings(x)
 source=load(R/'source-review.json','1e1d0e67474e1abf828f5df4900355d8d2d001a43a7567442c3afcc78b98304d'); bindings(source)
 manifest=load(A/'relative-light-v7-manifest.json','4025abf1ad1b340a59084abaa283c59e648d8be54f6cb3640eb3cf8ebbabdacf')
 semantic=load(A/'relative-light-v7-manifest-v2.json','0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa')
 assert semantic['profiles']==manifest['profiles']; bindings(manifest);bindings(semantic)
 host=load(A/'host-qualification.json','3fa21246877ac2e390e0f4aa521e73b9bc679561ca2bc7c4a46f0e7fd763d3a4'); bindings(host)
 cost=load(A/'source-policy-cost.json','a372407a5e65f362167fc2993c9f66588bcfc115be8f943dd02d9a6571914869'); bindings(cost)
 cases=load(A/'test-case-inputs.json'); parent=load(A.parent/'proposal-v6/host-relative-v6.json')
 assert len(cases)==121 and cases[:72]==parent['caseInputMatrix']
 # Reuse only independently authored V6 arithmetic functions, never importing
 # the author's GL helper, input builder, barycentric solver or V7 oracle.
 previous=N/'sky-validation/v6-review/review_v6.py'; text=pin(previous).decode(); tree=ast.parse(text)
 defs={node.name:ast.get_source_segment(text,node) for node in tree.body if isinstance(node,ast.FunctionDef)}
 body=defs['independent_oracle']
 changes=[('use_relative = spots_ok and bool(spots & (1 << i))','is_spot = spots_ok and bool(spots & (1 << i))\n        use_relative = True'),('if use_relative:\n                largest_axis','if is_spot:\n                largest_axis'),("{'spot': use_relative, 'displacement'","{'spot': is_spot, 'displacement'")]
 for old,new in changes: assert body.count(old)==1,old; body=body.replace(old,new)
 oracle_text='\n\n'.join(defs[name] for name in ('f32','normalized','area'))+'\n\n'+body+'\n'
 derived=R/'independent_all_relative_oracle.py'
 if derived.exists(): assert derived.read_text()==oracle_text
 else: derived.write_text(oracle_text)
 pin(derived); namespace={'np':np,'math':math}; exec(compile(oracle_text,str(derived),'exec'),namespace)
 oracle=namespace['independent_oracle']; f32=namespace['f32']; area=namespace['area']
 rows=[]; maxreference=maxgpu=maxv6=maxalpha=maxnormal=maxbary=0.; off=alpha=witness=bad6=0
 for profile,measured in zip(manifest['profiles'],host['profiles']):
  assert profile['flags']==measured['flags'] and profile['quality']==measured['q']
  assert len(measured['cases'])==121
  assert measured['V6VaryingVectors']-measured['V7VaryingVectors']==1
  for index,(case,record) in enumerate(zip(cases,measured['cases'])):
   assert record['index']==index and record['name']==case['name'] and record['group']==case['group']
   reference,detail=oracle(case,measured['q'],measured['flags']); saved=np.array(record['expectedV7']); pixels=record['actualPixel']; actual=np.array(pixels['candidate']); native=np.array(pixels['native']); old=np.array(pixels['parentV6'])
   difference=float(np.max(np.abs(reference-saved))); maxreference=max(maxreference,difference); assert difference<2e-8
   error=float(np.max(np.abs(reference[:3]-actual[:3]))); maxgpu=max(maxgpu,error); assert error<=host['RGBToleranceByteUnchanged']==3.
   olderror=float(np.max(np.abs(reference[:3]-old[:3]))); maxv6=max(maxv6,olderror); bad6+=olderror>3
   ae=max(abs(float(reference[3])-float(x[3])) for x in (actual,native,old)); maxalpha=max(maxalpha,ae); assert ae<=host['alphaOracleToleranceByteUnchanged']==1.1
   assert record['wholeImageNativeAlphaExact'] and actual[3]==native[3]==old[3]; alpha+=1
   expectedoff=case.get('nativeExact',False) or (case['name']=='AlphaModulate-zero' and measured['flags']=='0x42e')
   assert bool(record['nativeRGBAExact'])==bool(expectedoff)
   if expectedoff: assert np.array_equal(actual,native); off+=1
   rescue=case['group']=='small-point-only' and np.array_equal(native,old) and np.max(np.abs(actual[:3]-native[:3]))>3
   assert rescue==record['pointRescueWitness']; witness+=int(rescue)
   for left,right in zip(detail['slots'],record['reference']['slots']):
    assert left['spot']==right['spot'] and np.max(np.abs(np.array(left['displacement'])-right['deltaAlwaysRelative']))<2e-11
    assert abs(left['response']-right['scalarResponse'])<2e-11 and abs(left['cone']-right['cone'])<2e-11
   barydiff=float(np.max(np.abs(np.array(detail['weights'])-record['reference']['weights']))); maxbary=max(maxbary,barydiff); assert barydiff<2e-12
   # A separate SVD nullspace of the actual uploaded relative triangle verifies
   # the face-normal target without using the author's cross-product oracle.
   matrix=f32(case.get('linear',np.eye(3))); positions=f32(case.get('positions',[[-.8,-.7,0],[.8,-.7,0],[0,.8,0]])); tr=f32(case.get('translation',[0,0,0])); camera=f32(tr+[0,0,3]); rel=f32(f32(positions@matrix.T)+f32(tr-camera)); edges=np.stack((rel[1]-rel[0],rel[2]-rel[0])); _,singular,vh=np.linalg.svd(edges,full_matrices=True)
   assert singular[-1]>0
   normal=vh[-1]; normal=normal if normal[2]>=0 else -normal
   target=np.array(record['reference']['relativeNormal']); normaldiff=float(np.linalg.norm(normal-target)); maxnormal=max(maxnormal,normaldiff); assert normaldiff<2e-12
  rows.append({'flags':measured['flags'],'q':measured['q'],'savedTargetsIndependentlyRecomputed':121,'signedAreaBarycentricIndependent':True,'SVDRelativeFaceNormalIndependent':True,'sourceBoundWholeImageAssertions':True})
 assert off==host['nativeOffRGBAExactChecks']==232 and alpha==host['wholeImageAlphaExactChecks']==1452 and witness==host['smallSinglePointRescueWitnesses']==180
 assert abs(maxgpu-host['V7MaxRGBErrorByte'])<2e-8 and abs(maxv6-host['V6MaxRGBErrorAgainstV7ContractByte'])<2e-8 and bad6==len(host['V6DiscrepanciesPreserved'])
 # Hash actual compiler products, read assembly declarations and recheck all
 # slot/temporary deltas without recompilation or driver execution.
 costrows=[]
 for profile in cost['profiles']:
  for kind,stages in profile['variants'].items():
   for stage,entry in stages.items():
    stem=A/'shader-cost'/f"{profile['flags']}-q{profile['q']}-{kind}.{stage}"
    for suffix,key in (('.translated.hlsl','translatedSHA256'),('.wrapped.hlsl','wrappedSHA256'),('.dxbc','DXBCSHA256'),('.asm.txt','assemblySHA256')): raw=pin(Path(str(stem)+suffix),entry[key])
    assert int(re.search(rb'// approximately (\d+) instruction slots used',raw,re.I).group(1))==entry['instructionSlots']
    temps=re.search(rb'dcl_temps (\d+)',raw); assert (int(temps.group(1)) if temps else 0)==entry['temporaryRegisters']
  vs=profile['variants']['candidate']['vertex']['instructionSlots']-profile['variants']['parentV6']['vertex']['instructionSlots']; fs=profile['variants']['candidate']['fragment']['instructionSlots']-profile['variants']['parentV6']['fragment']['instructionSlots']; assert vs==profile['vertexSlotDelta']==-1 and fs==profile['fragmentSlotDelta']==-66
  costrows.append({'flags':profile['flags'],'q':profile['q'],'actualHostDXBCVertexDelta':vs,'actualHostDXBCFragmentDelta':fs,'vertexTemporaryDelta':profile['variants']['candidate']['vertex']['temporaryRegisters']-profile['variants']['parentV6']['vertex']['temporaryRegisters'],'fragmentTemporaryDelta':profile['variants']['candidate']['fragment']['temporaryRegisters']-profile['variants']['parentV6']['fragment']['temporaryRegisters']})
 pin(A/'test_v6_policy.cpp',cost['policyTestSourceSHA256']); pin(A/'test_v6_policy.dll',cost['policyTestDLLSHA256']);pin(Path('C:/Windows/System32/D3DCompiler_47.dll'),cost['compilerDLLSHA256']);pin(Path(__file__))
 result={'schema':'rrp-V7-independent-source-math-host-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-off-laboratory-only','sourceBinding':pins,'profiles':rows,'compilerProfiles':costrows,'savedTargetCases':1452,'originalCases':72,'newCases':49,'maxIndependentVsAuthorReferenceByte':maxreference,'maxActualV7RGBErrorByte':maxgpu,'maxV6ErrorAgainstNewAllRelativeContractByte':maxv6,'maxActualAlphaOracleErrorByte':maxalpha,'maxIndependentSVDFaceNormalError':maxnormal,'maxSignedAreaVsAuthorBarycentricDifference':maxbary,'nativeOffSelectedRGBAExact':off,'sourceBoundWholeImageNativeOffAssertions':off,'selectedAlphaExact':alpha,'sourceBoundWholeImageAlphaAssertions':alpha,'pointRescueOutputWitnesses':witness,'V6DiscrepanciesAgainstNewContractPreserved':bad6,'semanticManifestV2Authoritative':True,'V1AndV2ShaderProfilesIdentical':True,'pointV6ByteIdentityIntentionallySuperseded':True,'coordinateAndRangeReview':'The real-affine all-role delta equals L-(O3*P+T). Uploaded float32 camera/object origin construction is preserved; V7 uses the already-bounded relative varying for all roles. Existing range549e remains a conservative conditional gate for relative deltas/cross products/distance; it does not certify real mesh/raster/helper bounds or native material/view/projection/fog safety.','sourcePolicy':'Unchanged V6 source policy rejects every new pair. Actual compiled Producer proof/source/DLL are hash-bound, and independent source inversion restores all12 parent pairs. Matching14objects/48lanes does not authorize V7 in the42lane or V6 runtime components.','driver':host['renderer'],'actualGLVersion':host['actualGLVersion'],'runtimeEnabled':False,'GLExecutedByThisPeer':False,'ADBUsed':False,'actualGame':False,'physicalPhone':False,'limits':['Saved selected RGBA outputs and all recorded target intermediates were recomputed independently. Whole-image alpha/off assertions are source-bound execution evidence; full images were not persisted for a second offline whole-image diff.','SVD validates a controlled uploaded planar face target, not captured derivative registers. Point rescue witnesses are inferred from native/V6/V7 saved output, not an absolute-normal register capture.','V6 point behavior is intentionally superseded by a new all-relative contract. Recorded V6 discrepancies do not constitute a failure of its old contract.','Actual host DXBC slots decrease1vertex/66fragment, but vertex temporaries increase1 and fragment decrease1. No mobile ISA, timing, FPS, heat, bandwidth or battery claim follows.','Metadata-only V2 cleans stale inherited V6 semantics without changing shader profiles. Original V1 is preserved and bound.','No renderer installation, Game hook, production shader policy update or native package modification was performed.']}
 for name,digest in pins.items(): assert sha((W/name if name.startswith('work/') else Path(name)).read_bytes())==digest
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'targets':1452,'maxGPU':maxgpu,'maxReference':maxreference,'normalSVDerror':maxnormal,'pins':len(pins)}))
if __name__=='__main__':main()
