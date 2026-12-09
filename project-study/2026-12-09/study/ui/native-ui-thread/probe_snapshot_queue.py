"""Finite ARM64 snapshot ownership/callback fixture, no rendering or JNI runtime.

Original queue, IsStillWanted, ReportCancelled, ReportFailed, SetToImageView
instructions run. Java calls, render/model input, mutexes and conversion are
explicit recording boundaries. No game/GL driver/native process is loaded.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_ui_native',OUT/'inspect_native_ui.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
a=q.load('rrp_snapshot_annotator',OUT.parent/'bootstrap/annotate_bootstrap.py')
sys.path.insert(0,str(q.W/'work/render-upgrade-20261207/materials/toolchain'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R
ADD='Java_com_wn_blackrussia_game_ui_util_EntitySnaps_nativeAddToQueue'
PROCESS='_ZN16SnapShotsWrapper7ProcessEv'
HELPERS=('_ZN16SnapShotsWrapper14SetToImageViewEP11_jbyteArrayiiP8_jobjectl','_ZN16SnapShotsWrapper13IsStillWantedEP8_jobjectl','_ZN16SnapShotsWrapper15ReportCancelledEl','_ZN16SnapShotsWrapper12ReportFailedEl')
WRAPPERS=('_ZN7_JNIEnv20CallStaticVoidMethodEP7_jclassP10_jmethodIDz','_ZN7_JNIEnv23CallStaticBooleanMethodEP7_jclassP10_jmethodIDz')
ENV=0x7000000;ENVT=0x7001000;IMAGE=0x7100000;GLOBAL=0x7101000;CLAZZ=0x7102000;BLOCK=0x7200000;MAP=0x7202000;TEXTURE=0x7300000;ARRAY=0x7301000;MODEL=0x7302000;STACK=0x7400000;TLS=0x7500000;END=0x7600000
KEY=0x1122334455667788
class Fixture:
 def __init__(self,e,case):
  self.e=e;self.case=case;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);self.pages=set();self.events=[];self.count=0;self.methods={};self.guards=[]
  self.rel,self.addends,self.imports=a.addresses(e,e.data)
  self.actual={n:e.by_name[n]for n in(ADD,PROCESS)+HELPERS+WRAPPERS}
  self.ranges=[(v['address'],v['address']+v['size'])for v in self.actual.values()]
  self.q=e.by_name['_ZN16SnapShotsWrapper5queueE']['address']
  for slot,name in self.rel.items():
   if name in ('_ZN16SnapShotsWrapper5queueE','_ZN16SnapShotsWrapper10queueMutexE','_ZN16SnapShotsWrapper5clazzE','pSnapShotHelper','_ZN10CModelInfo16ms_modelInfoPtrsE','_ZN10CStreaming16ms_aInfoForModelE','_ZN10CStreaming16ms_bSnapshotModeE'):
    self.write(slot,struct.pack('<Q',e.by_name[name]['address']))
   elif name=='RwTextureDestroy':self.write(slot,struct.pack('<Q',0x7700800));self.write(0x7700800,struct.pack('<Q',0x7700900))
  self.write(e.by_name['_ZN16SnapShotsWrapper5clazzE']['address'],struct.pack('<Q',0 if case.get('noClass')else CLAZZ))
  self.write(e.by_name['pSnapShotHelper']['address'],struct.pack('<Q',0 if case.get('noHelper')else 0x7103000))
  self.write(ENV,struct.pack('<Q',ENVT))
  self.jni={0x7700000:'NewGlobalRef',0x7700100:'DeleteGlobalRef',0x7700200:'DeleteLocalRef',0x7700300:'GetStaticMethodID',0x7700400:'CallStaticVoidMethodV',0x7700500:'CallStaticBooleanMethodV'}
  for idx,at in ((21,0x7700000),(22,0x7700100),(23,0x7700200),(113,0x7700300),(142,0x7700400),(118,0x7700500)):self.write(ENVT+idx*8,struct.pack('<Q',at))
  self.write(MAP,struct.pack('<Q',BLOCK));self.write(self.q,struct.pack('<QQQQQQ',MAP,MAP,MAP+8,MAP+8,0,case.get('queueCount',1)))
  for i in range(case.get('queueCount',1)):
   oldref=GLOBAL+0x100+i*8 if case.get('add')else GLOBAL+i*8
   row=struct.pack('<Qii4fiiQII',oldref,case.get('model',1),case.get('type',0),0.,0.,0.,1.,-1,-1,KEY+i,case.get('missingAttempts',0),case.get('readyAttempts',8))
   assert len(row)==56;self.write(BLOCK+i*56,row)
  self.write(e.by_name['_ZN10CModelInfo16ms_modelInfoPtrsE']['address']+8,struct.pack('<Q',MODEL))
  self.write(MODEL,b'\0'*0x40);self.write(MODEL+0x24,struct.pack('<h',-1));self.write(MODEL+0x30,struct.pack('<Q',0x7104000))
  info=e.by_name['_ZN10CStreaming16ms_aInfoForModelE']['address']+20
  self.write(info+12,struct.pack('<I',1));self.write(info+16,b'\x01')
  self.write(TEXTURE,b'\0'*0x80)
  self.u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,self.miss)
  self.u.hook_add(UC_HOOK_CODE,self.hook)
 def page(self,addr):
  addr&=~4095
  if addr in self.pages:return
  assert len(self.pages)<96,'bounded mapped pages'
  self.u.mem_map(addr,4096);self.pages.add(addr)
  for sec in self.e.sections:
   if sec['type']==8:continue
   lo=max(addr,sec['address']);hi=min(addr+4096,sec['address']+sec['size'])
   if lo<hi:
    at=sec['offset']+lo-sec['address'];self.u.mem_write(lo,bytes(self.e.data[at:at+hi-lo]))
 def write(self,addr,data):
  for at in range(addr&~4095,(addr+len(data)+4095)&~4095,4096):self.page(at)
  self.u.mem_write(addr,data)
 def read(self,addr,size):
  for at in range(addr&~4095,(addr+size+4095)&~4095,4096):self.page(at)
  return bytes(self.u.mem_read(addr,size))
 def miss(self,u,access,addr,size,value,user):
  if not 0x1000<=addr<0x8000000:return False
  for at in range(addr&~4095,(addr+size+4095)&~4095,4096):self.page(at)
  return True
 def arg(self,n):return self.u.reg_read(getattr(R,'UC_ARM64_REG_X'+str(n)))
 def ret(self,v=0):self.u.reg_write(R.UC_ARM64_REG_X0,v);self.u.reg_write(R.UC_ARM64_REG_PC,self.arg(30))
 def cstr(self,addr):
  out=bytearray()
  for i in range(256):
   c=self.read(addr+i,1)[0]
   if not c:return out.decode('utf8',errors='replace')
   out.append(c)
  raise AssertionError('bounded C string')
 def hook(self,u,pc,size,user):
  self.count+=1;n=self.imports.get(pc);jn=self.jni.get(pc)
  if jn:
   assert self.arg(0)==ENV
   if jn=='NewGlobalRef':
    assert self.arg(1)==IMAGE;self.events.append({'boundary':'JNIEnv.NewGlobalRef','input':'fixture ImageView local ref','output':'distinct fixture global ref'});self.ret(GLOBAL);return
   if jn in('DeleteGlobalRef','DeleteLocalRef'):
    self.events.append({'boundary':'JNIEnv.'+jn,'reference':hex(self.arg(1))});self.ret();return
   if jn=='GetStaticMethodID':
    assert self.arg(1)==CLAZZ
    name=self.cstr(self.arg(2));sig=self.cstr(self.arg(3));mid=0x7800000+len(self.methods)*16;self.methods[mid]=(name,sig)
    self.events.append({'boundary':'JNIEnv.GetStaticMethodID','method':name,'signature':sig});self.ret(mid);return
   if jn in('CallStaticVoidMethodV','CallStaticBooleanMethodV'):
    assert self.arg(1)==CLAZZ
    name,sig=self.methods[self.arg(2)]
    stack,grtop,vrtop,groff,vroff=struct.unpack('<QQQii',self.read(self.arg(3),32))
    assert groff==-40 and vroff==-128
    args=[struct.unpack('<Q',self.read(grtop+groff+i*8,8))[0]for i in range(5)]
    event={'boundary':'JNIEnv.'+jn,'method':name,'signature':sig,'actualNativeVaListDecoded':True}
    if name=='isStillWanted':event.update(imageReference=hex(args[0]),key=hex(args[1]),controlledResult=self.case.get('wanted',True));self.ret(1 if self.case.get('wanted',True)else 0)
    elif name=='setToImageView':event.update(imageReference=hex(args[0]),byteArray=hex(args[1]),width=args[2]&0xffffffff,height=args[3]&0xffffffff,key=hex(args[4]));self.ret()
    else:event.update(key=hex(args[0]));self.ret()
    self.events.append(event);return
  if any(lo<=pc<hi for lo,hi in self.ranges):return
  if n in HELPERS+WRAPPERS:
   self.u.reg_write(R.UC_ARM64_REG_PC,self.actual[n]['address']);return
  if n=='_ZN12CJavaWrapper6GetEnvEv':self.events.append({'boundary':'GetEnv-recording-stub','controlledNonNull':True});self.ret(ENV);return
  if n=='__cxa_guard_acquire':self.guards.append(self.arg(0));self.ret(1);return
  if n=='__cxa_guard_release':self.write(self.arg(0),b'\x01');self.ret();return
  if n in('_ZNSt6__ndk15mutex4lockEv','_ZNSt6__ndk15mutex6unlockEv'):
   self.events.append({'boundary':'mutex-recording-stub','operation':'lock'if'4lock'in n else'unlock'});self.ret();return
  if n=='_ZN16SnapShotsWrapper13ProcessVinylsEv':self.events.append({'boundary':'ProcessVinyls-body-not-executed'});self.ret();return
  if n=='_ZN15CSnapShotHelper20CreateObjectSnapShotEijP7CVectorf':
   self.events.append({'boundary':'CreateObjectSnapShot-body-not-executed','model':self.arg(1),'controlledTexture':not self.case.get('textureNull',False)});self.ret(0 if self.case.get('textureNull')else TEXTURE);return
  if n=='_ZN16SnapShotsWrapper23ConvertTexToBitMapBytesEP9RwTextureRiS2_':
   assert self.arg(0)==TEXTURE
   self.write(self.arg(1),struct.pack('<I',80));self.write(self.arg(2),struct.pack('<I',100))
   self.events.append({'boundary':'ConvertTexToBitMapBytes-body-not-executed','controlledByteArray':not self.case.get('conversionNull',False),'controlledDimensions':[80,100]});self.ret(0 if self.case.get('conversionNull')else ARRAY);return
  if pc==0x7700900:self.events.append({'boundary':'RwTextureDestroy-recording-stub','reference':hex(self.arg(0))});self.ret();return
  if pc==0x20ff74:
   assert self.arg(0)==self.q
   raw=self.read(self.arg(1),56)
   self.events.append({'boundary':'std-deque-reappend-body-not-executed','retainedGlobalRef':hex(struct.unpack_from('<Q',raw)[0]),'missingAttempts':struct.unpack_from('<I',raw,48)[0],'readyAttempts':struct.unpack_from('<I',raw,52)[0]});self.ret();return
  if n=='_Z3LogPKcz':self.events.append({'boundary':'Log-recording-stub','format':self.cstr(self.arg(0))});self.ret();return
  raise AssertionError(('unexpected execution boundary',hex(pc),n))
 def run(self):
  function=ADD if self.case.get('add')else PROCESS
  for i in range(31):self.u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(i)),0)
  self.write(STACK+0xf000,b'\0'*4096);self.write(TLS,b'\0'*0x40);self.write(END,b'\x1f\x20\x03\xd5')
  self.u.reg_write(R.UC_ARM64_REG_TPIDR_EL0,TLS);self.u.reg_write(R.UC_ARM64_REG_SP,STACK+0xff00);self.u.reg_write(R.UC_ARM64_REG_X30,END)
  if function==ADD:
   for i,v in enumerate((ENV,CLAZZ,IMAGE,0,1,0xffffffff,0xffffffff,KEY)):self.u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(i)),v)
  start=self.actual[function]['address'];self.page(start);self.u.emu_start(start,END,count=10000)
  assert self.u.reg_read(R.UC_ARM64_REG_PC)==END,'instruction bound'
  names=[v.get('method')for v in self.events if v['boundary']in('JNIEnv.CallStaticVoidMethodV','JNIEnv.CallStaticBooleanMethodV')];globalDeletes=[v for v in self.events if v['boundary']=='JNIEnv.DeleteGlobalRef'];localDeletes=[v for v in self.events if v['boundary']=='JNIEnv.DeleteLocalRef']
  if function==ADD:
   drop=max(0,self.case['queueCount']-63);assert len(globalDeletes)==drop and names.count('onSnapCancelled')==drop,(self.case,len(globalDeletes),names,self.events)
   assert [v['reference']for v in globalDeletes]==[hex(GLOBAL+0x100+i*8)for i in range(drop)]
   start,count=struct.unpack('<QQ',self.read(self.q+32,16))
   assert count==min(self.case['queueCount']+1,64)and start==drop
   appended=struct.unpack('<Qii4fiiQII',self.read(BLOCK+(start+count-1)*56,56))
   assert appended[0]==GLOBAL and appended[1:3]==(1,0)and appended[9]==KEY
  elif self.case.get('noClass')or self.case.get('noHelper')or self.case.get('queueCount')==0:
   assert not globalDeletes and not localDeletes
  elif self.case.get('requeue'):
   assert not globalDeletes and not localDeletes and any(v['boundary']=='std-deque-reappend-body-not-executed'for v in self.events)
   item=next(v for v in self.events if v['boundary']=='std-deque-reappend-body-not-executed')
   assert item['retainedGlobalRef']==hex(GLOBAL)
   if self.case.get('model')==0:assert item['missingAttempts']==30
   else:assert item['readyAttempts']==8
  else:
   assert len(globalDeletes)==1 and globalDeletes[0]['reference']==hex(GLOBAL)
   if not self.case.get('wanted',True):assert 'onSnapCancelled'in names
   elif self.case.get('model')==0 or self.case.get('textureNull'):assert 'onSnapFailed'in names
   elif self.case.get('conversionNull'):assert not localDeletes and 'setToImageView'not in names and 'onSnapFailed'not in names
   else:
    assert len(localDeletes)==1 and localDeletes[0]['reference']==hex(ARRAY)
    event=next(v for v in self.events if v.get('method')=='setToImageView'and v['boundary']=='JNIEnv.CallStaticVoidMethodV')
    assert event['key']==hex(KEY)and event['imageReference']==hex(GLOBAL)and event['width']==80 and event['height']==100
  return {'fixture':self.case,'events':self.events,'mappedBytes':len(self.pages)*4096,'instructionsIncludingRecorders':self.count,'passed':True}
def main():
 prior=json.loads((OUT/'native-ui-inventory.json').read_text('utf8'))['libraries']['arm64-v8a/libmultiplayer.so'];path=q.W/prior['matchingExistingELF']['path']
 assert q.pin(path)['sha256']==prior['actualAPKPayloadSHA256']
 cases=[{'label':'enqueue-empty','add':True,'queueCount':0},{'label':'enqueue-count63','add':True,'queueCount':63},{'label':'enqueue-count64-drops-one','add':True,'queueCount':64},{'label':'enqueue-count70-drops-seven','add':True,'queueCount':70},
 {'label':'process-empty','queueCount':0},{'label':'process-no-class','noClass':True},{'label':'process-no-helper','noHelper':True},
 {'label':'process-tag-cancelled','wanted':False},{'label':'missing-model-terminal','model':0,'missingAttempts':30},
 {'label':'missing-model-requeues','model':0,'missingAttempts':29,'requeue':True},{'label':'ready-settle-requeues','readyAttempts':7,'requeue':True},
 {'label':'object-success'},{'label':'object-render-return-null','textureNull':True},{'label':'texture-to-bytearray-return-null','conversionNull':True}]
 with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  e=q.b.m.ELF(mm);rows=[Fixture(e,c).run()for c in cases]
 result={'schema':'rrp-native-snapshot-ownership-finite-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'arm64-v8a','MPSHA256':prior['actualAPKPayloadSHA256'],'AndroidOrJavaVMExecuted':False,'GLOrGameRendererExecuted':False,'ActualThreadCreated':False,'cases':rows,'passed':True,
 'limits':['The original selected native queue/callback wrapper control flow executes against synthetic queue/model readiness/global pointers; no real models, scene, JNI or GPU is touched.',
 'GetEnv is a recording boundary here; its original implementation is separately exercised by jni-thread-finite-v1.json for both ABIs.',
 'The original C++ JNI varargs adapters execute and their actual AArch64 va_list is decoded at recording JNIEnv.CallStaticVoidMethodV/CallStaticBooleanMethodV boundaries; no ART or Java methods execute.',
 'Render helpers, RGBA conversion, texture destruction, mutexes, and reappend body are recording stubs. Requeue fixtures establish retained ref and updated counters passed into that body, not a complete std::deque stress test.',
 'The conversion-null fixture is controlled failure-path reachability, not evidence that a phone produces that state or that a user-visible defect occurs.',
 'ARM32 snapshot ownership/callback paths have static instruction evidence only; these queue fixtures execute ARM64 only.'],
 'scriptPin':q.pin(Path(__file__))}
 p=OUT/'snapshot-ownership-finite-v1.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'cases':len(rows),'maxMappedBytes':max(v['mappedBytes']for v in rows),'passed':True}))
if __name__=='__main__':main()
