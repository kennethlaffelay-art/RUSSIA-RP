"""Finite vehicle preview request prefix; stops before vehicle pool New body.

No vehicle, camera, model, GL or game runtime is created. Only the original
range/alias/pool-slot request construction instructions execute in guest state.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
inspect=load('rrp_vehicle_static',OUT/'inspect_snapshot_render.py');q=inspect.q
vm=load('rrp_vehicle_guest_memory',OUT.parent/'native-ui-thread/probe_snapshot_queue.py')
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R
METHOD='_ZN15CSnapShotHelper21CreateVehicleSnapShotEijP7CVectorfjj'
NET=0x7000000;POOLS=0x7001000;POOL=0x7100000;ROT=0x7200000;TLS=0x7300000;STACK=0x7400000;END=0x7600000
class Fixture(vm.Fixture):
 def __init__(self,e,case):
  self.e=e;self.case=case;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);self.pages=set();self.events=[];self.count=0;self.stopped=False
  self.rel,self.addends,self.imports=inspect.a.addresses(e,e.data);self.sym=e.by_name[METHOD]
  netglobal=e.by_name['pNetGame']['address']
  for slot,name in self.rel.items():
   if name=='pNetGame':self.write(slot,struct.pack('<Q',netglobal))
  self.write(netglobal,struct.pack('<Q',0 if case.get('noNetwork')else NET))
  self.write(NET+0x3d0,struct.pack('<Q',POOLS));self.write(POOLS+8,struct.pack('<Q',0 if case.get('noPool')else POOL))
  flags=bytearray(b'\x01'*2000)
  if not case.get('fullPool'):flags[case.get('freeSlot',1999)]=0
  self.write(POOL+0xbb84,bytes(flags));self.write(ROT,b'\0'*12);self.write(TLS,b'\0'*0x40);self.write(END,b'\x1f\x20\x03\xd5')
  self.u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,self.miss);self.u.hook_add(UC_HOOK_CODE,self.hook)
 def hook(self,u,pc,size,user):
  self.count+=1
  if self.sym['address']<=pc<self.sym['address']+self.sym['size']:return
  n=self.imports.get(pc)
  if n=='_ZN12CVehiclePool3NewEP12_NEW_VEHICLE':
   assert self.arg(0)==POOL
   raw=self.read(self.arg(1),63);slot=struct.unpack_from('<H',raw)[0];model=struct.unpack_from('<I',raw,2)[0]
   self.events.append({'boundary':'CVehiclePool.New-body-not-executed','existingNetworkVehiclePool':hex(self.arg(0)),'requestSlot':slot,'requestModel':model,'request63BytesSHA256':hashlib.sha256(raw).hexdigest()})
   assert slot==self.case.get('freeSlot',1999)
   assert model=={569:537,570:538}.get(self.case['model'],self.case['model'])
   self.stopped=True;u.emu_stop();return
  raise AssertionError(('unexpected execution boundary',self.case['label'],hex(pc),n))
 def run(self):
  for i in range(31):self.u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(i)),0)
  self.write(STACK+0xf000,b'\0'*4096);self.u.reg_write(R.UC_ARM64_REG_SP,STACK+0xff00);self.u.reg_write(R.UC_ARM64_REG_X30,END);self.u.reg_write(R.UC_ARM64_REG_TPIDR_EL0,TLS)
  self.u.reg_write(R.UC_ARM64_REG_X0,0x7201000);self.u.reg_write(R.UC_ARM64_REG_X1,self.case['model']);self.u.reg_write(R.UC_ARM64_REG_X3,ROT)
  at=self.sym['address'];self.page(at);self.u.emu_start(at,END,count=40000)
  expected=400<=self.case['model']<=611 and not any(self.case.get(n)for n in('noNetwork','noPool','fullPool'))
  assert self.stopped==expected
  if not self.stopped:assert self.u.reg_read(R.UC_ARM64_REG_PC)==END and self.arg(0)==0
  return {'fixture':self.case,'events':self.events,'reachedNewRequestBoundary':self.stopped,'mappedBytes':len(self.pages)*4096,'instructionsIncludingRecorders':self.count,'passed':True}
def main():
 v=json.loads((OUT/'snapshot-render-static.json').read_text('utf8'))['libraries']['arm64-v8a/libmultiplayer.so'];path=inspect.W/v['existingELF']['path'];assert q.pin(path)['sha256']==v['sha256']
 cases=[{'label':'first-vehicle-model','model':400},{'label':'usual-vehicle-model','model':411},{'label':'train-alias569','model':569},{'label':'train-alias570','model':570},{'label':'last-vehicle-model','model':611},
 {'label':'below-vehicle-range','model':399},{'label':'above-vehicle-range','model':612},{'label':'no-network-pool-owner','model':411,'noNetwork':True},{'label':'no-vehicle-pool','model':411,'noPool':True},
 {'label':'full-existing-pool','model':411,'fullPool':True},{'label':'only-slot-zero-free','model':411,'freeSlot':0},{'label':'upper-slots-occupied','model':411,'freeSlot':1994}]
 with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:e=q.b.m.ELF(mm);rows=[Fixture(e,c).run()for c in cases]
 r={'schema':'rrp-vehicle-preview-request-prefix-finite-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'arm64-v8a','MPSHA256':v['sha256'],'VehicleOrCameraOrModelOrGLCreated':False,'GameOrAndroidExecuted':False,'cases':rows,'passed':True,
 'limits':['The fixture stops at CVehiclePool.New entry before its body. It does not create/delete a vehicle or execute any game script command, camera, model or render helper.',
 'The existing network/pool/slot flags are synthetic bounded data. The scan does not establish actual pool occupancy, concurrent behavior or successful render after New.',
 'Only model/slot fields and range/alias/owner gating are qualified; the remaining packet bytes are pinned but not assigned undocumented semantic meanings.',
 'ARM32 has separate exact static methods but this prefix fixture executes ARM64 only.'],
 'scriptPin':q.pin(Path(__file__))}
 p=OUT/'vehicle-request-prefix-finite-v1.json';assert not p.exists();p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 print(json.dumps({'cases':len(rows),'maxMappedBytes':max(v['mappedBytes']for v in rows),'maxInstructions':max(v['instructionsIncludingRecorders']for v in rows),'passed':True}))
if __name__=='__main__':main()
