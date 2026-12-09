"""Current original Game pixel-source alpha controls, both ABIs.
C string formatting/concatenation are explicit bounded models; no compiler/GL.
"""
from pathlib import Path
import importlib.util,re,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_game_leaf',OUT/'probe_state.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p);a=p.a
class VM(p.VM):
 def cstring(self,ptr):
  raw=bytes(self.u.mem_read(ptr,65536));n=raw.find(b'\0');assert 0<=n<65536;return raw[:n].decode('ascii')
 def arg(self,i):
  if i<len(self.regs):return self.u.reg_read(self.regs[i])
  return struct.unpack(self.pf,bytes(self.u.mem_read(self.u.reg_read(self.sp)+(i-len(self.regs))*self.ps,self.ps)))[0]
 def hook(self,u,pc,n,_):
  name=getattr(self,'syms',{}).get(pc&~1)or self.ext.get(pc&~1)
  if name=='_Z13OS_SystemChipv':self.events.append(dict(boundary='OS-chip-recording-stub',value=self.chip));self.retvalue(self.chip);return
  if name=='snprintf':
   dest,cap,ptr=[self.arg(i)for i in range(3)];fmt=self.cstring(ptr);assert 0<cap<=4096
   # These controlled pixel profiles use literal GLSL, no numeric formatting.
   assert '%'not in fmt,repr(fmt)
   raw=fmt.encode();u.mem_write(dest,raw[:cap-1]+b'\0');self.retvalue(len(raw));return
  if name=='strcat':
   text=self.cstring(self.arg(1));assert len(text)<4096;self.pieces.append(text);self.retvalue(self.arg(0));return
  if name=='__aeabi_memclr8':
   dest,n=self.arg(0),self.arg(1);assert 0<n<=4096;u.mem_write(dest,bytes(n));self.ret();return
  if name=='__aeabi_memcpy':
   dest,src,n=[self.arg(i)for i in range(3)];assert 0<n<=4096;u.mem_write(dest,bytes(u.mem_read(src,n)));self.ret();return
  super().hook(u,pc,n,_)
def main():
 result=dict(schema='rrp-current-game-alpha-source-controls-v1',status='passed-bounded-capture',nativeHostOrGameOrGLExecuted=False,ABIs={})
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert a.sha(data)==pin;v=VM(data);u=v.u;rows=[]
   for cap in(0,1):
    for chip in(0,3):
     for flags in(0x42,0x43):
      v.reset();u.mem_write(v.e.by_name['RQCaps']['address']+11,bytes([cap]));v.chip=chip;v.pieces=[];v.phase='builder';v.call('_Z16BuildPixelSourcej',[flags]);src=''.join(v.pieces);assert 100<len(src)<65536
      rows.append(dict(flags=hex(flags),fixtureCaps11_QCOMAlpha=cap,fixtureChip=chip,sourceSHA256=a.sha(src.encode()),source=src,hasDiscard='discard'in src,alphaStatements=[x[-280:]+';'for x in re.sub(r'\s+','',src).split(';')if any(t in x for t in('discard','fcolor.a','gl_FragColor.a','AlphaModulate'))],stateQueryEvents=list(v.events)))
   a.save('game-builder-cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows));result['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows));print(abi,[(x['flags'],x['fixtureCaps11_QCOMAlpha'],x['fixtureChip'],x['hasDiscard'])for x in rows])
 result['limits']=['Original Game pixel generator body executes with bounded literal snprintf and strcat collectors, no stream/parser/driver compilation. Source strings are collected in native append order.','RQCaps11 and cached chip query are explicit controls. This does not show actual device capabilities or library/hook selection.','These are the original Game generator outputs before its existing later source rewriter and owned material-link stage. MP generator has a separate source witness; do not exchange the two.','Only flags0x42/0x43, chips0/3 and cap11 0/1 are qualified. All active pipeline/alpha combinations remain outside this bounded source capture.'];result['source']=a.pin(Path(__file__));a.save('game-builder-proof-v1.json',result)
if __name__=='__main__':main()
