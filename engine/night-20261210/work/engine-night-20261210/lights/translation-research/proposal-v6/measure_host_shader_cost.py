"""Bounded host DXBC cost estimate, never mobile ISA or measured FPS."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(p):
 table=C.cast(p,C.POINTER(C.POINTER(C.c_void_p))).contents;ptr=C.WINFUNCTYPE(C.c_void_p,C.c_void_p)(table[3])(p);size=C.WINFUNCTYPE(C.c_size_t,C.c_void_p)(table[4])(p);assert 0<size<4*1024**2;return C.string_at(ptr,size)
def release(p):
 if p:table=C.cast(p,C.POINTER(C.POINTER(C.c_void_p))).contents;C.WINFUNCTYPE(C.c_ulong,C.c_void_p)(table[2])(p)
def wrap(source,stage):
 s=source.decode().split('// GLSL')[0];relative=bool(re.search(r'static\s+float3\s+_rrpR_World\s*=',s));fog=bool(re.search(r'static\s+float\s+_Out_FogAmt\s*=',s))
 if stage=='vertex':
  attrs='struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float2 uv:TEXCOORD0;};';outputs='struct VS_OUTPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.world=_rrpW_World;o.base=_rrpW_Base;o.relative='+('_rrpR_World'if relative else'float3(0,0,0)')+';o.color=_Out_Color;o.uv=_Out_Tex0;o.fog='+('_Out_FogAmt'if fog else'0')+';return o;}';prologue='_Position=input.position;_GlobalColor=input.color;_TexCoord0=input.uv;';rules=[('@@ VERTEX ATTRIBUTES @@',attrs),('@@ VERTEX OUTPUT @@',outputs),('@@ MAIN PROLOGUE @@',prologue)]
 else:
  outputs='struct PS_INPUT{float4 position:SV_POSITION;float4 world:TEXCOORD0;float3 base:TEXCOORD1;float3 relative:TEXCOORD2;float4 color:COLOR0;float2 uv:TEXCOORD3;float fog:TEXCOORD4;};struct PS_OUTPUT{float4 color:SV_TARGET0;};PS_OUTPUT generateOutput(){PS_OUTPUT o;o.color=gl_Color[0];return o;}';prologue='_rrpW_World=input.world;_rrpW_Base=input.base;_Out_Color=input.color;_Out_Tex0=input.uv;gl_FrontFacing=front;'+('_rrpR_World=input.relative;'if relative else'')+('_Out_FogAmt=input.fog;'if fog else'');rules=[('@@ PIXEL OUTPUT @@',outputs),('@@ PIXEL MAIN PARAMETERS @@','PS_INPUT input,bool front:SV_IsFrontFace'),('@@ MAIN PROLOGUE @@',prologue)]
 for a,b in rules:assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
 assert '@@'not in s
 return s.encode()
def main():
 proof=R/'source-preservation-translation.json';report=json.loads(proof.read_bytes());compiler=C.WinDLL('C:/Windows/System32/D3DCompiler_47.dll');compile=compiler.D3DCompile;compile.restype=C.c_long;compile.argtypes=[C.c_void_p,C.c_size_t,C.c_char_p,C.c_void_p,C.c_void_p,C.c_char_p,C.c_char_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_void_p)];dis=compiler.D3DDisassemble;dis.restype=C.c_long;dis.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_char_p,C.POINTER(C.c_void_p)];out=R/'dxbc-cost';out.mkdir(exist_ok=True);rows=[]
 for profile in report['profiles']:
  values={}
  for kind in('parentV5','candidate'):
   values[kind]={}
   for stage in('vertex','fragment'):
    binding=profile['captured'][kind][stage];p=R.parents[4]/binding['path'];raw=p.read_bytes();assert sha(raw)==binding['sha256'];source=wrap(raw,stage);label=profile['flags']+'-q'+str(profile['q'])+'-'+kind+'.'+stage;dest=out/(label+'.hlsl');dest.write_bytes(source);code=C.c_void_p();error=C.c_void_p();buffer=C.create_string_buffer(source);target=b'vs_5_0'if stage=='vertex'else b'ps_5_0';hr=compile(buffer,len(source),label.encode(),None,None,b'main',target,0,0,C.byref(code),C.byref(error));warnings=blob(error)if error else b'';release(error);(out/(label+'.compiler.txt')).write_bytes(warnings);assert hr==0,(label,hr,warnings.decode(errors='replace'));bytecode=blob(code);release(code);assembly=C.c_void_p();bytebuffer=C.create_string_buffer(bytecode);assert dis(bytebuffer,len(bytecode),0,None,C.byref(assembly))==0;text=blob(assembly);release(assembly);(out/(label+'.dxbc')).write_bytes(bytecode);(out/(label+'.asm.txt')).write_bytes(text);slots=re.search(rb'// approximately (\d+) instruction slots used',text,re.I);temps=re.search(rb'dcl_temps (\d+)',text);assert slots;values[kind][stage]={'sourceSHA256':binding['sha256'],'wrappedHLSLSHA256':sha(source),'DXBCSHA256':sha(bytecode),'assemblySHA256':sha(text),'instructionSlots':int(slots.group(1)),'temporaryRegisters':int(temps.group(1))if temps else 0,'warnings':warnings.decode(errors='replace')}
  rows.append({'flags':profile['flags'],'q':profile['q'],'variants':values,'vertexStaticSlotIncrease':values['candidate']['vertex']['instructionSlots']-values['parentV5']['vertex']['instructionSlots'],'fragmentStaticSlotIncrease':values['candidate']['fragment']['instructionSlots']-values['parentV5']['fragment']['instructionSlots']})
 result={'schema':'rrp-v6-actual-ANGLE-core-host-DXBC-cost-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceProofSHA256':sha(proof.read_bytes()),'sourceSHA256':sha(Path(__file__).read_bytes()),'compilerDLLSHA256':sha(Path('C:/Windows/System32/D3DCompiler_47.dll').read_bytes()),'compileFlags':0,'profiles':rows,'mobileISA':False,'GPUTimingMeasured':False,'FPSMeasured':False,'runtimeEnabled':False,'actualGame':False,'limits':['Actual captured ANGLE translated shader cores compiled with common explicit test attribute/varying/output wrappers; wrappers are not final linked ANGLE raster layout.','Static DXBC instruction slots include both role paths/branches and do not equal executed instructions or mobile Mali/Adreno ISA.','V6 adds a vertex matrix-vector plus relative offset and fragment derivative/normal/relative-light work; point mask zero remains visually exact but can still incur extra work.','No performance, battery, heat, FPS or mobile budget guarantee follows from these static counts.']};p=R/'host-shader-cost.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'profiles':len(rows),'slotDeltas':[[r['flags'],r['q'],r['vertexStaticSlotIncrease'],r['fragmentStaticSlotIncrease']]for r in rows]}))
if __name__=='__main__':main()
