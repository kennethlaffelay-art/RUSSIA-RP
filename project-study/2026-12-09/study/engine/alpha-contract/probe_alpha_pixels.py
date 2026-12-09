"""New spatial alpha controls through actual RQ mip consumer and native fallback.
Only4x4 valid BC inputs; reuse unchanged bounded allocator/GL recorder helpers.
No cache/DFF parse, native host loading, platform, driver or real queue thread.
"""
from pathlib import Path
import importlib.util,json,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_inputs_pixels',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
origin=a.ROOT/'engine/probe_format_wrapper.py';s=importlib.util.spec_from_file_location('rrp_alpha_wrapper_vm',origin);w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
CONSUMER='_Z23RQ_Command_rqTextureMipRPc';ATC=['_Z18ATCConvertFromDXT1iiPv','_Z19ATCConvertFromDXT1AiiPv','_Z18ATCConvertFromDXT5iiPv']
def bc3alphas(raw):
 x,y=raw[:2];bits=int.from_bytes(raw[2:8],'little');table=[x,y]+([((8-i)*x+(i-1)*y)//7 for i in range(2,8)]if x>y else[((6-i)*x+(i-1)*y)//5 for i in range(2,6)]+[0,255]);return[table[(bits>>(3*i))&7]for i in range(16)]
class VM(w.VM):
 def __init__(self,data,is64):
  super().__init__(data,is64);self.native={x['address']&~1:x['name']for x in self.e.symbols if x['section']and x['name']in ATC};self.leaves=[]
 def hook(self,u,pc,n,_):
  name=getattr(self,'native',{}).get(pc&~1)
  if name:self.leaves.append(dict(symbol=name,width=self.arg(0),height=self.arg(1)));return
  name=self.external.get(pc&~1)
  if name in('glActiveTexture','glBindTexture'):
   self.events.append(dict(API=name,args=[self.arg(i)for i in range(1 if name=='glActiveTexture'else 2)]));self.ret();return
  super().hook(u,pc,n,_)
 def execute(self,rqfmt,block,caps):
  tex,body,holder=0x2000000,0x2010000,0x2020000;u=self.u;u.mem_write(tex,bytes(128));u.mem_write(tex+(8 if self.is64 else 4),struct.pack('<II',4,4));u.mem_write(tex+(0x14 if self.is64 else 0x10),struct.pack('<I',rqfmt));u.mem_write(tex+(0x30 if self.is64 else 0x28),struct.pack('<I',99))
  prefix=struct.pack(self.word,tex)+struct.pack('<III',0,len(block),1);payload=(body+len(prefix)+self.ps-1)&~(self.ps-1);u.mem_write(body,prefix+bytes(payload-body-len(prefix))+block);u.mem_write(holder,struct.pack(self.word,body));u.mem_write(self.e.by_name['RQCaps']['address'],bytes(16));u.mem_write(self.e.by_name['RQCaps']['address']+3,bytes(caps))
  mode=0x852120 if self.is64 else 0x67a0ec;u.mem_write(mode,struct.pack('<I',4));self.events=[];self.leaves=[];self.call(CONSUMER,[holder]);uploads=[x for x in self.events if x['API']in('glTexImage2D','glCompressedTexImage2D')];assert len(uploads)==1
  end=struct.unpack(self.word,bytes(u.mem_read(holder,self.ps)))[0];assert end==payload+len(block)
  return uploads[0],list(self.leaves),bytes(u.mem_read(payload,len(block)))
def controls():
 indices=[0,3]*8;bits=sum(v<<(2*i)for i,v in enumerate(indices));bc1=struct.pack('<HHI',0,0xffff,bits)
 color=struct.pack('<HHI',0x7bef,0x7bef,0)
 idx=[i%8 for i in range(16)];alphaidx=sum(v<<(3*i)for i,v in enumerate(idx)).to_bytes(6,'little')
 return [('BC1-RGB-same-selector3-is-opaque',0x83f0,7,bc1,[255]*16),('BC1-RGBA-punchthrough-checker',0x83f1,8,bc1,[0 if x==3 else 255 for x in indices]),('BC3-eight-entry-alpha-ramp',0x83f3,10,bytes((255,0))+alphaidx+color,None),('BC3-six-entry-plus-zero-full-alpha',0x83f3,10,bytes((40,180))+alphaidx+color,None)]
def decode_event_alpha(event):
 raw=bytes.fromhex(event['payloadHex'])
 if event['API']=='glTexImage2D':
  typ=event['args'][7];words=struct.unpack('<16H',raw)
  return ([255]*16 if typ==0x8363 else[(v&1)*255 for v in words]if typ==0x8034 else[(v&15)*17 for v in words]),hex(typ)
 fmt=event['args'][2]
 if fmt in(0x83f0,0x8c92):return[255]*16,hex(fmt)
 if fmt==0x8c93:
  bits=int.from_bytes(raw[:8],'little');return[((bits>>(4*i))&15)*17 for i in range(16)],hex(fmt)
 if fmt in(0x83f3,0x87ee):return bc3alphas(raw),hex(fmt)
 if fmt==0x83f1:
  c0,c1,bits=struct.unpack('<HHI',raw);return[0 if c0<=c1 and((bits>>(2*i))&3)==3 else 255 for i in range(16)],hex(fmt)
 raise AssertionError(('Unqualified alpha output enum',hex(fmt)))
def main():
 report=dict(schema='rrp-native-rq-spatial-alpha-controls-v1',status='passed',nativeHostOrGameOrGLExecuted=False,ABIs={},VMHelperOrigin=a.pin(origin))
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert a.sha(data)==pin;p=VM(data,abi=='arm64-v8a');rows=[]
   for label,glfmt,rqfmt,block,expected in controls():
    expected=expected or bc3alphas(block)
    for path,caps in(('direct-DXT',(1,0)),('actual-RQ-ATC',(0,1)),('actual-RQ-wrapper-RAW16',(0,0))):
     event,leaves,queueAfter=p.execute(rqfmt,block,caps);decoded,fmt=decode_event_alpha(event);quantized=path.endswith('RAW16')and glfmt==0x83f3;oracle=[(v>>4)*17 for v in expected]if quantized else expected
     assert decoded==oracle,(abi,label,path,fmt,expected,decoded,oracle)
     if path=='direct-DXT':assert event['sha256']==a.sha(block)and event['args'][2]==glfmt
     if path=='actual-RQ-ATC':assert len(leaves)==1
     rows.append(dict(label=label,inputGLFormat=hex(glfmt),RQFormat=rqfmt,path=path,controlledCapsDXTATC=caps,inputHex=block.hex(),inputAlpha8=expected,outputAlpha8=decoded,alphaQuantizedTo4Bits=quantized,maxAbsoluteAlphaByteDifference=max(abs(x-y)for x,y in zip(expected,decoded)),GL=event,nativeATCLeaves=leaves,queuedCopyMutated=queueAfter!=block,passScope='Alpha channel only for this4x4 controlled pattern; no RGB spatial/pixel/GPU qualification'))
   a.save('pixel-cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows));report['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows))
 report['limits']=['Unchanged RQ mip consumer executes directly with a controlled packed command and copied4x4 payload. Producer/queue threading are inherited separately and not repeated.','Actual native ATC conversion and RAW16 decoder bodies execute; GL arguments and bytes are captured by explicit recording stubs. No hardware texture decoding or sampling occurs.','Reference BC alpha formulas and packed output alpha extraction are independent small Python oracles, not an image-quality proof. RGB interpolation, alpha-aware mip generation and edge filtering are not qualified here.','Current g23 bank inventory observed83F0/83F3/8363, not83F1. Punch-through is a supported-format controlled witness, not a claim that current active content uses it.','Actual RQ ATC1A path emits RGBA ATC; standalone wrapper ATC behavior has a separate earlier limited witness. Never substitute one path for the other.'];report['source']=a.pin(Path(__file__));a.save('pixel-proof-v1.json',report)
if __name__=='__main__':main()
