"""Independent inverse/source/math review of OFF all-relative V7; no GL/ADB."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'lights/translation-research/proposal-v7'

def sha(b):return hashlib.sha256(b).hexdigest()

def once(text,old,new):assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)

def undo(v,f):
 for stage in('vertex','fragment'):
  if stage=='vertex':v=once(v,'varying highp vec3 rrpW_Base;','varying highp vec4 rrpW_World;varying highp vec3 rrpW_Base;');v=once(v,'varying highp vec4 rrpR_World;','varying highp vec3 rrpR_World;')
  else:f=once(f,'varying highp vec3 rrpW_Base;','varying highp vec4 rrpW_World;varying highp vec3 rrpW_Base;');f=once(f,'varying highp vec4 rrpR_World;','varying highp vec3 rrpR_World;')
 v=once(v,'rrpR_World=vec4(mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));','rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;')
 f=once(f,'dFdx(rrpR_World.xyz),dFdy(rrpR_World.xyz)','dFdx(rrpR_World),dFdy(rrpR_World)')
 oldnormal='highp vec3 rrpW_N=cross(dFdx(rrpW_World.xyz),dFdy(rrpW_World.xyz));highp float rrpW_NS=max(max(abs(rrpW_N.x),abs(rrpW_N.y)),abs(rrpW_N.z));'
 f=once(f,'highp vec3 rrpR_N=',oldnormal+'highp vec3 rrpR_N=')
 f=once(f,'rrpR_World.w>1.e-12&&rrpR_NS>1.e-20','rrpW_World.w>1.e-12&&(rrpW_NS>1.e-20||rrpR_NS>1.e-20)')
 f=once(f,'if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;','if(rrpW_NS>1.e-20){rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;}if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;')
 for i,suffix in enumerate(('','2','3')):
  dm=('rrpW_Mask','floor(rrpW_Mask*.5)','floor(rrpW_Mask*.25)')[i];sm=('rrpH_Mask','floor(rrpH_Mask*.5)','floor(rrpH_Mask*.25)')[i];opening='if(mod('+dm+',2.)>0.){'
  f=once(f,opening+'if(rrpR_NS>1.e-20){',opening+'bool rrpR_Spot=rrpH_MaskOK&&mod('+sm+',2.)>0.;if((rrpR_Spot&&rrpR_NS>1.e-20)||(!rrpR_Spot&&rrpW_NS>1.e-20)){')
  f=once(f,'highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;highp vec3 rrpW_To=rrpR_Light-rrpR_World.xyz;','highp vec3 rrpW_To=DirLight'+suffix+'Direction-rrpW_World.xyz;if(rrpR_Spot){highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;rrpW_To=rrpR_Light-rrpR_World;}')
  relative='rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;';absolute='rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;'
  f=once(f,relative,'if(rrpR_Spot){'+relative+'}else{'+absolute+'}')
 return v,f

def declarations(text,kind):return {name:typ for typ,name in re.findall(r'\b'+kind+r'\s+(?:(?:lowp|mediump|highp)\s+)?(\w+)\s+(\w+)\s*;',text)}

def main():
 pins={};rows=[]
 def pin(path,expected=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;pins[path.relative_to(W).as_posix()]=actual;return b
 manifestpath=A/'relative-light-v7-manifest.json';m=json.loads(pin(manifestpath));assert sha(manifestpath.read_bytes()).startswith('4025abf1')
 parent=json.loads(pin(W/m['parentV6']['path'],'554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7'));assert len(m['profiles'])==len(parent['profiles'])==12
 policy=json.loads(pin(N/'light-transport-v6/source-policy.json','2ddfb4923705bd636602061124c11fff098d5d1cd0d2eb0c082aa2ee37241c09'));v6identities={(p['candidate']['vertex']['sha256'],p['candidate']['fragment']['sha256'])for p in policy['profiles']}
 for child,old in zip(m['profiles'],parent['profiles']):
  v7={stage:pin(W/b['path'],b['sha256']).decode()for stage,b in child['candidate'].items()};v6={stage:pin(W/b['path'],b['sha256']).decode()for stage,b in old['candidate'].items()};assert undo(v7['vertex'],v7['fragment'])==(v6['vertex'],v6['fragment'])
  assert declarations(v7['vertex'],'uniform')==declarations(v6['vertex'],'uniform')and declarations(v7['fragment'],'uniform')==declarations(v6['fragment'],'uniform')
  assert declarations(v7['vertex'],'attribute')==declarations(v6['vertex'],'attribute')
  vf=declarations(v7['vertex'],'varying');oldvf=declarations(v6['vertex'],'varying');expected=dict(oldvf);expected.pop('rrpW_World');expected['rrpR_World']='vec4';assert vf==expected==declarations(v7['fragment'],'varying')
  for original in('vec4 WorldPos = ObjMatrix * vec4(Position,1.0);','vec4 ViewPos = ViewMatrix * WorldPos;','gl_Position = ProjMatrix * ViewPos;'):
   assert original in v7['vertex']and original in v6['vertex']
  assert all(token not in v7['vertex']+v7['fragment']for token in('rrpW_World','rrpW_N','rrpR_Spot'))
  identity=(child['candidate']['vertex']['sha256'],child['candidate']['fragment']['sha256']);assert identity not in v6identities
  assert v7['fragment'].count('rrpW_To/sqrt(rrpW_D2)')==6 and v7['fragment'].count('rrpR_Light-rrpR_World.xyz')==3
  rows.append({'flags':child['flags'],'quality':child['quality'],'inverseRestoresExactV6BothStages':True,'nativeWorldViewProjectionStatementsExact':True,'uniformsAndAttributesUnchanged':True,'oneVec4RelativeVaryingWithOriginalDeterminant':True,'V6SourcePolicyRejectsNewPair':True,'varyingObjectsV6':len(oldvf),'varyingObjectsV7':len(vf)})
 semantic=json.loads(pin(A/'relative-light-v7-manifest-v2.json','0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa'));assert semantic['profiles']==m['profiles']
 rangeheader=pin(N/'lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h','549e701e5f95e0372b3cffd013e2d04719ce7f665e57f798519f070c1115a5a6');handoff=N/'lights/translation-research/proposal-v6/range-contract-v1/HANDOFF.json';pin(handoff,'2b095d7465a7efb71bd3fafb0abf7351653cdcf4df43a51c5f449cf7cb0c3cbb');pin(N/'lights/translation-research/proposal-v6/relative_snapshot.h','bb3b8adbda34db2b0d1b079002f89a5b37eaf93c605a5939efabe6e4589daa2b');pin(A/'prepare_v7.py');pin(Path(__file__))
 result={'schema':'rrp-V7-all-relative-independent-source-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'source-and-math-reviewed-awaiting-host-driver-evidence','sourceBinding':pins,'profiles':rows,'uniformLogicalObjects':14,'floatLanes':48,'coordinateAlgebra':'(L-C)-(O3*P+(T-C)) = L-(O3*P+T) in real affine arithmetic. CPUObjectOriginRelative uses exact uploaded float32 T,C; its separate uniform avoids absoluteWorldPos interpolation before subtraction.','numericScope':['The14objects/48lanes and finite matrix/camera/raster/source prerequisites remain unchanged. V7uses the already-bounded relative varying for all roles; it does not introduce an absolute-position term.','With accepted range bounds, abs(relativeXYZ)<=2^22, abs(worldLight-Camera)<=2^21, hence per-component abs(delta)<2^23 and squared distance<2^48. The existing relative normal/cross/dot bounds therefore remain conservative for every point/spot role.','Objectdeterminant expression is unchanged and packed into relative.w. Its threshold remains >1e-12; tag/mask/subset/cone/radius/coverage gates are retained. The normal guard deliberately becomes relative-only.','One max-scaled relative face normal is normalized via sqrt division, and both roles use delta/sqrt(D2). Point-source floating outputs intentionally differ from V6absolute/RSQ.','This algebra cannot recover coordinates rounded before upload and leaves native absolute projection unchanged. It does not prove arbitrary-driver interpolation/reassociation behavior or physical point-light fidelity.'],'metadataClarification':'The V7manifest copies historicalV6fields. V7coordinatePolicy/varyingPolicy/changes/limits explicitly supersede inherited spotCoordinatePolicy/point-byteidentity statements. They must not be interpreted as simultaneousV7guarantees.','activationGates':['OldV6source policy rejects all12new hashes; unchanged uniform shape does not authorize activation. V7needs a separate independently qualified source policy and real draw-owned snapshot/certificate producer.','Range admission remains conditional on truthful mesh/raster/helper bounds and safe original material/texture/view/projection/fog uniforms. It does not certify actualGame ownership.'],'runtimeEnabled':False,'GLExecuted':False,'ADBUsed':False,'actualGame':False,'physicalPhone':False,'limits':['Source/math review only; host/Android output and compiler-cost evidence remain pending separate immutable reports.','V6mask0point byte identity is intentionally superseded. Only native-off/tag/malformed-gate behavior remains an exact-preservation target; actual driver evidence must verify it.','No mobile ISA/timing, FPS, heat or battery improvement is inferred from fewer source expressions or a removed varying object.']}
 target=R/'source-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'manifestSHA256':sha(manifestpath.read_bytes()),'profiles':len(rows)}))
if __name__=='__main__':main()
