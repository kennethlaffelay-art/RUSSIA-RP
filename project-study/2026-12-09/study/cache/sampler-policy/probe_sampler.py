"""Finite actual sampler setters and consumers with explicit GL recording stubs.
No host native code, GL driver, Android, threads, hooks or production writes.
SetMipMode was qualified in the frozen sampler transport receipt and is not rerun.
"""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,struct,zipfile,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_inputs',OUT/'inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
ANISO=b.SET[0];WRAP=b.SET[1];AC='_Z25RQ_Command_rqTextureAnisoRPc';WC='_Z24RQ_Command_rqTextureWrapRPc'
class VM:
 def __init__(self,data):
  self.data=data;self.u,self.e=b.chain.capture.machine(data);b.chain.finish_absolute_relocations(self.u,self.e,data);self.is64=self.e.bits==64;self.ps=8 if self.is64 else 4;self.pf='<Q'if self.is64 else'<I'
  self.regs=[getattr(b.chain,'UC_ARM64_REG_X'+str(i))for i in range(8)]if self.is64 else[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3];self.pc,self.lr,self.sp=(UC_ARM64_REG_PC,UC_ARM64_REG_X30,UC_ARM64_REG_SP)if self.is64 else(UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP)
  self.ext={0x1000000+16*i:r['name']for i,r in enumerate(self.e.symbols)if not r['section']and r['name']};self.events=[];self.maxaniso=16
  self.queue=0x3000000;self.buf=0x3100000;self.tex=0x3200000;self.holder=0x3300000;self.end,self.pub,self.prod,self.mode=(0x400,0x418,0x420,0x3e8)if self.is64 else(0x264,0x270,0x274,0x258)
  self.wrapoff,self.anisooff,self.glid=(0x18,0x24,0x30)if self.is64 else(0x14,0x20,0x28)
  self.u.hook_add(UC_HOOK_CODE,self.hook)
 def pput(self,a,v):self.u.mem_write(a,struct.pack(self.pf,v))
 def pget(self,a):return struct.unpack(self.pf,bytes(self.u.mem_read(a,self.ps)))[0]
 def arg(self,i):return self.u.reg_read(self.regs[i])
 def ret(self):self.u.reg_write(self.pc,self.u.reg_read(self.lr))
 def hook(self,u,pc,n,_):
  name=self.ext.get(pc&~1)
  if not name:return
  if name in('glActiveTexture','glBindTexture','glTexParameteri'):
   count=1 if name=='glActiveTexture'else 2 if name=='glBindTexture'else 3
   self.events.append(dict(API=name,args=[hex(self.arg(i))for i in range(count)],returnPC=hex(u.reg_read(self.lr))));self.ret();return
  if name=='glTexParameterf':
   bits=u.reg_read(UC_ARM64_REG_S0)if self.is64 else self.arg(2)
   self.events.append(dict(API=name,target=hex(self.arg(0)),pname=hex(self.arg(1)),value=struct.unpack('<f',struct.pack('<I',bits))[0],returnPC=hex(u.reg_read(self.lr))));self.ret();return
  if name=='glGetIntegerv':
   assert self.arg(0)==0x84ff
   u.mem_write(self.arg(1),struct.pack('<i',self.maxaniso));self.events.append(dict(API=name,pname=hex(self.arg(0)),fixtureValue=self.maxaniso,returnPC=hex(u.reg_read(self.lr))));self.ret();return
  raise AssertionError(('Unmodeled external',name,hex(pc)))
 def call(self,name,args):
  self.events=[];self.u.reg_write(self.sp,0x4000000);self.u.reg_write(self.lr,0x7000000)
  for i,v in enumerate(args):self.u.reg_write(self.regs[i],v)
  a=self.e.by_name[name]['address']if isinstance(name,str)else name
  self.u.emu_start(a,0x7000000,count=20000);assert self.u.reg_read(self.pc)==0x7000000,(name,hex(self.u.reg_read(self.pc)))
  return list(self.events)
 def reset(self,cap=1,quality=3,maxaniso=16):
  u=self.u;u.mem_write(self.queue,b'\0'*0x1000);self.pput(self.e.by_name['renderQueue']['address'],self.queue)
  for off,val in((self.end,self.buf+1024*1024),(self.pub,self.buf),(self.prod,self.buf)):self.pput(self.queue+off,val)
  u.mem_write(self.queue+self.mode,b'\1\0');u.mem_write(self.tex,b'\0'*128);u.mem_write(self.tex+self.glid,struct.pack('<I',77))
  u.mem_write(self.e.by_name['RQCaps']['address']+7,bytes([cap]));u.mem_write(self.e.by_name['_ZN14MobileSettings8settingsE']['address']+(0x128 if self.is64 else 0xe8),struct.pack('<I',quality));self.maxaniso=maxaniso
  # Cache sentinels are outside valid values, so first legitimate state is emitted.
  u.mem_write(self.tex+self.wrapoff,struct.pack('<II',0xffffffff,0xffffffff));u.mem_write(self.tex+self.anisooff,struct.pack('<I',0xffffffff))
 def consume(self,consumer,expected,bodybytes):
  pending=self.pget(self.queue+self.prod);raw=bytes(self.u.mem_read(self.buf,pending-self.buf));assert struct.unpack_from('<I',raw)[0]==expected
  assert pending-self.buf==4+bodybytes,(expected,len(raw),bodybytes)
  self.pput(self.holder,self.buf+4);events=self.call(consumer,[self.holder]);assert self.pget(self.holder)==pending
  return {'command':hex(expected),'packedBodyHex':raw[4:].hex(),'producerBytes':len(raw),'consumerAdvancedExactBody':True,'GLRecording':events}
