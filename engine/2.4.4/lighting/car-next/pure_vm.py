"""Bounded ARM64 pure-C++ transform runner. No OS/driver calls or native loading."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
LOADER=WS/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
spec=importlib.util.spec_from_file_location('rrp_car_transform_loader',LOADER);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
def sha(b):return hashlib.sha256(b).hexdigest()
class VM:
 def __init__(self):
  raw=(OUT/'car-probe.so').read_bytes();report=json.loads((OUT/'probe-build-report.json').read_text());assert sha(raw)==report['probeSHA256']
  self.u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM);self.u.mem_map(0,0x4000000);self.bias=0x1000000;self.elf=base.load(self.u,raw,self.bias)
  self.heap=0x2000000;self.blocks={};self.allocations=0;self.imports={};self.importCalls={}
  for sec in self.elf.sections:
   if sec['type']not in(4,9):continue
   for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
    slot,info=struct.unpack_from('<QQ',raw,off);index=info>>32
    if index>=len(self.elf.symbols):continue
    sym=self.elf.symbols[index]
    if not sym['section']and sym['name']:
     target=0x3e00000+index*16;self.imports[target]=sym['name'];self.u.mem_write(self.bias+slot,struct.pack('<Q',target))
  self.u.hook_add(UC_HOOK_CODE,self.hook)
 def cstring(self,p):
  b=bytes(self.u.mem_read(p,65536));n=b.find(b'\0');assert 0<=n<65536;return b[:n]
 def ret(self,v=0):
  self.u.reg_write(UC_ARM64_REG_X0,v);self.u.reg_write(UC_ARM64_REG_PC,self.u.reg_read(UC_ARM64_REG_X30))
 def hook(self,uc,pc,size,user):
  name=self.imports.get(pc)
  if not name:return
  self.importCalls[name]=self.importCalls.get(name,0)+1
  a,b,n=[uc.reg_read(r)for r in(UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2)]
  if name=='malloc':
   assert a<=1024*1024;length=(max(a,16)+15)&~15;p=None
   for address,(count,live)in self.blocks.items():
    if not live and count>=length:p=address;self.blocks[address]=(count,True);break
   if p is None:p=self.heap;self.heap+=length;assert self.heap<0x3400000;self.blocks[p]=(length,True)
   uc.mem_write(p,bytes(length));self.allocations+=1;self.ret(p)
  elif name=='free':
   if a:assert a in self.blocks and self.blocks[a][1],('invalid/double free',hex(a));self.blocks[a]=(self.blocks[a][0],False)
   self.ret()
  elif name in('__cxa_atexit','__cxa_finalize'):self.ret()
  elif name in('pthread_mutex_lock','pthread_mutex_unlock'):
   # Single-threaded function-static initialization only; no concurrency proof.
   self.ret()
  elif name=='syscall':
   assert a==178,('only NDK ARM64 __NR_gettid is modeled',a)
   self.ret(1)
  elif name in('memcpy','memmove','__memcpy_chk','__memmove_chk'):
   assert n<=1024*1024
   if name.endswith('_chk'):assert n<=uc.reg_read(UC_ARM64_REG_X3)
   uc.mem_write(a,bytes(uc.mem_read(b,n)));self.ret(a)
  elif name in('memset','__memset_chk'):
   assert n<=1024*1024
   if name.endswith('_chk'):assert n<=uc.reg_read(UC_ARM64_REG_X3)
   uc.mem_write(a,bytes([b&255])*n);self.ret(a)
  elif name=='strlen':self.ret(len(self.cstring(a)))
  elif name=='memcmp':
   assert n<=65536;x,y=bytes(uc.mem_read(a,n)),bytes(uc.mem_read(b,n));self.ret((int(x>y)-int(x<y))&0xffffffff)
  elif name=='memchr':
   assert n<=65536;index=bytes(uc.mem_read(a,n)).find(bytes([b&255]));self.ret(0 if index<0 else a+index)
  elif name in('strcmp','strncmp'):
   x,y=self.cstring(a),self.cstring(b)
   if name=='strncmp':assert n<=65536;x=x[:n];y=y[:n]
   self.ret((int(x>y)-int(x<y))&0xffffffff)
  elif name in('isspace','isalpha','isalnum','isdigit'):
   alpha=65<=a<=90 or 97<=a<=122;digit=48<=a<=57
   self.ret(int({'isspace':a in(9,10,11,12,13,32),'isalpha':alpha,'isalnum':alpha or digit,'isdigit':digit}[name]))
  else:raise RuntimeError('Unmodeled pure-transform import '+name)
 def call(self,name,*args):
  u=self.u;u.reg_write(UC_ARM64_REG_SP,0x3800000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x3700000);u.reg_write(UC_ARM64_REG_X30,0x3f00000)
  for i,arg in enumerate(args):u.reg_write(globals()['UC_ARM64_REG_X'+str(i)],arg)
  u.emu_start(self.bias+self.elf.by_name[name]['address'],0x3f00000,count=30000000)
  assert u.reg_read(UC_ARM64_REG_PC)==0x3f00000;return u.reg_read(UC_ARM64_REG_X0)
 def response(self,p):
  assert p;v,vl,f,fl,r,rl,ready,normal,unchanged,varyings=struct.unpack('<6Q4I',bytes(self.u.mem_read(p,64)))
  assert max(vl,fl,rl)<=65536
  return {'vertex':bytes(self.u.mem_read(v,vl)).decode('ascii'),'fragment':bytes(self.u.mem_read(f,fl)).decode('ascii'),
   'reason':bytes(self.u.mem_read(r,rl)).decode('ascii'),'ready':bool(ready),'normalApplied':bool(normal),'unchangedOnReject':bool(unchanged),'varyings':varyings}
 def known(self,index,budget=8,normal=True):return self.response(self.call('CarKnown',index,budget,int(normal)))
 def source(self,v,f,budget=8,normal=True):
  v=v.encode('ascii')if isinstance(v,str)else v;f=f.encode('ascii')if isinstance(f,str)else f
  assert max(len(v),len(f))<=131000
  self.u.mem_write(0x1700000,v+b'\0');self.u.mem_write(0x1720000,f+b'\0')
  return self.response(self.call('CarProbe',0x1700000,len(v),0x1720000,len(f),budget,int(normal)))
