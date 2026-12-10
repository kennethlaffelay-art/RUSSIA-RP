"""OFF V7: one relative varying/normal path for every point and spot source."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;P=R.parent/'proposal-v6';W=R.parents[4]
PARENT_SHA='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def one(s,a,b,n=1):assert s.count(a)==n,(a,s.count(a),n);return s.replace(a,b)
def transform(v,f):
 v=one(v,'varying highp vec4 rrpW_World;','')
 f=one(f,'varying highp vec4 rrpW_World;','')
 v=one(v,'varying highp vec3 rrpR_World;','varying highp vec4 rrpR_World;')
 f=one(f,'varying highp vec3 rrpR_World;','varying highp vec4 rrpR_World;')
 v=one(v,'rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;','rrpR_World=vec4(mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));')
 oldnormal='highp vec3 rrpW_N=cross(dFdx(rrpW_World.xyz),dFdy(rrpW_World.xyz));highp float rrpW_NS=max(max(abs(rrpW_N.x),abs(rrpW_N.y)),abs(rrpW_N.z));'
 f=one(f,oldnormal,'')
 f=one(f,'dFdx(rrpR_World),dFdy(rrpR_World)','dFdx(rrpR_World.xyz),dFdy(rrpR_World.xyz)')
 f=one(f,'rrpW_World.w>1.e-12&&(rrpW_NS>1.e-20||rrpR_NS>1.e-20)','rrpR_World.w>1.e-12&&rrpR_NS>1.e-20')
 f=one(f,'if(rrpW_NS>1.e-20){rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;}','')
 changes=[]
 for i,suffix in enumerate(('','2','3')):
  mask=('rrpH_Mask','floor(rrpH_Mask*.5)','floor(rrpH_Mask*.25)')[i]
  f=one(f,'bool rrpR_Spot=rrpH_MaskOK&&mod('+mask+',2.)>0.;if((rrpR_Spot&&rrpR_NS>1.e-20)||(!rrpR_Spot&&rrpW_NS>1.e-20)){','if(rrpR_NS>1.e-20){')
  old='highp vec3 rrpW_To=DirLight'+suffix+'Direction-rrpW_World.xyz;if(rrpR_Spot){highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;rrpW_To=rrpR_Light-rrpR_World;}'
  f=one(f,old,'highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;highp vec3 rrpW_To=rrpR_Light-rrpR_World.xyz;')
  relative='rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;'
  absolute='rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;'
  f=one(f,'if(rrpR_Spot){'+relative+'}else{'+absolute+'}',relative)
  changes.append('slot'+str(i+1)+' uses relative delta and one normalized relative face normal for both roles')
 assert all(token not in v+f for token in('rrpW_World','rrpW_N','rrpR_Spot'))
 assert v.count('varying highp vec4 rrpR_World;')==f.count('varying highp vec4 rrpR_World;')==1
 return v,f,changes
def main():
 parent=P/'spot-prototype-v6-manifest.json';assert sha(parent.read_bytes())==PARENT_SHA;m=json.loads(parent.read_bytes());out=R/'shaders';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  sources={}
  for kind,b in row['candidate'].items():
   data=(W/b['path']).read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];sources[kind]=data.decode('utf8')
  v,f,changes=transform(sources['vertex'],sources['fragment']);stages={}
  for kind,text in(('vertex',v),('fragment',f)):
   p=out/(row['flags']+'-q'+str(row['quality'])+'.'+kind+'.glsl');data=text.encode();assert not p.exists()or p.read_bytes()==data
   if not p.exists():p.write_bytes(data)
   stages[kind]=bind(p)
  rows.append({**row,'parentV6':row['candidate'],'candidate':stages})
 result={**m,'schema':'rrp-world-all-relative-light-prototype-v7','parentV6':bind(parent),'parent':bind(parent),'generator':bind(Path(__file__)),'profiles':rows,'runtimeEnabled':False,'actualGame':False,'state':'OFF-unqualified-root-candidate',
  'coordinatePolicy':'Every point and spot uses (float32WorldLight-CameraOrigin)-relativeWorld, one relative derivative face normal normalized with sqrt division. V6 legacy absolute point-output identity is intentionally superseded.',
  'varyingPolicy':'One highpvec4 rrpR_World packs relative position.xyz and unchanged objectdeterminant.w; removes old absolutevec4+relativevec3 dual path.',
  'uniformContract':'Exactly the same14objects/48lanes and two LABvec3 objects as V6. Existing V6 source policy must reject these new source hashes; no silent activation.',
  'changes':changes+['NativeWorldPos/gl_Position/texture/alpha/fog code is unchanged.','Malformed mask/subset/tag0/native-off behavior retained.','All lighting shares one relative face-normal and no duplicated point/spot Lambert branch.'],
  'activationContracts':m['activationContracts']+['An independently qualified V7 source policy and actual draw-owned renderer producer/certificates are still required.'],
  'limits':['OFF source experiment only. No APK/Game/MP/nativecomponent/cache/server modification.','Finite range/camera/matrix/material prerequisites of V6 still apply.','Point output changes deliberately: V6 absolute point path remains a preserved baseline, not a byte-identity target.','No mobile FPS/performance claim; actual GPU shader cost and correctness must be measured independently.']}
 p=R/'relative-light-v7-manifest.json';data=(json.dumps(result,indent=2)+'\n').encode();assert not p.exists()or p.read_bytes()==data
 if not p.exists():p.write_bytes(data)
 print(json.dumps({'manifest':bind(p),'profiles':len(rows),'runtimeEnabled':False}))
if __name__=='__main__':main()
