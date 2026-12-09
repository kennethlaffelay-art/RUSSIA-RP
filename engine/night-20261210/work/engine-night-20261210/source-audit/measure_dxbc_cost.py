"""Compile actual ANGLE HLSL core with explicit common test IO, count DXBCslots.

This is a host compiler cost estimate, NOT mobile GPU ISA/timing or game FPS.
"""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,json,re
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def blob_bytes(p):
 table=C.cast(p,C.POINTER(C.POINTER(C.c_void_p))).contents
 address=C.WINFUNCTYPE(C.c_void_p,C.c_void_p)(table[3])(p);size=C.WINFUNCTYPE(C.c_size_t,C.c_void_p)(table[4])(p);assert 0<size<4*1024**2
 return C.string_at(address,size)
def release(p):
 if p:table=C.cast(p,C.POINTER(C.POINTER(C.c_void_p))).contents;C.WINFUNCTYPE(C.c_ulong,C.c_void_p)(table[2])(p)
def main():
 compiler=C.WinDLL('C:/Windows/System32/D3DCompiler_47.dll');compile=compiler.D3DCompile;compile.restype=C.c_long;compile.argtypes=[C.c_void_p,C.c_size_t,C.c_char_p,C.c_void_p,C.c_void_p,C.c_char_p,C.c_char_p,C.c_uint,C.c_uint,C.POINTER(C.c_void_p),C.POINTER(C.c_void_p)];dis=compiler.D3DDisassemble;dis.restype=C.c_long;dis.argtypes=[C.c_void_p,C.c_size_t,C.c_uint,C.c_char_p,C.POINTER(C.c_void_p)]
 out=R/'dxbc-cost';out.mkdir(exist_ok=True);rows=[]
 for name in('current','candidate-v2'):
  p=R/'translated'/(name+'.hlsl');raw=p.read_bytes();s=raw.decode().split('// GLSL')[0]
  attrs='struct VS_INPUT{float3 position:POSITION0;float3 normal:NORMAL0;float4 color:COLOR0;float4 weights:BLENDWEIGHT0;float4 indices:BLENDINDICES0;};'
  outputs='struct VS_OUTPUT{float4 position:SV_POSITION;float3 normal:TEXCOORD0;float3 view:TEXCOORD1;float4 color:COLOR0;};VS_OUTPUT generateOutput(VS_INPUT input){VS_OUTPUT o;o.position=gl_Position;o.normal=_rrpS_Normal;o.view=_rrpS_View;o.color=_Out_Color;return o;}'
  prologue='_Position=input.position;_Normal=input.normal;_GlobalColor=input.color;_BoneWeight=input.weights;_BoneIndices=input.indices;'
  for a,b in(('@@ VERTEX ATTRIBUTES @@',attrs),('@@ VERTEX OUTPUT @@',outputs),('@@ MAIN PROLOGUE @@',prologue)):assert s.count(a)==1;s=s.replace(a,b)
  encoded=s.encode();dest=out/(name+'.hlsl');dest.write_bytes(encoded);buffer=C.create_string_buffer(encoded);code=C.c_void_p();error=C.c_void_p();hr=compile(buffer,len(encoded),name.encode(),None,None,b'main',b'vs_5_0',0,0,C.byref(code),C.byref(error));errorBytes=blob_bytes(error)if error else b'';(out/(name+'.compiler.txt')).write_bytes(errorBytes);release(error);assert hr==0,(name,hr,errorBytes.decode('utf8','replace'));bytecode=blob_bytes(code);assembly=C.c_void_p();compiled=C.create_string_buffer(bytecode);assert dis(compiled,len(bytecode),0,None,C.byref(assembly))==0;text=blob_bytes(assembly);release(assembly);release(code);(out/(name+'.dxbc')).write_bytes(bytecode);(out/(name+'.asm.txt')).write_bytes(text);m=re.search(rb'// approximately (\d+) instruction slots used',text,re.I);assert m,text[-1000:];temps=re.search(rb'dcl_temps (\d+)',text)
  rows.append({'variant':name,'actualANGLETranslatedCoreSHA256':sha(raw),'testWrappedHLSLSHA256':sha(encoded),'DXBCSHA256':sha(bytecode),'DXBCBytes':len(bytecode),'assemblySHA256':sha(text),'instructionSlots':int(m.group(1)),'temporaryRegisters':int(temps.group(1))if temps else 0,'compilerWarnings':errorBytes.decode('utf8','replace')})
 report={'schema':'rrp-skin-normal-DXBC-compiled-cost-estimate-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'variants':rows,'slotIncrease':rows[1]['instructionSlots']-rows[0]['instructionSlots'],'slotRatio':rows[1]['instructionSlots']/rows[0]['instructionSlots'],'compilerDLLSHA256':sha(Path('C:/Windows/System32/D3DCompiler_47.dll').read_bytes()),'sourceSHA256':sha(Path(__file__).read_bytes()),'target':'vs_5_0','compileFlags':0,'physicalARMGPUInstructionsMeasured':False,'GPUTimingMeasured':False,'FPSMeasured':False,'limits':['ActualANGLEtranslatedvertexcore with common explicit test attribute/output wrappers compiled tohostDXBC; wrapper is not the final linkedANGLErasterlayout.','Staticinstruction slots include bothbranches; they are not dynamicexecuted instruction count or ARM/Mali/Adreno ISA.','Additional cost is vertex-only; unchanged fragment source is not recompiled by this cost check.','No performance/heat/battery/FPS claim follows from DXBCslotratio.'],'docs':['https://learn.microsoft.com/en-us/windows/win32/api/d3dcompiler/nf-d3dcompiler-d3dcompile','https://learn.microsoft.com/en-us/windows/win32/api/d3dcompiler/nf-d3dcompiler-d3ddisassemble']};p=R/'dxbc-cost-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'slots':[v['instructionSlots']for v in rows],'temps':[v['temporaryRegisters']for v in rows],'ratio':report['slotRatio']}))
if __name__=='__main__':main()
