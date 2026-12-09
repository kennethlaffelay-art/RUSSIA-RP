"""Read-only native ARM64 witness: distinct positional lights -> identical queue.

No installed hook, Android process, Game run, GL call or old-stage modification.
The immutable late finite VM is imported, never its main/report writer.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
LATE=W/'work/engine-late-20261208/research/headlight-handoff'
s=importlib.util.spec_from_file_location('morning_frozen_uniform_vm',LATE/'probe_uniform_queue.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
def sha(b):return hashlib.sha256(b).hexdigest()
def response(position,radius,point,normal,rgb):
 delta=[a-b for a,b in zip(position,point)];distance=math.sqrt(sum(v*v for v in delta))
 direction=[v/distance for v in delta];falloff=max(1-distance/radius,0.)**2
 lambert=max(sum(a*b for a,b in zip(direction,normal)),0.)
 return {'distance':distance,'towardLight':direction,'falloff':falloff,'lambert':lambert,'diffuse':[v*falloff*lambert for v in rgb]}
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 rgb=[.8,.4,.2];cases=[];snapshots=[]
 for scale in(1.,2.):
  light=q.b.energy.light(rgb=rgb);light['position']=[3*scale,4*scale,0.];light['radius']=10*scale
  vm=q.VM(raw);vm.setup([],0,False,3);vm.queue_setup()
  flags,pointers,expected=vm.frame([light],0,False,3)
  start,end,packet=vm.snapshot(True);assert not vm.GL
  vm.call(q.PROCESS,q.QUEUE)
  uniforms={str(event['args'][0]-1000):event['values']for event in vm.GL if event['API']=='glUniform3fv'and 1000<event['args'][0]<=1007}
  for index,values in expected.items():assert q.b.vector_near(uniforms[str(index)],values)
  cases.append({'lightSource':light,'nativeFlags':hex(flags),'nativeUniformValues':uniforms,'queuePacketBytes':len(packet),'queuePacketSHA256':sha(packet),'objectCenterResponse':response(light['position'],light['radius'],[0.,0.,0.],[0.,1.,0.],rgb),'surfacePointResponse':response(light['position'],light['radius'],[1.,0.,0.],[0.,1.,0.],rgb),'passed':True})
  snapshots.append(packet);del vm
 assert snapshots[0]==snapshots[1],'Cold native queues must be byte-identical in this controlled witness'
 assert cases[0]['nativeUniformValues']==cases[1]['nativeUniformValues']
 assert all(abs(a-b)<1e-12 for a,b in zip(cases[0]['objectCenterResponse']['diffuse'],cases[1]['objectCenterResponse']['diffuse']))
 assert abs(cases[0]['surfacePointResponse']['diffuse'][0]-cases[1]['surfacePointResponse']['diffuse'][0])>1e-3
 result={'schema':'rrp-morning-native-light-position-loss-v1','status':'passed','GameSHA256':sha(raw),'cases':cases,'nativeQueuePacketsByteIdentical':True,'nativeUniformValuesIdentical':True,'surfacePositionalResponseDifferent':True,'conclusion':'Existing RGB+direction uniform transport is insufficient to reconstruct original source position/radius. A real per-fragment positional law needs additional correctly scoped/snapshotted input; treating the existing direction as a position is invalid.','sourceSHA256':{str(p.relative_to(W)).replace('\\','/'):sha(p.read_bytes())for p in(Path(__file__),LATE/'probe_uniform_queue.py',LATE/'probe_handoff.py')},'actualGame':False,'actualGLDriver':False,'hooksInstalled':0,'VMMapBytes':0x4000000,'limits':['Two controlled ARM64 identity-object/root-frame finite native cases only. Existing OS/RW synchronization/GL boundaries remain named stubs from the frozen late harness.','The surface comparison is a mathematical point-light oracle, not a physical driver image, cone implementation or live Game validation.','This proves information loss on the existing native directional path; it does not prove that every possible spare native constant or a separately designed sidechannel is unsafe.']}
 (OUT/'position-loss-proof.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','packetByteIdentical':True,'surfaceRed':[c['surfacePointResponse']['diffuse'][0]for c in cases],'reportSHA256':sha((OUT/'position-loss-proof.json').read_bytes())}))
if __name__=='__main__':main()
