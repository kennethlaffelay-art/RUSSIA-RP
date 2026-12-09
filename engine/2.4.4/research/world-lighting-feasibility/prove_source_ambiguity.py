"""Actual native witness: global primary vs produced point source untagged.

Two distinct finite RW inputs can deliver the same typed directional uniforms.
That does not qualify every native shader/cache path or any dynamic-only pass.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
s=importlib.util.spec_from_file_location('world_array_gate',OUT/'probe_array_gate.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
g=a.g;q=a.q
def sha(b):return hashlib.sha256(b).hexdigest()
def execute(raw,global_primary):
 point=q.b.energy.light(rgb=(.8,.4,.2));point['position']=[0.,0.,-10.]
 vm=a.VM(raw);vm.setup([]if global_primary else[point],0,global_primary,3);vm.queue_setup()
 vm.u.mem_write(q.b.SUN+0x2c,struct.pack('<4f',.2,.1,.05,1.))
 g.seed(vm,0x3e);vm.p32(vm.symbol('curShaderStateFlags'),0x60)
 vm.call(q.b.GEN,q.b.POINT,q.b.SCALAR,q.b.energy.ENTITY);vm.call(g.CB,g.ATOMIC);vm.call(g.MAT,g.MATERIAL,0x3e)
 vm.call('_Z15emu_ArraysResetv')
 for index,size,typ,normalized in((0,3,0x1406,0),(1,2,0x1406,0),(2,3,0x1406,0),(3,4,0x1401,1)):vm.call(a.ATTR,index,size,typ,normalized,0)
 vm.call(a.SETUP,vm.qword(0x84b998));assert vm.assignInputs[0]['boolInput']==1
 vm.call(q.b.FLAGS,1);vm.call(a.EVAL);flags=vm.word(vm.symbol('curShaderStateFlags'));vm.p32(q.EMU+0xc,flags)
 start,end,packet=vm.snapshot(True);assert not vm.GL;vm.call(q.PROCESS,q.QUEUE)
 uniforms={str(event['args'][0]-1000):event['values']for event in vm.GL if event['API'].startswith('glUniform')and 1000<event['args'][0]<=1007}
 row={'world':'controlled-global-primary'if global_primary else'controlled-produced-point-only','globalPrimaryRGB':[.2,.1,.05]if global_primary else None,'pointInput':None if global_primary else point,'shaderFlags':hex(flags),'nativeDirectionalUniforms':uniforms,'queuePacketSHA256':sha(packet),'queuePacketBytes':end-start,'expectedDynamicOnlyPrimaryWeight':0 if global_primary else 1,'passed':True}
 return row,packet
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)==g.PIN
 first,p1=execute(raw,True);second,p2=execute(raw,False)
 assert first['nativeDirectionalUniforms']==second['nativeDirectionalUniforms']
 assert first['shaderFlags']==second['shaderFlags']=='0x206a'
 assert p1==p2
 result={'schema':'rrp-world-native-light-source-ambiguity-v1','status':'passed','GameSHA256':g.PIN,'cases':[first,second],'nativeQueuePacketsByteIdentical':True,'nativeUniformsAndShaderFlagsIdentical':True,'desiredDynamicOnlyPrimaryContributionDifferent':True,'conclusion':'Existing typed directional uniforms/flags do not identify whether the first selected light came from the global primary or a produced point light in these supported finite inputs. A shader-only dynamic-only addition cannot universally preserve baked primary/sun without an additional correctly scoped source tag or an enforced proven scene invariant.','sources':[g.bind(Path(__file__)),g.bind(OUT/'probe_array_gate.py'),g.bind(OUT/'probe_geometry.py'),g.bind(g.LATE/'probe_uniform_queue.py'),g.bind(g.LATE/'probe_handoff.py')],'VMMapBytes':0x4000000,'actualGame':False,'actualGLDriver':False,'hooksInstalled':0,'limits':['Two controlled ARM64 identity-object/root-frame worlds only; all named finite native/RW/OS/GL boundary stubs remain.','Global primary RGB is controlled(.2,.1,.05), point RGB(.8,.4,.2), radius20/distance10 produces native quarter intensity. This is an existence witness, not a census of live environment colors.','Point position/radius/cone are already folded into the selected directional response. No original source type/position/radius tag is added to the existing shader interface.','No real DFF, normal generation, cache/asset mutation, driver image, live Game, lighting feature or production hook is enabled.']}
 target=OUT/'source-ambiguity-proof.json';target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','packetsByteIdentical':True,'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
