"""Root-approved OFF relative spotlight proposal; point roles stay unchanged."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent;L=R.parents[1];W=R.parents[4]
PARENT_SHA='8c4084908d21c26d550061b502f768442f9a9aba366b649035ed2f3b813c73c1'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def one(s,a,b,n=1):assert s.count(a)==n,(a,s.count(a),n);return s.replace(a,b)
def block_end(s,start):
 brace=s.index('{',start);depth=0
 for i in range(brace,len(s)):
  if s[i]=='{':depth+=1
  elif s[i]=='}':
   depth-=1
   if depth==0:return i+1
 raise AssertionError('Unbalanced slot block')
def transform(v,f):
 declaration='varying highp vec3 rrpW_Base;'
 v=one(v,declaration,declaration+'\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_ObjectOriginRelative;')
 v=one(v,'rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));','rrpW_World=vec4(WorldPos.xyz,dot(cross(rrpW_M[0],rrpW_M[1]),rrpW_M[2]));rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;')
 f=one(f,declaration,declaration+'\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_CameraOrigin;')
 a='highp float rrpW_NS=max(max(abs(rrpW_N.x),abs(rrpW_N.y)),abs(rrpW_N.z));'
 f=one(f,a,a+'highp vec3 rrpR_N=cross(dFdx(rrpR_World),dFdy(rrpR_World));highp float rrpR_NS=max(max(abs(rrpR_N.x),abs(rrpR_N.y)),abs(rrpR_N.z));')
 f=one(f,'&&rrpW_NS>1.e-20&&rrpW_Coverage>0.','&&(rrpW_NS>1.e-20||rrpR_NS>1.e-20)&&rrpW_Coverage>0.')
 a='rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;'
 b='if(rrpW_NS>1.e-20){'+a+'}if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;rrpR_N/=sqrt(dot(rrpR_N,rrpR_N));if(!gl_FrontFacing)rrpR_N=-rrpR_N;}'
 f=one(f,a,b)
 for i,suffix in enumerate(('','2','3')):
  dynamic=('rrpW_Mask','floor(rrpW_Mask*.5)','floor(rrpW_Mask*.25)')[i];spot=('rrpH_Mask','floor(rrpH_Mask*.5)','floor(rrpH_Mask*.25)')[i]
  start=f.index('if(mod('+dynamic+',2.)>0.){');end=block_end(f,start);old=f[start:end];new=old
  guard='bool rrpR_Spot=rrpH_MaskOK&&mod('+spot+',2.)>0.;if((rrpR_Spot&&rrpR_NS>1.e-20)||(!rrpR_Spot&&rrpW_NS>1.e-20)){'
  prefix='if(mod('+dynamic+',2.)>0.){';new=one(new,prefix,prefix+guard)
  absolute='highp vec3 rrpW_To=DirLight'+suffix+'Direction-rrpW_World.xyz;'
  new=one(new,absolute,absolute+'if(rrpR_Spot){highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;rrpW_To=rrpR_Light-rrpR_World;}')
  a='rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;'
  spotadd='rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;'
  new=one(new,a,'if(rrpR_Spot){'+spotadd+'}else{'+a+'}')
  new=new[:-1]+'}'+new[-1:];f=f[:start]+new+f[end:]
 return v,f
def main():
 parent=L/'spot-prototype-v5-manifest.json';assert sha(parent.read_bytes())==PARENT_SHA;m=json.loads(parent.read_bytes());out=R/'shaders';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  texts={}
  for kind,b in row['candidate'].items():
   raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];texts[kind]=raw.decode()
  v,f=transform(texts['vertex'],texts['fragment']);stages={}
  for kind,text in(('vertex',v),('fragment',f)):
   p=out/f"{row['flags']}-q{row['quality']}.{kind}.glsl";b=text.encode();assert not p.exists()or p.read_bytes()==b
   if not p.exists():p.write_bytes(b)
   stages[kind]=bind(p)
  rows.append({**row,'parentV5':row['candidate'],'candidate':stages})
 result={**m,'schema':'rrp-world-spot-relative-prototype-v6','parent':bind(parent),'generator':bind(Path(__file__).resolve()),'profiles':rows,'runtimeEnabled':False,'actualGame':False,'state':'root-approved-laboratory-candidate-unqualified',
  'newLaboratoryUniforms':{'rrpR_CameraOrigin':'highpvec3infragment, finitecameraWorldsnapshot (notnativeID)','rrpR_ObjectOriginRelative':'highpvec3invertex, CPUdouble(float32ObjectTranslation)−double(float32CameraOrigin), castfloat32once'},
  'additionalVarying':'rrpR_World highpvec3; localmat3ObjMatrix*Position +CPUObjectOriginRelative, independentofabsoluteWorldPos−Camera arithmetic',
  'spotCoordinatePolicy':'Onlyspotrolesuse (worldPointUniform−CameraOrigin)−rrpR_World, relativederivativefaceN andsqrtdivisionforLambert/radius/cone. PointroleskeepoldabsoluteworldTo/normal/inversesqrtbytepath.',
  'changes':['NativeWorldPos/gl_Position/alpha/texture/fogstatements remainuntouched.','NewrelativefaceNhasindependentguard; absolutezeroNisnevernormalizedandcannotblockvalidrelativeSpotN.','Malformedmaskstillzeroesalldynamiccontributions, tag0preservesnativeRGBA, mask0mustmatchV4/V5pointRGBA.'],
  'activationContracts':['FiniteaffineObjMatrix andsamegeneration/frameCamera,ObjectOrigin,Worldpoint,radius/axis/conesnapshots aremandatory.','Sixnewfloatlanes/twoLABvec3objectsrequireanindependent48lane14objectconsumercontract; old42laneV4packetmustnotbesilentlyreinterpreted.','NoassumednativeuniformIDs, queueops, installedGameproducerorprogramownership.','Driverlink/capabilitymustallowactualfragmentuniform/varyingbudgets; fragmenthighp23andderivativesstillrequired.'],
  'limits':['ResearchOFF.NoAPK/Game/MP/renderer/nativequeue/cache/serverchange.','Doesnotrecoverprecisionalreadylostinnativesourcefloat32positionsorfixnativeabsolutegeometryprojection.','HighpqualifierdoesnotguaranteeallGPUinterpolatorsbehaveidentically; actualhost/Androidandtranslationtestsremainrequired.','Compilerreassociationofthefragmentuniformsubtractionmustbecheckedbyactualdriverresults/translatedsource; nouniversalprecisearithmeticguaranteeisclaimed.']}
 p=R/'spot-prototype-v6-manifest.json';b=(json.dumps(result,indent=2)+'\n').encode();assert not p.exists()or p.read_bytes()==b
 if not p.exists():p.write_bytes(b)
 print(json.dumps({'manifest':bind(p),'profiles':len(rows),'runtimeEnabled':False}))
if __name__=='__main__':main()
