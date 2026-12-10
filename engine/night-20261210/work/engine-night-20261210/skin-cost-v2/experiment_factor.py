"""OFF actual-ANGLE cost study of an algebraically factored cofactor action."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
gpu=load('rrp_factor_gpu_helper',N/'source-audit/test_skin_gpu_v2.py');plumb=load('rrp_factor_dxbc_helper',N/'source-audit/measure_dxbc_cost.py')
def factor(source):
 text=source.decode();start=text.index('vec3 rrpN_SkinTransform(');end=text.index('void main(',start);part=text[start:end]
 a='vec3 c0=cross(a[1],a[2]),c1=cross(a[2],a[0]),c2=cross(a[0],a[1]);';b='vec3 c0=cross(a[1],a[2]);';assert part.count(a)==1;part=part.replace(a,b)
 a='result=(mat3(c0,c1,c2)*normal)*(determinant<0.0?-1.0:1.0);';b='result=(c0*normal.x+cross(a[0],a[1]*normal.z-a[2]*normal.y))*(determinant<0.0?-1.0:1.0);';assert part.count(a)==1;part=part.replace(a,b)
 return(text[:start]+part+text[end:]).encode()
def wrap(raw):
 s=raw.decode().split('// GLSL')[0]
 attrs='struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float2 uv:TEXCOORD0;float4 weights:BLENDWEIGHT0;float4 indices:BLENDINDICES0;};'
 outputs='struct VS_OUTPUT{float4 position:SV_POSITION;float3 normal:TEXCOORD0;float3 view:TEXCOORD1;float4 color:COLOR0;float2 uv:TEXCOORD2;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.normal=_rrpS_Normal;o.view=_rrpS_View;o.color=_Out_Color;o.uv=_Out_Tex0;return o;}'
 prologue='_Position=input.position;_Normal=input.normal;_GlobalColor=input.color;_TexCoord0=input.uv;_BoneWeight=input.weights;_BoneIndices=input.indices;'
 for a,b in(('@@ VERTEX ATTRIBUTES @@',attrs),('@@ VERTEX OUTPUT @@',outputs),('@@ MAIN PROLOGUE @@',prologue)):assert s.count(a)==1;s=s.replace(a,b)
 assert '@@'not in s;return s.encode()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=('granted',),required=True);ap.parse_args();out=R/'results';out.mkdir(exist_ok=True);assert not any(out.iterdir())
 manifest=N/'source-audit/overlay76-equivalence.json';row=json.loads(manifest.read_bytes())['profiles'][33];stages={}
 for name,b in row['stages'].items():
  p=W/b['path'];data=p.read_bytes();assert sha(data)==b['sha256'];stages[name]=data
 baseline=stages['candidate.vertex'];candidate=factor(baseline);fragment=stages['candidate.fragment'];r=gpu.gl.Renderer();get=r.c.fn('glGetTranslatedShaderSourceANGLE',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p]);rows=[]
 compiler=C.WinDLL('C:/Windows/System32/D3DCompiler_47.dll');compile=compiler.D3DCompile;compile.restype=C.c_long;compile.argtypes=[C.c_void_p,C.c_size_t,C.c_char_p,C.c_void_p,C.c_void_p,C.c_char_p,C.c_char_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_void_p)];dis=compiler.D3DDisassemble;dis.restype=C.c_long;dis.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_char_p,C.POINTER(C.c_void_p)]
 try:
  for name,source in(('frozen246',baseline),('factored',candidate)):
   (out/(name+'.vertex.glsl')).write_bytes(source);(out/(name+'.fragment.glsl')).write_bytes(fragment);program=gpu.bind_program(r,source,fragment);shader=r.shader(0x8b31,source);length=C.c_int();r.call('glGetShaderiv',shader,0x93a0,C.byref(length));assert 0<length.value<256*1024;buf=C.create_string_buffer(length.value);actual=C.c_int();get(shader,len(buf),C.byref(actual),buf);translated=buf.raw[:actual.value];r.call('glDeleteShader',shader);(out/(name+'.translated.hlsl')).write_bytes(translated);wrapped=wrap(translated);(out/(name+'.hlsl')).write_bytes(wrapped)
   code,error=C.c_void_p(),C.c_void_p();raw=C.create_string_buffer(wrapped);hr=compile(raw,len(wrapped),name.encode(),None,None,b'main',b'vs_5_0',0,0,C.byref(code),C.byref(error));warnings=plumb.blob_bytes(error)if error else b'';plumb.release(error);(out/(name+'.compiler.txt')).write_bytes(warnings);assert hr==0,warnings.decode('utf8','replace');bytecode=plumb.blob_bytes(code);plumb.release(code);assembly=C.c_void_p();raw=C.create_string_buffer(bytecode);assert dis(raw,len(bytecode),0,None,C.byref(assembly))==0;text=plumb.blob_bytes(assembly);plumb.release(assembly);(out/(name+'.dxbc')).write_bytes(bytecode);(out/(name+'.asm.txt')).write_bytes(text)
   rows.append({'variant':name,'vertexSHA256':sha(source),'fragmentSHA256':sha(fragment),'actualTranslatedHLSLSHA256':sha(translated),'wrapperSHA256':sha(wrapped),'DXBCSHA256':sha(bytecode),'assemblySHA256':sha(text),'instructionSlots':int(re.search(rb'// approximately (\d+) instruction slots used',text,re.I)[1]),'temporaryRegisters':int(re.search(rb'dcl_temps (\d+)',text)[1]),'actualProgramLinked':True})
  result={'schema':'rrp-factored-cofactor-action-actual-ANGLE-cost-feasibility-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'compiled-only-not-numerically-qualified','profile':33,'renderer':r.c.renderer,'variants':rows,'slotDelta':rows[1]['instructionSlots']-rows[0]['instructionSlots'],'tempDelta':rows[1]['temporaryRegisters']-rows[0]['temporaryRegisters'],'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__),manifest,N/'source-audit/test_skin_gpu_v2.py',N/'source-audit/measure_dxbc_cost.py')},'runtimeChanged':False,'actualGame':False,'GPUTimeOrFPSMeasured':False,'limits':['Algebraic identity over real numbers changes floating-point order and may change errors; no numeric/fallback proof is claimed yet.','Actual ANGLE translation with common explicit test IO wrappers, not final linked machine ISA or mobile timing.','Only the skin cofactor action changes; object/bone matrix scaling, determinant gate and exact old fallback source stay unchanged.']}
 finally:r.close()
 p=out/'cost-report.json';p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'slots':[x['instructionSlots']for x in rows],'temps':[x['temporaryRegisters']for x in rows],'slotDelta':result['slotDelta']}))
if __name__=='__main__':main()
