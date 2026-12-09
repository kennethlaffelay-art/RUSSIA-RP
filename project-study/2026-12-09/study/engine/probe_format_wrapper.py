"""Finite native wrapper/decoder experiment with valid constant BC blocks.
GL calls are recorded; no GPU/Android/Game, hooks or production data changes.
This standalone wrapper is NOT asserted to be the cache's full queue path.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
SRC=WS/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
s=importlib.util.spec_from_file_location('rrp_morning_vm',SRC);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_WRITE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
GET='_Z27dxtSwizzler_GetNativeFormatv';WRAP='_Z30wrapped_glCompressedTexImage2DjijiiiPKv'
END=0x3f00000;STACK=0x3800000;INPUT=0x2100000;HEAP=0x2400000
PINS={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
def sha(b):return hashlib.sha256(b).hexdigest()
class VM:
 def __init__(self,data,is64):
  self.is64=is64;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if is64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
  self.u.mem_map(0,0x4000000);self.e=base.load(self.u,data,0);self.word='<Q'if is64 else'<I';self.ps=8 if is64 else 4
  self.regs=[getattr(a64,'UC_ARM64_REG_X'+str(i))for i in range(8)]if is64 else[getattr(a32,'UC_ARM_REG_R'+str(i))for i in range(4)]
  self.sp=a64.UC_ARM64_REG_SP if is64 else a32.UC_ARM_REG_SP;self.lr=a64.UC_ARM64_REG_X30 if is64 else a32.UC_ARM_REG_LR;self.pc=a64.UC_ARM64_REG_PC if is64 else a32.UC_ARM_REG_PC
  if not is64:self.u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);self.u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
  self.external={};self.heap=HEAP;self.alloc={};self.events=[];self.writes=[]
  for index,sym in enumerate(self.e.symbols):
   if sym['name']and not sym['section']:self.external[0x1000000+16*index]=sym['name']
  for section in self.e.sections:
   if section['type']not in(4,9):continue
   for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
    slot,info=struct.unpack_from('<QQ'if is64 else'<II',data,off);index=info>>(32 if is64 else 8);typ=info&((1<<(32 if is64 else 8))-1)
    if typ in((1025,1026)if is64 else(21,22))and index<len(self.e.symbols)and not self.e.symbols[index]['section']:
     self.u.mem_write(slot,struct.pack(self.word,0x1000000+16*index))
  self.u.hook_add(UC_HOOK_CODE,self.hook);self.u.hook_add(UC_HOOK_MEM_WRITE,self.write)
 def write(self,u,access,address,size,value,user):
  if address<0x1000000:self.writes.append((address,size,value))
 def arg(self,index):
  if index<len(self.regs):return self.u.reg_read(self.regs[index])
  return struct.unpack(self.word,bytes(self.u.mem_read(self.u.reg_read(self.sp)+(index-len(self.regs))*self.ps,self.ps)))[0]
 def ret(self,value=0):self.u.reg_write(self.regs[0],value);self.u.reg_write(self.pc,self.u.reg_read(self.lr))
 def hook(self,u,pc,size,user):
  name=self.external.get(pc)
  if not name:return
  if name in('malloc','_Znwm','_Znwj','_Znam','_Znaj','calloc'):
   n=self.arg(0)*(self.arg(1)if name=='calloc'else 1);assert 0<n<=2*1024**2
   ptr=(self.heap+15)&~15;self.heap=ptr+n+16;assert self.heap<0x3000000
   u.mem_write(ptr,bytes(n));self.alloc[ptr]=n;self.ret(ptr);return
  if name in('free','_ZdlPv','_ZdaPv'):
   assert self.arg(0)==0 or self.arg(0)in self.alloc;self.ret();return
  if name in('memcpy','memmove','__aeabi_memcpy','__aeabi_memcpy4','__aeabi_memcpy8'):
   dst,src,n=[self.arg(i)for i in range(3)];assert n<=2*1024**2;u.mem_write(dst,bytes(u.mem_read(src,n)));self.ret(dst);return
  if name=='memset':
   dst,value,n=[self.arg(i)for i in range(3)];assert n<=2*1024**2;u.mem_write(dst,bytes([value&255])*n);self.ret(dst);return
  if name in('__aeabi_uidiv','__aeabi_uidivmod'):
   dividend,divisor=self.arg(0),self.arg(1);assert divisor!=0
   quotient,remainder=divmod(dividend,divisor)
   if name.endswith('mod'):u.reg_write(self.regs[1],remainder)
   self.ret(quotient);return
  if name=='glCompressedTexImage2D':
   args=[self.arg(i)for i in range(8)];assert 0<args[6]<=2*1024**2
   raw=bytes(u.mem_read(args[7],args[6]));self.events.append({'API':name,'args':args[:7],'bytes':len(raw),'sha256':sha(raw),'payloadHex':raw.hex()if len(raw)<=128 else None});self.ret();return
  if name=='glTexImage2D':
   args=[self.arg(i)for i in range(9)];assert args[7]in(0x8363,0x8033,0x8034)
   n=args[3]*args[4]*2;assert 0<n<=2*1024**2;raw=bytes(u.mem_read(args[8],n))
   self.events.append({'API':name,'args':args[:8],'bytes':n,'sha256':sha(raw),'payloadHex':raw.hex()if n<=128 else None});self.ret();return
  raise RuntimeError('Unmodelled external API: '+name)
 def call(self,name,args):
  if not self.is64:self.u.reg_write(a32.UC_ARM_REG_CPSR,0x30)
  self.u.reg_write(self.sp,STACK);self.u.mem_write(STACK,bytes(256))
  for i,value in enumerate(args):
   if i<len(self.regs):self.u.reg_write(self.regs[i],value)
   else:self.u.mem_write(STACK+(i-len(self.regs))*self.ps,struct.pack(self.word,value))
  self.u.reg_write(self.lr,END|(0 if self.is64 else 1));self.u.emu_start(self.e.by_name[name]['address'],END,count=1000000)
  assert self.u.reg_read(self.pc)==END,'Native instruction bound reached'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='wrapper-probe-v1.json');a=ap.parse_args();target=OUT/a.output
 assert target.parent.resolve()==OUT.resolve()and target.suffix=='.json'and not target.exists()
 report={'schema':'rrp-morning-native-format-wrapper-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','GameProcessExecuted':False,'GLDriverExecuted':False,'nativeCodePatched':False,'VMBytesPerABI':0x4000000,'ABIs':{},'explicitStubs':['bounded allocator/free and memcpy/memmove/memset','GL upload API argument/data recording'],'limits':['Standalone wrapped GL upload boundary only; CreateRaster/queue caller path is a separate investigation.','Synthetic RQCaps bits, native format mode, constant valid4x4 compressed blocks and no actual driver/context.','No real Mali/Adreno or Game/phone compatibility claim.']}
 try:
  with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
   for abi in PINS:
    raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==PINS[abi];vm=VM(raw,abi=='arm64-v8a');caps=vm.e.by_name['RQCaps']['address'];rows=[]
    vm.u.mem_write(caps,bytes(16));vm.call(GET,[])
    mode_writes=[r for r in vm.writes if r[1]==4];assert len(mode_writes)==1;mode=mode_writes[0][0]
    for label,flags,expected in [('DXT',(1,0),0),('ATC',(0,1),1),('RAW16',(0,0),3),('DXT-preferred',(1,1),0)]:
     vm.u.mem_write(caps+3,bytes(flags));vm.call(GET,[]);actual=struct.unpack('<I',bytes(vm.u.mem_read(mode,4)))[0];assert actual==expected
     for kind,fmt,block in [('opaque',0x83f0,struct.pack('<HHI',0x7bef,0x7bef,0)),('onebit-alpha',0x83f1,struct.pack('<HHI',0,0xffff,0xffffffff)),('BC3-opaque',0x83f3,bytes((255,0))+bytes(6)+struct.pack('<HHI',0x07e0,0x07e0,0))]:
      vm.events=[];vm.u.mem_write(mode,struct.pack('<I',4));vm.u.mem_write(INPUT,block);vm.call(WRAP,[0xde1,0,fmt,4,4,len(block),INPUT])
      assert len(vm.events)==1;event=vm.events[0];selected=struct.unpack('<I',bytes(vm.u.mem_read(mode,4)))[0];assert selected==expected
      assert event['API']==('glTexImage2D'if expected==3 else'glCompressedTexImage2D')
      if expected==0:assert event['sha256']==sha(block)and event['args'][2]==fmt
      rows.append({'capabilityCase':label,'inputKind':kind,'inputFormat':hex(fmt),'nativeMode':selected,'inputSHA256':sha(block),'inputBytesMutated':bytes(vm.u.mem_read(INPUT,len(block)))!=block,'GL':event,'passed':True})
    report['ABIs'][abi]={'GameSHA256':sha(raw),'modeStorageAddress':hex(mode),'cases':rows,'caseCount':len(rows),'passed':True}
  report['status']='passed'
 except Exception as error:report['failure']={'type':type(error).__name__,'message':str(error)[:1500]}
 report['scriptSHA256']=sha(Path(__file__).read_bytes());report['ELFLoaderSHA256']=sha(SRC.read_bytes())
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':report['status'],'ABIs':{k:v['caseCount']for k,v in report['ABIs'].items()},'failure':report.get('failure')}),flush=True)
 return 0 if report['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
