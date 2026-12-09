"""OFF shader experiment: dynamic-only face lighting over native baked color.

No C++ runtime, queue producer, asset/geometry edit, install or hook is created.
The role tag is a controlled laboratory input until native transport is proved.
"""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;G=R.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def replace_once(s,a,b):
 assert s.count(a)==1,repr(a)
 return s.replace(a,b)

def transform(v,f):
 assert 'EnvMap'not in v+f and 'DirLight'not in v+f
 assert 'rrpW_'not in v+f and 'discard'not in f and '#version 100\n'in f
 shoulder='Out_Color=vec4(rrShoulder(Out_Color.rgb)'in v
 vd='varying highp vec4 rrpW_World;varying highp vec3 rrpW_Base;\n'
 v=replace_once(v,'precision highp float;','precision highp float;\n'+vd)
 a='vec4 WorldPos = ObjMatrix * vec4(Position,1.0);'
 v=replace_once(v,a,a+'mat3 rrpW_M=mat3(ObjMatrix);rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));')
 a='ambEmissLight = AmbientLightColor * MaterialAmbient.xyz + GlobalColor.xyz;'
 v=replace_once(v,a,a+'rrpW_Base=ambEmissLight;')
 decl=vd+'uniform lowp vec4 MaterialEmissive;uniform lowp vec4 MaterialDiffuse;\n'
 for n in('','2','3'):decl+='uniform highp vec3 DirLight'+n+'Direction;uniform lowp vec3 DirLight'+n+'DiffuseColor;\n'
 curve='vec3 h=max(c-.75,0.);return clamp(min(c,.75)+h/(1.+1.6*h),0.,1.);'if shoulder else'return clamp(c,0.,1.);'
 decl+='highp vec3 rrpW_Curve(highp vec3 c){'+curve+'}\n'
 f=replace_once(f,'#version 100\n','#version 100\n#extension GL_OES_standard_derivatives : require\n')
 f=replace_once(f,'void main()',decl+'void main()')
 alpha='*AlphaModulate'if'uniform lowp float AlphaModulate;'in f else''
 code='lowp vec4 rrpW_Color=Out_Color;highp float rrpW_Code=-64.*MaterialEmissive.w;highp float rrpW_Round=floor(rrpW_Code+.5);'
 code+='if(rrpW_Round>=32.&&rrpW_Round<=39.&&abs(rrpW_Code-rrpW_Round)<.001){'
 code+='highp float rrpW_Mask=rrpW_Round-32.;highp vec3 rrpW_N=cross(dFdx(rrpW_World.xyz),dFdy(rrpW_World.xyz));'
 code+='highp float rrpW_NS=max(max(abs(rrpW_N.x),abs(rrpW_N.y)),abs(rrpW_N.z));'
 code+='highp float rrpW_Coverage=clamp(fcolor.a*Out_Color.a'+alpha+',0.,1.);'
 code+='if(rrpW_Mask>0.&&rrpW_World.w>1.e-12&&rrpW_NS>1.e-20&&rrpW_Coverage>0.){'
 code+='rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;highp vec3 rrpW_D=vec3(0.);'
 for i,n in enumerate(('','2','3')):
  bit=('rrpW_Mask','floor(rrpW_Mask*.5)','floor(rrpW_Mask*.25)')[i]
  code+='if(mod('+bit+',2.)>0.)rrpW_D+=max(dot(rrpW_N,DirLight'+n+'Direction),0.)*max(DirLight'+n+'DiffuseColor,vec3(0.));'
 code+='rrpW_D*=MaterialDiffuse.rgb;if(any(greaterThan(rrpW_D,vec3(0.))))rrpW_Color.rgb=clamp(Out_Color.rgb+(rrpW_Curve(rrpW_Base+rrpW_D)-rrpW_Curve(rrpW_Base))*rrpW_Coverage,0.,1.);}}'
 f=replace_once(f,'fcolor *= Out_Color;',code+'fcolor *= rrpW_Color;')
 return v,f,shoulder

def main():
 p=R/'reference-manifest.json';assert sha(p.read_bytes())=='5ed33e4cf483a69e7cd16700751cae3447e1082d76f9096a94fe468d1d54a67d'
 m=json.loads(p.read_bytes());out=R/'prototype';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  if row['flags']not in('0x2a','0x42a','0x42e'):continue
  src={}
  for k,ref in row['stages'].items():
   b=(W/ref['path']).read_bytes();assert sha(b)==ref['sha256'];src[k]=b.decode()
  v,f,shoulder=transform(src['vertex'],src['fragment']);stages={}
  for k,s in(('vertex',v),('fragment',f)):
   q=out/f"{row['flags']}-q{row['quality']}.{k}.glsl"
   if q.exists():assert q.read_bytes()==s.encode(),'Use a new prototype version for changed shader output'
   else:q.write_bytes(s.encode())
   stages[k]=bind(q)
  rows.append({'flags':row['flags'],'quality':row['quality'],'native':row['stages'],'candidate':stages,'curve':'native-shoulder'if shoulder else'native-clamp'})
 report={'schema':'rrp-world-dynamic-face-prototype-v1','runtimeEnabled':False,'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():sha(Path(__file__).read_bytes())},'nativeReferences':bind(p),'profiles':rows,
  'tag':{'controlledUniform':'MaterialEmissive.w','encoding':'-(32+mask)/64, mask1..7; zero/invalid tag preserves baseline','bits':'1/2/4 identify dynamic-only Dir1/Dir2/Dir3; sun bits must be zero'},
  'policy':'Existing Out_Color plus coverage-weighted Curve(Base+dynamicLambert)-Curve(Base); original native alpha/fog/texture path retained. No baked sun is newly added.',
  'limits':['Research OFF; native light freshness, queue registration and scoped role-tag producer remain unproved.','Derivative capability and highp required; source only12 captured unlit texture/prelit/fog/alpha profiles, not EnvMap.','Face-normal convention assumes CCW front-face state; negative/singular object determinants disable new lighting. Live winding policy remains an activation gate.','Only controlled role values and lights are laboratory inputs; no headlight position, attenuation, spotlight cone or shadow source is added.']}
 q=R/'prototype-manifest.json';q.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'profiles':len(rows),'manifest':bind(q),'runtimeEnabled':False}))
if __name__=='__main__':main()