def run(data):
 p=VM(data);u=p.u;rows=[]
 for s,t in((0,0),(0,1),(1,0),(1,1)):
  p.reset();p.call(WRAP,[p.tex,s,t]);row=p.consume(WC,0x15,p.ps+8);row.update(kind='wrap-owner-to-consumer',requestedS=s,requestedT=t)
  writes=[x for x in row['GLRecording']if x['API']=='glTexParameteri'];assert[(int(x['args'][1],16),int(x['args'][2],16))for x in writes]==[(0x2802,0x2901 if s==0 else 0x812f),(0x2803,0x2901 if t==0 else 0x812f)]
  old=p.pget(p.queue+p.prod);p.call(WRAP,[p.tex,s,t]);assert p.pget(p.queue+p.prod)==old;row['repeatSameStateEmitsNoCommand']=True;rows.append(row)
 for mode in(0,1):
  p.reset(cap=0);p.call(ANISO,[p.tex,mode]);assert p.pget(p.queue+p.prod)==p.buf and struct.unpack('<I',bytes(u.mem_read(p.tex+p.anisooff,4)))[0]==mode
  rows.append(dict(kind='aniso-capability-zero',requestedMode=mode,cacheUpdated=True,noQueueCommand=True))
 for mode in(0,1):
  for quality in(0,1,2,3):
   for maxaniso in(2,4,8,16):
    p.reset(quality=quality,maxaniso=maxaniso);p.call(ANISO,[p.tex,mode]);row=p.consume(AC,0x17,p.ps+4)
    writes=[x for x in row['GLRecording']if x['API']=='glTexParameterf'];queries=[x for x in row['GLRecording']if x['API']=='glGetIntegerv'];expected=2.0 if mode==0 else float(min(maxaniso,8 if quality==2 else 16))if quality in(2,3)and maxaniso>4 else 4.0
    assert len(writes)==1 and writes[0]['value']==expected,(mode,quality,maxaniso,writes,expected)
    assert bool(queries)==(mode==1 and quality in(2,3))
    old=p.pget(p.queue+p.prod);p.call(ANISO,[p.tex,mode]);assert p.pget(p.queue+p.prod)==old
    row.update(kind='aniso-owner-through-actual-legacy-gate',requestedMode=mode,fixtureGraphicsLevel=quality,fixtureMaxAnisotropy=maxaniso,expectedNativeRequest=expected,repeatSameStateEmitsNoCommand=True);rows.append(row)
 return rows
def main():
 result=dict(schema='rrp-sampler-wrap-aniso-native-fixtures-v1',createdUTC=datetime.now(timezone.utc).isoformat(),status='passed',GLDriverOrAndroidGameExecuted=False,nativeHostLibraryLoaded=False,actualQueueThreadsExecuted=False,ABIs={})
 with zipfile.ZipFile(b.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert b.sha(data)==pin;rows=run(data);b.save('cases-'+abi+'-v1.json',dict(GameSHA256=pin,cases=rows));result['ABIs'][abi]=dict(GameSHA256=pin,cases=len(rows),ownerToGLCases=sum('GLRecording'in x for x in rows));print(abi,len(rows),flush=True)
 result['limits']=['Unchanged native setters, queue memory publication, consumers and legacy anisotropy gate execute only in fresh Unicorn guest memory. GL calls are recording stubs, not a driver.','Queue fixture is 1 MiB, asynchronous mode1, mutex disabled and ample unused space. No scheduling, Flush, Process, thread or real-time property is claimed. Earlier sealed queue invariant evidence remains separate.','Graphics setting and max anisotropy are controlled inputs. RQCaps byte7 is deliberately assigned, not queried or claimed as a physical capability.','Each consumer uses native scratch texture unit5 and actual owned texture ID77 in the fixture. The recorder does not prove subsequent draw-unit bindings or any sampler-object state.','SetMipMode and owned sampler core/adapter were already independently qualified in frozen receipts and are not rerun here.','Only valid RQWrapMode0/1 and RQAnisoMode0/1 are tested. Whole RenderWare state orchestration and later external writes are separately scoped.']
 result['dependencies']=[dict(path=p.relative_to(b.WS).as_posix(),sha256=b.sha(p.read_bytes()))for p in(Path(__file__),OUT/'inspect_sampler.py',OUT.parent/'native-upload-chain/probe_chain.py')];b.save('proof-v1.json',result)
if __name__=='__main__':main()
