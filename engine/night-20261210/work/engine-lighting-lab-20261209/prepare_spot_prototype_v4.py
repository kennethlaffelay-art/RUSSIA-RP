"""OFF GLES2 laboratory shader: smooth spotlight cones over pinned V3 points.

New rrpH_* uniforms have no native ID/cache/queue transport. No runtime is edited.
"""
from pathlib import Path
import hashlib,json

R=Path(__file__).resolve().parent
W=R.parents[1]
P=W/'work/engine-graphics-20261209/research/world-dynamic-fragment'
PARENT_SHA='d57026349bcd93539d3379823717b9104306dbc145bc2fb4c51c3b1b2e17be7c'

def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def one(s,a,b):
 assert s.count(a)==1,repr(a)
 return s.replace(a,b)

def transform(v,f):
 declarations=('uniform highp vec4 rrpH_Spot1;uniform highp vec4 rrpH_Spot2;'
  'uniform highp vec4 rrpH_Spot3;uniform highp vec4 rrpH_Cone;\n')
 f=one(f,'highp vec3 rrpW_Curve(',declarations+'highp vec3 rrpW_Curve(')
 f=one(f,'highp vec3 rrpW_D=vec3(0.);',
  'highp vec3 rrpW_D=vec3(0.);highp float rrpH_Mask=floor(rrpH_Cone.w+.5);'
  'bool rrpH_MaskOK=rrpH_Mask>=0.&&rrpH_Mask<=7.&&abs(rrpH_Cone.w-rrpH_Mask)<.001;')
 for i,n in enumerate(('','2','3')):
  spot='rrpH_Spot'+str(i+1)
  bit=('rrpH_Mask','floor(rrpH_Mask*.5)','floor(rrpH_Mask*.25)')[i]
  start='rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight'+n+'DiffuseColor,vec3(0.))*rrpW_Att;'
  cone=('highp float rrpH_Weight=0.;if(rrpH_MaskOK){rrpH_Weight=1.;'
   'if(mod('+bit+',2.)>0.){rrpH_Weight=0.;highp float rrpH_Inner=rrpH_Cone.'+'xyz'[i]+';'
   'highp float rrpH_Outer='+spot+'.w;highp vec3 rrpH_Axis='+spot+'.xyz;'
   'highp float rrpH_Scale=max(max(abs(rrpH_Axis.x),abs(rrpH_Axis.y)),abs(rrpH_Axis.z));'
   'if(rrpH_Scale>1.e-12&&rrpH_Scale<=1.e12&&rrpH_Outer>=-1.&&rrpH_Inner<=1.&&rrpH_Inner-rrpH_Outer>=1.e-4){'
   'rrpH_Axis/=rrpH_Scale;rrpH_Axis*=inversesqrt(dot(rrpH_Axis,rrpH_Axis));'
   'highp float rrpH_Cos=dot(-rrpW_To*inversesqrt(rrpW_D2),rrpH_Axis);'
   'highp float rrpH_T=clamp((rrpH_Cos-rrpH_Outer)/(rrpH_Inner-rrpH_Outer),0.,1.);'
   'rrpH_Weight=rrpH_T*rrpH_T*(3.-2.*rrpH_T);}}}'
   'rrpW_Att*=rrpH_Weight;')
  f=one(f,start,cone+start)
 return v,f

def main():
 parent=P/'point-prototype-v3-manifest.json';assert sha(parent.read_bytes())==PARENT_SHA
 m=json.loads(parent.read_bytes());out=R/'shaders';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  text={}
  for k,b in row['candidate'].items():
   raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];text[k]=raw.decode('utf8')
  v,f=transform(text['vertex'],text['fragment']);stages={}
  for k,s in(('vertex',v),('fragment',f)):
   p=out/f"{row['flags']}-q{row['quality']}.{k}.glsl";raw=s.encode('utf8')
   if p.exists():assert p.read_bytes()==raw,'Refusing to overwrite an existing different shader'
   else:p.write_bytes(raw)
   stages[k]=bind(p)
  assert stages['vertex']['sha256']==row['candidate']['vertex']['sha256']
  rows.append({'flags':row['flags'],'quality':row['quality'],'parentV3':row['candidate'],'native':row['native'],'curve':row['curve'],'candidate':stages})
 result={'schema':'rrp-world-spot-face-prototype-v4','runtimeEnabled':False,'actualGame':False,
  'parent':bind(parent),'generator':bind(Path(__file__).resolve()),'profiles':rows,
  'newLaboratoryFragmentUniforms':{'rrpH_Spot1/2/3.xyz':'world-space source-to-surface cone axis; normalized in fragment','rrpH_Spot1/2/3.w':'cosine of outer half angle','rrpH_Cone.xyz':'three cosines of inner half angles','rrpH_Cone.w':'spot role bitmask0..7; zero keeps point roles'},
  'formula':'point V3 radial Lambert times t*t*(3-2*t), t=clamp((dot(-surfaceToSource,normalize(axis))-cosOuter)/(cosInner-cosOuter),0,1)',
  'contracts':['All uniforms must be finite and producer-owned. Nonfinite host data must be rejected before upload.','0<=spotMask<=7 integer; invalid mask disables all dynamic contributions. A spot role with invalid axis/cone disables only its source.','1e-12<max(abs(axis))<=1e12; -1<=cosOuter<cosInner<=1; cone width>=1e-4.','V3 radius/point/determinant/derivative/highp/coverage/tag constraints remain in force.','SpotMask zero must match the pinned V3 point output. Tag zero must preserve native baseline RGBA.','All4newvec4 uniforms are LAB-only; no native uniform IDs, cache slots, queue opcodes, successful Game link or live transport are claimed.'],
  'limits':['Research OFF. No APK, production runtime, cache, source asset or native hook is changed.','No shadows, cookie texture, volumetric scattering, clustered selection or energy-conserving PBR.','Native headlight source axis/angle conversion, current3D ownership, thread lifetime and fresh constants remain unproven integration work.']}
 target=R/'spot-prototype-v4-manifest.json';raw=(json.dumps(result,indent=2)+'\n').encode()
 if target.exists():assert target.read_bytes()==raw,'Manifest frozen'
 else:target.write_bytes(raw)
 print(json.dumps({'manifest':bind(target),'profiles':len(rows),'runtimeEnabled':False}))
if __name__=='__main__':main()
