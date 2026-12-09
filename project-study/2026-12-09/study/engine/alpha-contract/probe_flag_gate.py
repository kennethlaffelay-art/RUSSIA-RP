"""Finite actual alpha shader-state normalization with explicit state-query stubs."""
from pathlib import Path
import importlib.util,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_gate_leaf',OUT/'probe_state.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p);a=p.a
FN='_ZN9EmuShader19EvaluateRenderFlagsEv'
class VM(p.VM):
 def hook(self,u,pc,n,_):
  name=getattr(self,'syms',{}).get(pc&~1)or self.ext.get(pc&~1)
  if name in('_Z16rwIsDepthWriteOnv','_Z21emu_IsAltRenderTargetv','_Z16emu_IsAltDrawingv'):
   value=self.controls[name];self.events.append(dict(boundary='state-query-recording-stub',symbol=name,value=value));self.retvalue(value);return
  super().hook(u,pc,n,_)
def main():
 report=dict(schema='rrp-alpha-shader-flag-normalization-v1',status='passed',nativeHostOrGameOrGLExecuted=False,ABIs={})
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert a.sha(data)==pin;v=VM(data);u=v.u;rows=[]
   for alphaBits in(0,1,0x200,0x201):
    for depth in(0,1):
     for altTarget in(0,1):
      for altDrawing in(0,1):
       v.reset();flags=0x42|alphaBits;u.mem_write(v.e.by_name['curShaderStateFlags']['address'],struct.pack('<I',flags));u.mem_write(v.e.by_name['curEmulatorStateFlags']['address'],struct.pack('<I',0));u.mem_write(v.e.by_name['emu_InternalBlendEnabled']['address'],b'\0');v.controls={'_Z16rwIsDepthWriteOnv':depth,'_Z21emu_IsAltRenderTargetv':altTarget,'_Z16emu_IsAltDrawingv':altDrawing};v.call(FN,[0]);after=struct.unpack('<I',bytes(u.mem_read(v.e.by_name['curShaderStateFlags']['address'],4)))[0]
       expected0=bool(alphaBits&1)and(bool(alphaBits&0x200)or(bool(depth)and(not altTarget or bool(altDrawing))));expected9=bool(alphaBits&0x200)and bool(alphaBits&1)
       assert bool(after&1)==expected0 and bool(after&0x200)==expected9,(abi,alphaBits,depth,altTarget,altDrawing,hex(after));assert v.pget(v.queue+v.prod)==v.buf
       rows.append(dict(inputFlags=hex(flags),fixtureDepthWrite=depth,fixtureAltRenderTarget=altTarget,fixtureAltDrawing=altDrawing,outputFlags=hex(after),bit0After=bool(after&1),bit9After=bool(after&0x200),calls=list(v.events)))
   a.save('flag-cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows));report['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows))
 report['limits']=['Unchanged EvaluateRenderFlags only; three state-query functions are explicit controlled stubs. It does not execute actual scene/offscreen passes or depth state production.','Baseline0x42 plus flags0/9 is a valid controlled source-state word; other emulator flags are zero and the queue is an unused valid1MiB fixture. No graphics thread or draw is run.','Bit0 is tied to a controlled MP discard-text witness separately. Bit9 is left as a numeric selector condition; its complete semantic name and all writers are not inferred.','The result proves that requested alpha-related bits can be normalized according to depth/alternate-target answers; it does not identify the flags used for current94 models.'];report['source']=a.pin(Path(__file__));a.save('flag-proof-v1.json',report)
if __name__=='__main__':main()
