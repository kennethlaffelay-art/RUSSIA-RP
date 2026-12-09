"""Finite anisotropy cache transitions, never a context-loss/phone simulation."""
import importlib.util,struct,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_native_transitions',OUT/'probe_sampler.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a);b=a.b
def run(data):
 p=a.VM(data);rows=[]
 for label,initialcap,steps in(('ordinary-mode-transitions',1,[(1,1),(1,0),(1,1)]),('assigned-capability-change',0,[(0,1),(1,1),(1,0),(1,1)])):
  p.reset(cap=initialcap,quality=3,maxaniso=16);sub=[]
  for cap,mode in steps:
   p.u.mem_write(p.e.by_name['RQCaps']['address']+7,bytes([cap]));start=p.pget(p.queue+p.prod);p.call(a.ANISO,[p.tex,mode]);end=p.pget(p.queue+p.prod);events=[]
   if start!=end:
    raw=bytes(p.u.mem_read(start,end-start));assert struct.unpack_from('<I',raw)[0]==0x17 and end-start==4+p.ps+4
    p.pput(p.holder,start+4);events=p.call(a.AC,[p.holder]);assert p.pget(p.holder)==end
   sub.append(dict(assignedCapability7=cap,requestedMode=mode,ownerCacheAfter=struct.unpack('<I',bytes(p.u.mem_read(p.tex+p.anisooff,4)))[0],enqueuedBytes=end-start,GLRecording=events))
  writes=[x['value']for row in sub for x in row['GLRecording']if x['API']=='glTexParameterf']
  assert writes==([16.0,2.0,16.0]if label=='ordinary-mode-transitions'else[2.0,16.0]),(label,writes)
  if label=='assigned-capability-change':assert sub[0]['enqueuedBytes']==sub[1]['enqueuedBytes']==0
  rows.append(dict(label=label,steps=sub))
 return rows
def main():
 report=dict(schema='rrp-sampler-native-cache-transitions-v1',status='passed',GLDriverOrAndroidGameExecuted=False,ABIs={})
 with zipfile.ZipFile(b.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert b.sha(data)==pin;report['ABIs'][abi]=dict(GameSHA256=pin,groups=run(data))
 report['limits']=['Only RQTexture::SetAniso and its native consumer execute unchanged, with the same GL recorder as the main sampler proof.','The capability change is an explicit guest assignment. No claim that a real context/device follows this sequence, or that another owner does not clear/recreate texture caches.','Ordinary1→0→1 proves later native state can request lower anisotropy; it is not a GPU readback or a combined execution of the owned bridge.','No context-loss, scheduling, installed hook or current production bug is asserted.'];report['sourceSHA256']=b.sha(Path(__file__).read_bytes());b.save('cache-transitions-v1.json',report)
if __name__=='__main__':main()
