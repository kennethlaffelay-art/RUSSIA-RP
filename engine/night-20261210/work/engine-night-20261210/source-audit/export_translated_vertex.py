"""Capture actual ANGLE translated vertex text for bounded cost inspection."""
from pathlib import Path
import ctypes as C,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'test_skin_gpu_v2.py';s=importlib.util.spec_from_file_location('rrp_skin_cost_gpu',parent);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.gl.Renderer();result=[]
 try:
  assert 'GL_ANGLE_translated_shader_source'in r.c.extensions.split();get=r.c.fn('glGetTranslatedShaderSourceANGLE',None,[C.c_uint,C.c_int,C.POINTER(C.c_int),C.c_char_p])
  out=R/'translated';out.mkdir(exist_ok=False)
  for label,folder in(('current','current'),('candidate-v2','proposed-v2')):
   p=R/folder/'0-candidate.vertex.glsl';b=p.read_bytes();shader=r.shader(0x8b31,b);n=C.c_int();r.call('glGetShaderiv',shader,0x93a0,C.byref(n));assert 0<n.value<256*1024;buf=C.create_string_buffer(n.value);length=C.c_int();get(shader,len(buf),C.byref(length),buf);h=buf.raw[:length.value];assert h;dest=out/(label+'.hlsl');dest.write_bytes(h);r.call('glDeleteShader',shader);result.append({'variant':label,'sourceSHA256':sha(b),'translatedSHA256':sha(h),'bytes':len(h),'path':dest.relative_to(W).as_posix()})
  report={'schema':'rrp-skin-actual-ANGLE-translated-source-v1','actualGLVersion':r.c.version,'renderer':r.c.renderer,'profiles':result,'actualMachineInstructionCount':False,'runtimeChanged':False,'sourceSHA256':sha(Path(__file__).read_bytes()),'specURL':'https://chromium.googlesource.com/angle/angle/+/refs/heads/chromium/7538/extensions/ANGLE_translated_shader_source.txt'}
 finally:r.close()
 p=R/'translated-source-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
