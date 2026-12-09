"""Independent inverse patch proof and actual ANGLE source capture."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4]
s=importlib.util.spec_from_file_location('rrp_v6_host_ro',R/'test_v6_host.py');t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
def sha(b):return hashlib.sha256(b).hexdigest()
def replace1(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def undo(v,f):
 v=replace1(v,'\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_ObjectOriginRelative;','');v=replace1(v,'rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;','')
 f=replace1(f,'\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_CameraOrigin;','');f=replace1(f,'highp vec3 rrpR_N=cross(dFdx(rrpR_World),dFdy(rrpR_World));highp float rrpR_NS=max(max(abs(rrpR_N.x),abs(rrpR_N.y)),abs(rrpR_N.z));','');f=replace1(f,'&&(rrpW_NS>1.e-20||rrpR_NS>1.e-20)&&rrpW_Coverage>0.','&&rrpW_NS>1.e-20&&rrpW_Coverage>0.')
 oldnormal='rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;';f=replace1(f,'if(rrpW_NS>1.e-20){'+oldnormal+'}if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;rrpR_N/=sqrt(dot(rrpR_N,rrpR_N));if(!gl_FrontFacing)rrpR_N=-rrpR_N;}',oldnormal)
 for i,suffix in enumerate(('','2','3')):
  dm=('rrpW_Mask','floor(rrpW_Mask*.5)','floor(rrpW_Mask*.25)')[i];sm=('rrpH_Mask','floor(rrpH_Mask*.5)','floor(rrpH_Mask*.25)')[i];opening='if(mod('+dm+',2.)>0.){';start=f.index(opening);brace=f.index('{',start);depth=1;end=brace+1
  while depth:
   depth+=int(f[end]=='{')-int(f[end]=='}');end+=1
  body=f[start:end];guard='bool rrpR_Spot=rrpH_MaskOK&&mod('+sm+',2.)>0.;if((rrpR_Spot&&rrpR_NS>1.e-20)||(!rrpR_Spot&&rrpW_NS>1.e-20)){';body=replace1(body,opening+guard,opening);assert body.endswith('}}');body=body[:-1]
  body=replace1(body,'if(rrpR_Spot){highp vec3 rrpR_Light=DirLight'+suffix+'Direction-rrpR_CameraOrigin;rrpW_To=rrpR_Light-rrpR_World;}','');point='rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;';spot='rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight'+suffix+'DiffuseColor,vec3(0.))*rrpW_Att;';body=replace1(body,'if(rrpR_Spot){'+spot+'}else{'+point+'}',point);f=f[:start]+body+f[end:]
 assert 'rrpR_'not in v+f
 return v.encode(),f.encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('--gpu-lease',choices=['granted'],required=True);p.parse_args();manifest=R/'spot-prototype-v6-manifest.json';m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};out=R/'translated-source';out.mkdir(exist_ok=True);r=t.h.old.helper.Renderer();get=r.c.fn('glGetTranslatedShaderSourceANGLE',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p]);assert 'GL_ANGLE_translated_shader_source'in r.c.extensions.split();rows=[]
 try:
  for profile in m['profiles']:
   label=profile['flags']+'-q'+str(profile['quality']);sources={}
   for kind in('parentV5','candidate'):
    pair=[]
    for stage in('vertex','fragment'):
     b=profile[kind][stage];raw=(W/b['path']).read_bytes();assert sha(raw)==b['sha256']and len(raw)==b['bytes'];pins[b['path']]=b['sha256'];pair.append(raw)
    sources[kind]=pair
   restored=undo(*(s.decode()for s in sources['candidate']));assert restored==tuple(sources['parentV5']);captured={}
   for kind in('parentV5','candidate'):
    captured[kind]={}
    for index,stage in enumerate(('vertex','fragment')):
     shader=r.shader((0x8b31,0x8b30)[index],sources[kind][index]);n=C.c_int();r.call('glGetShaderiv',shader,0x93a0,C.byref(n));assert 0<n.value<256*1024;buf=C.create_string_buffer(n.value);length=C.c_int();get(shader,len(buf),C.byref(length),buf);raw=buf.raw[:length.value];assert raw;r.call('glDeleteShader',shader);dest=out/(label+'-'+kind+'.'+stage+'.hlsl');assert not dest.exists()or dest.read_bytes()==raw
     if not dest.exists():dest.write_bytes(raw)
     captured[kind][stage]={'path':dest.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
   vertex=(W/captured['candidate']['vertex']['path']).read_text().split('// GLSL')[0];fragment=(W/captured['candidate']['fragment']['path']).read_text().split('// GLSL')[0];assert '_rrpR_ObjectOriginRelative'in vertex and '_rrpR_World'in vertex;assert '_rrpR_CameraOrigin'in fragment and '_rrpR_World'in fragment
   arithmetic=[]
   for suffix in('','2','3'):
    expr=r'float3\s+(_rrpR_Light\d*)\s*=\s*\(\s*_DirLight'+suffix+r'Direction\s*-\s*_rrpR_CameraOrigin\s*\)\s*;';match=re.search(expr,fragment);assert match,(label,suffix,'relative light uniform subtract translated')
    expr2=r'_rrpW_To\d*\s*=\s*\(\s*'+match.group(1)+r'\s*-\s*_rrpR_World\s*\)';assert re.search(expr2,fragment),(label,'separate relative varying subtract translated');arithmetic.append('DirLight'+suffix+'Direction minus CameraOrigin, then minus relative varying retained in translated HLSL')
   rows.append({'flags':profile['flags'],'q':profile['quality'],'independentInverseRestoresExactParentV5BothStages':True,'nativeWorldPosProjectionFogAlphaRestoredViaExactParent':True,'parentPointLambertAndConeStatementsPreserved':True,'fragmentUniformVectorsConservative':t.stage_budget(sources['candidate'][1],'uniform')[0],'varyingVectorsConservative':t.stage_budget(sources['candidate'][0],'varying')[0],'translatedArithmetic':arithmetic,'captured':captured})
  report={'schema':'rrp-v6-source-preservation-actual-translation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','renderer':r.c.renderer,'profiles':rows,'sourceBinding':pins,'runtimeEnabled':False,'actualGame':False,'limits':['Inverse proof independently removes the explicitly approved V6 additions and restores exact pinned V5 shader bytes; it does not replace GPU behavioral tests.','ANGLE translated HLSL retains both relative subtraction steps. Further driver machine-code transformations are not proven by this text alone; actual same-driver translated-world draw tests provide behavioral evidence.','No mobile ISA instruction count, timing, power or FPS measurement follows from translated text.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());p=R/'source-preservation-translation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'profiles':len(rows),'exactParentPairsRestored':len(rows),'translatedShaders':len(rows)*4}))
if __name__=='__main__':main()
