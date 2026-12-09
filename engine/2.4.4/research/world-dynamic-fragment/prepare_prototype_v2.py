"""OFF prototype V2: native-research valid/dynamic role encoding, V1 retained."""
from pathlib import Path
import hashlib,importlib.util,json
R=Path(__file__).resolve().parent;G=R.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def one(s,a,b):
 assert s.count(a)==1,repr(a)
 return s.replace(a,b)

def transform(v,f,original):
 v,f,curve=original(v,f)
 f=one(f,'rrpW_Code=-64.*MaterialEmissive.w','rrpW_Code=-128.*MaterialEmissive.w')
 f=one(f,'rrpW_Round>=32.&&rrpW_Round<=39.','rrpW_Round>=1.&&rrpW_Round<=64.')
 f=one(f,'highp float rrpW_Mask=rrpW_Round-32.;',
  'highp float rrpW_Packed=rrpW_Round-1.;highp float rrpW_Mask=mod(rrpW_Packed,8.);highp float rrpW_Valid=floor(rrpW_Packed*.125);'
  'bool rrpW_Subset=mod(rrpW_Mask,2.)<=mod(rrpW_Valid,2.)&&mod(floor(rrpW_Mask*.5),2.)<=mod(floor(rrpW_Valid*.5),2.)&&mod(floor(rrpW_Mask*.25),2.)<=mod(floor(rrpW_Valid*.25),2.);')
 f=one(f,'if(rrpW_Mask>0.&&rrpW_World.w','if(rrpW_Subset&&rrpW_Mask>0.&&rrpW_World.w')
 return v,f,curve

def main():
 generator=R/'prepare_prototype.py';spec=importlib.util.spec_from_file_location('rrp_world_v1',generator);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
 ref=R/'reference-manifest.json';assert sha(ref.read_bytes())=='5ed33e4cf483a69e7cd16700751cae3447e1082d76f9096a94fe468d1d54a67d'
 m=json.loads(ref.read_bytes());out=R/'prototype-v2';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  if row['flags']not in('0x2a','0x42a','0x42e'):continue
  src={}
  for k,binding in row['stages'].items():
   b=(W/binding['path']).read_bytes();assert sha(b)==binding['sha256'];src[k]=b.decode()
  v,f,curve=transform(src['vertex'],src['fragment'],old.transform);stages={}
  for k,s in(('vertex',v),('fragment',f)):
   p=out/f"{row['flags']}-q{row['quality']}.{k}.glsl"
   if p.exists():assert p.read_bytes()==s.encode()
   else:p.write_bytes(s.encode())
   stages[k]=bind(p)
  rows.append({'flags':row['flags'],'quality':row['quality'],'native':row['stages'],'candidate':stages,'curve':'native-shoulder'if curve else'native-clamp'})
 codes=[]
 for valid in range(8):
  for dynamic in range(8):
   if dynamic&~valid:continue
   tag=-(1+dynamic+8*valid)/128;packed=round(-tag*128)-1
   assert packed%8==dynamic and packed//8==valid
   codes.append({'validMask':valid,'dynamicMask':dynamic,'W':tag})
 assert len(codes)==27
 result={'schema':'rrp-world-dynamic-face-prototype-v2','runtimeEnabled':False,'nativeReferences':bind(ref),'profiles':rows,
  'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__).resolve(),generator)},
  'tag':{'controlledUniform':'MaterialEmissive.w','encoding':'-(1+dynamicMask+8*validMask)/128','validStates':codes,'defaultOrMalformed':'preserve baseline','dynamicSubsetValidRequired':True},
  'policy':'Coverage-weighted dynamic-only Lambert delta in the native clamp/shoulder curve. All original alpha/fog/texture/baked-only code remains; Ambient.w stays native alpha.',
  'limits':['OFF experiment; no runtime/build/APK/asset or native producer changes.','Native fixed-ID producer freshness and initialization ownership need separate proof; these light/tag values are controlled laboratory inputs.','Derivative capability and highp required; assumes CCW front-face policy. Negative/singular object determinants disable new lighting.','Existing CPU-selected directional response only; no per-fragment point distance, spotlight cone, position/range or shadow-map source.']}
 result['limits'].append('Tag checks concern representable wire codes; arbitrary nearby host floats can quantize to valid lowp values. Exact producer ownership remains required.')
 p=R/'prototype-v2-manifest.json';p.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'manifest':bind(p),'profiles':len(rows),'validStates':len(codes),'runtimeEnabled':False}))
if __name__=='__main__':main()
