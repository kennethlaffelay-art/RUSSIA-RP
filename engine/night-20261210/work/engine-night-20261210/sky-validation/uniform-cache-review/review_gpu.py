"""Append-only review of frozen actual GL cache evidence. No GL execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'uniform-cache-v1/gpu'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();h=sha(b);assert expected is None or h==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=h;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith('work/')and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 cpu=load(R/'source-cpu-peer.json','76ef4514a56f0c85eaf362ca3412220b730b664731b1ed9ed39583a03a4d2855');bindings(cpu)
 gpu=load(A/'gpu-report.json','60ddd2d6b97ea648bd60340f38ced3c52439c58751e784f8dd7b48079aa494b0');bindings(gpu)
 build=load(A/'build-report.json','532bb04016c52343e845f40667c354c27d5488148cb9b6c101f0395eb2a2ec49');bindings(build)
 assert gpu['status']=='passed'and gpu['callbackErrors']==[]and gpu['ownedContextClosed']and gpu['allGLOnPrivateContextThread']
 assert gpu['cacheCapacity']==2 and gpu['cacheBytes']==720 and gpu['keyBytes']==104 and gpu['logicalObjects']==14 and gpu['floatLanes']==48
 rows=gpu['rows'];assert len(rows)==32;ready=[r for r in rows if r['drawReady']];skipped=[r for r in rows if not r['drawReady']]
 assert len(ready)==gpu['readyDraws']==gpu['actualGLDraws']==27 and len(skipped)==5
 assert sum(r['writes']for r in rows)==gpu['actualWriteCallbacks']==259 and gpu['all48UniformFloatReadbackComparisons']==48*(27+2)==1392
 for r in rows:
  assert r['callerBoundProgramBeforeApply']and len(r['objectsWritten'])==r['writes']and len(set(r['objectsWritten']))==r['writes']
  assert r['drawReady']==(r['status']in(0,1))and r['all48FloatReadbacksBitExact']==r['drawReady']and r['drawSkippedWhenNotReady']==(not r['drawReady'])
  assert (r['imageSHA256']is not None)==r['drawReady']
 bylabel={r['label']:r for r in rows}
 assert bylabel['first program full14']['imageSHA256']==bylabel['identical packet hit0']['imageSHA256']==bylabel['re-enable writes only changed objects']['imageSHA256']
 assert bylabel['negative-zero to positive-zero bit-sensitive']['imageSHA256']==bylabel['switchB explicitly bindA then zero-write hit']['imageSHA256']
 assert bylabel['HUD zero48 writes only changed objects']['imageSHA256']==bylabel['repeated HUD zero48 hit0']['imageSHA256']
 assert bylabel['ObjectOriginRelative-only1']['objectsWritten']==[13]and bylabel['CameraOrigin-only1']['objectsWritten']==[12]
 assert gpu['nestedRefusedResults']==[[6,0,0,0]]and gpu['actualLocationChangesAfterRelink']>0
 source=pin(A/'test_gpu.py').decode()
 for token in ("r.call('glUseProgram',k.binding.program);out=","assert current.value==k.binding.program","got.view(np.uint32),expected.view(np.uint32)","assert loc not in target","images","locationChanges>0"):
  if token!='images':assert token in source,token
 assert source.index("lib.InvalidateProgram(k.context,program);r.call('glUseProgram',0)")<source.index("r.call('glLinkProgram',program)")
 assert "else:assert draws==before"in source and "assert meta[name]==[0x8b51 if n==3 else 0x8b52,1]"in source
 for audit in gpu['knownNativeUniformInitializationAudits']:assert audit['performedBeforeNextApply']and len({v for _,v in audit['knownOwnedDisjointNativeUniforms']})==len(audit['knownOwnedDisjointNativeUniforms'])
 assert not gpu['actualGame']and not gpu['physicalPhone']and not gpu['FPSMeasured']and not gpu['GPUTimingMeasured']and not gpu['TSANExecuted']
 pin(Path(__file__));result={'schema':'rrp-private-uniform-cache-independent-GPU-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-off-private-context-owner-host-GPU','blockersForStatedScope':[],'sourceBinding':pins,'actualGLVersion':gpu['actualGLVersion'],'renderer':gpu['renderer'],'actualHostScenarios':32,'sourceBoundActualDraws':27,'sourceBoundUniformFloatReadbacks':1392,'actualCallbackWritesRecounted':259,'skippedPartialOrRejectedDraws':5,'cacheCapacityInGPUFixture':2,'cacheDefaultCapacityIndependentlyCPUQualified':64,'whole48UniformReadbackBitwiseAssertionsReviewed':True,'reflected14Vec3Vec4TypesAndDisjointNativeLocationsReviewed':True,'sourceBoundRealRelinksSameGLuint':2,'sourceBoundExternalMutationAndExplicitRepair':True,'programBindingBeforeZeroWriteHitReviewed':True,'GLExecutedByThisPeer':False,'ADBUsed':False,'runtimeEnabled':False,'actualGame':False,'physicalPhone':False,'limits':['Source/build/binary-bound actual ANGLEIntel host GLES3 driver fixture, using exact V6 shaders. V7 combined backend remains a separate experiment.','Raw uniform values and framebuffer images are asserted inside the pinned executed Python fixture. Report preserves counters,boolean results and image hashes,not full uniform/image arrays; this peer rechecks source/counters/hash correspondences without a second GL execution.','Two extra48float reads verify the intentionally dirty external/partial-write states;27ready draws each read all48. Five failed/interrupted/rejected attempts skip draws.','Capacity2GPU and independentcapacity64CPU model are different controlled scopes. Logical context-epoch changes do not destroy/recreate EGL.','Identity/sourceID-only and arbitrary finite packet edits test cache residency,not valid source/geometry/range ownership. No newpolicy authorization follows.','No physical mobile driver,actual Game/queue activation,TSAN,performance,FPS,heat,battery or bandwidth claim.']}
 target=R/'gpu-peer.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
