"""Finite actual GetRQFormat map and ctor handler-table to consumer dispatch.
Uses unchanged producer command snapshots, not a running queue or GPU context.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_dispatch_queue', OUT / 'probe_queue_invariant.py')
queue = importlib.util.module_from_spec(s); s.loader.exec_module(queue)
chain = queue.chain
PROCESS = '_ZN11RenderQueue14ProcessCommandEPc'
def sha(b): return hashlib.sha256(b).hexdigest()

class DispatchProbe(queue.QueueProbe):
 def __init__(self,data,e,u):
  super().__init__(data,e,u);s=e.by_name[PROCESS]
  self.allowed.append((s['address']&~1,(s['address']&~1)+s['size']));self.entry=None
 def hook(self,u,pc,size,user):
  if self.phase=='consumer'and(pc&~1)==(self.e.by_name[chain.CONSUMER]['address']&~1):
   self.entry={'consumerPC':hex(pc),'commandBodyPointer':self.pget(self.arg(0))}
  super().hook(u,pc,size,user)

def main():
 samples_path=OUT.parent/'native-format-samples.json';samples=json.loads(samples_path.read_text('utf8'))
 formats=[0,0x1401,0x1907,0x1908,0x1909,0x190a,0x8033,0x8034,0x8363,0x83f0,0x83f1,0x83f2,0x83f3,0x8c00,0x8c01,0x8c02,0x8c03,0x8d64,0x9274,0x9278,0x93b0,0xffff]
 result={'schema':'rrp-native-texture-format-and-command-dispatch-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','GLDriverOrAndroidGameExecuted':False,'ABIs':{}}
 with zipfile.ZipFile(chain.WS/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
  for abi,expected in chain.capture.PINS.items():
   data=apk.read('lib/'+abi+'/libGame.so');assert sha(data)==expected
   u,e=chain.capture.machine(data);chain.finish_absolute_relocations(u,e,data);p=DispatchProbe(data,e,u);maps=[]
   for fmt in formats:
    u.mem_write(0x2000000,struct.pack('<HHHH',0,fmt,8,8));rq=p.call(chain.GET_FORMAT,[0x2000000]);maps.append({'DAT_GLFormat':hex(fmt),'RQFormat':rq})
   actual={int(r['DAT_GLFormat'],16):r['RQFormat']for r in maps}
   assert(actual[0x83f0],actual[0x83f3],actual[0x8363])==(7,10,2)
   assert actual[0x9274]==actual[0x9278]==actual[0x93b0]==0
   p.ctor(False);handler=p.pget(p.queue+0x16*p.ptr);assert handler==e.by_name[chain.CONSUMER]['address'];dispatches=[]
   for label in('new-0x83f0','baseline-0x83f3','new-0x8363'):
    pin=samples['samples'][label]
    with(chain.WS/pin['path']).open('rb')as f:f.seek(pin['recordOffset']);record=f.read(pin['recordBytes'])
    assert sha(record)==pin['recordSHA256'];producer=p.producer(record);row=producer['uploads'][-1]
    command=bytes(u.mem_read(row['queueCommandStart'],row['queueCommandEnd']-row['queueCommandStart']))
    p.ctor(False);assert bytes(u.mem_read(row['queueCommandStart'],len(command)))==command
    p.phase,p.consumer_events,p.entry='consumer',[],None;p.consumer_size=row['size']
    u.mem_write(e.by_name['RQCaps']['address'],b'\0'*16);u.mem_write(e.by_name['RQCaps']['address']+3,b'\1\0')
    p.call(PROCESS,[p.queue,row['queueCommandStart']]);assert p.entry and p.entry['commandBodyPointer']==row['queueCommandStart']+4
    uploads=[r for r in p.consumer_events if r['boundary']in('glTexImage2D','glCompressedTexImage2D')]
    assert len(uploads)==1 and uploads[0]['payloadSHA256']==row['sourceSHA256']
    dispatches.append({'sample':label,'recordSHA256':pin['recordSHA256'],'commandID':0x16,'queueCtorHandler':hex(handler),'actualConsumerEntry':p.entry,'GLBoundary':uploads[0],'sourceCommandBytesPreserved':True})
   u.hook_del(p.handle);_,inv=chain.base.inventory(data,[chain.GET_FORMAT,PROCESS])
   result['ABIs'][abi]={'GameSHA256':expected,'formatMap':maps,'handlerTableDispatches':dispatches,'staticInventory':inv}
   print(json.dumps({'abi':abi,'formatCases':len(maps),'commandDispatches':len(dispatches)}),flush=True)
 result['limits']=['Unknown GetRQFormat enums fall back to RQ0; this is not support for ASTC/ETC2 textures.','Actual queue constructor registers command0x16 to the actual RQ mip consumer. Bounded dispatch uses original producer snapshots with a freshly constructed handler table, not a complete running queue.','Allocator, OS/GL APIs and unrelated texture-state methods remain explicit finite stubs. No phone, driver sampling or installed hook result.']
 result['dependencies']=[{'path':p.relative_to(chain.WS).as_posix(),'sha256':sha(p.read_bytes())}for p in(Path(__file__),OUT/'probe_queue_invariant.py',OUT/'probe_chain.py',samples_path)]
 p=OUT/'format-dispatch-proof-v1.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','sha256':sha(p.read_bytes())}),flush=True)
if __name__=='__main__':main()
