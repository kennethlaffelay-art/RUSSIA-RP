"""Finite actual ARM64 geometry LIGHT/PRELIT/NORMALS callback/queue study.

No assets, game process, GL context or runtime hooks. Exact packaged native code
executes inside a sequential 64MiB VM with the frozen finite RW/queue stubs.
"""
from pathlib import Path
import hashlib,importlib.util,itertools,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
LATE=W/'work/engine-late-20261208/research/headlight-handoff'
s=importlib.util.spec_from_file_location('world_geometry_uniform_vm',LATE/'probe_uniform_queue.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
CB='_Z40_rxOpenGLDefaultAllInOneAtomicLightingCBPv'
MAT='_Z36_rwOpenGLLightsSetMaterialPropertiesPK10RpMaterialj'
ATOMIC=0x3330000;GEOMETRY=0x3331000;MATERIAL=0x3332000
PIN='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
def seed(vm,flags):
 vm.u.mem_write(ATOMIC,bytes(0x200));vm.u.mem_write(GEOMETRY,bytes(0x200));vm.u.mem_write(MATERIAL,bytes(0x100))
 vm.p64(ATOMIC+0x30,GEOMETRY);vm.p32(GEOMETRY+0x10,flags)
 vm.p64(ATOMIC+0x90,ATOMIC+0x90);vm.p64(ATOMIC+0x98,ATOMIC+0x90)
 vm.p32(MATERIAL+8,0xffffffff);vm.u.mem_write(MATERIAL+0x18,struct.pack('<3f',1.,0.,1.))
def run_case(raw,flags,source,world=True):
 vm=q.VM(raw);lights=[q.b.energy.light(rgb=(.8,.4,.2))]if source in('point','sun-point')else[]
 sun=source in('sun','sun-point');vm.setup(lights,0,sun,3);vm.queue_setup();seed(vm,flags)
 # Start coherently with native cached lighting disabled. Frozen light-only
 # fixtures start bit1 enabled because they bypass this material callback.
 vm.p32(vm.symbol('curShaderStateFlags'),0x60)
 if not world:vm.p64(q.b.ENGINE+8,0)
 for name in(CB,MAT,'_Z21_rwOpenGLLightsEnablei'):
  vm.trace[vm.symbol(name)]=name
 vm.call(q.b.GEN,q.b.POINT,q.b.SCALAR,q.b.energy.ENTITY)
 vm.call(CB,ATOMIC);vm.call(MAT,MATERIAL,flags);vm.call(q.b.FLAGS,1)
 before=vm.word(vm.symbol('curShaderStateFlags'));vm.p32(q.EMU+0xc,before)
 for index in range(24):vm.p32(q.SHADER+8+28*index,1000+index)
 start,end,packet=vm.snapshot(True);assert not vm.GL;vm.call(q.PROCESS,q.QUEUE)
 uniforms={str(event['args'][0]-1000):event['values']for event in vm.GL if event['API'].startswith('glUniform')and 1000<=event['args'][0]<1024}
 enabled=[vm.emu(i)for i in range(3)]
 row={'geometryFlags':hex(flags),'prelit':bool(flags&8),'normals':bool(flags&16),'light':bool(flags&32),'source':source,'worldPresent':world,'shaderFlags':hex(before),'directionalMask':hex(before&0xe000),'bakedColorShaderBit8':bool(before&8),'globalLightsCalled':vm.calls.get(q.b.GLOBAL,0),'localLightsCalled':vm.calls.get('_Z31_rwOpenGLLightsLocalLightEnablePK7RpLight',0),'emulatorLights':enabled,'uniforms':uniforms,'queuePacketBytes':end-start,'queuePacketSHA256':sha(packet),'nativeCalls':vm.calls,'nativeEvents':vm.events,'passed':True}
 expected_count=(int(sun)+int(bool(lights)))if flags&32 and world else 0
 expected_mask=0x2000 if expected_count==1 else 0x6000 if expected_count==2 else 0
 assert before&0xe000==expected_mask,(row['geometryFlags'],source,hex(before),hex(expected_mask))
 assert row['globalLightsCalled']==int(bool(flags&32)and world)
 row['expectedDirectionalMask']=hex(expected_mask)
 del vm
 return row
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)==PIN
 rows=[]
 for light,normals,prelit,source in itertools.product((False,True),(False,True),(False,True),('none','sun','point','sun-point')):
  flags=2|4|(32 if light else 0)|(16 if normals else 0)|(8 if prelit else 0)
  rows.append(run_case(raw,flags,source));print(hex(flags),source,rows[-1]['shaderFlags'],flush=True)
 for flags in(0x26,0x3e):rows.append(run_case(raw,flags,'sun-point',False))
 # Match all controlled pairs that differ only by NORMALS, proving this callback
 # does not infer a real normal array from geometry metadata.
 pair_count=0
 for r in rows:
  if r['normals']or not r['worldPresent']:continue
  other=next(t for t in rows if int(t['geometryFlags'],16)==(int(r['geometryFlags'],16)|16)and t['source']==r['source']and t['worldPresent'])
  assert r['shaderFlags']==other['shaderFlags']and r['uniforms']==other['uniforms'];pair_count+=1
 report={'schema':'rrp-world-geometry-native-lighting-feasibility-v1','status':'passed','GameSHA256':PIN,'cases':rows,'caseCount':len(rows),'normalsMetadataPairsIdentical':pair_count,'nativeCallbackAndUniformQueueExecuted':True,'actualGLDriver':False,'actualGame':False,'hooksInstalled':0,'VMMapBytes':0x4000000,'sources':[bind(Path(__file__)),bind(LATE/'probe_uniform_queue.py'),bind(LATE/'probe_handoff.py')],'controlledABIFields':{'atomicGeometryPointer':'atomic+0x30 from exactCB instructions','geometryFlags':'geometry+0x10 from exactCB instructions','atomicSectorLinkSentinel':'atomic+0x90, seeded empty to exclude unbounded sector/LOS walking','material':'white RGBA at+8, ambient1/specular0/diffuse1 at+0x18, native setter field accesses'} ,'limits':['ARM64 finite empty-sector synthetic RW world only; ARM32 instruction gates recorded separately, not executed here.','NORMALS metadata is varied without uploading normal arrays; identical uniforms do not prove a geometry without normal storage can be rendered safely with lighting.','Global produced extra-directional path runs natively; local sector lights, real bounding-sphere transforms, assets, vertices, resource lifetime and live shader assignment are not executed.','Existing named allocator/OS/RW-root-sync/GL-recording stubs inherited from frozen late harness; native queue copies/consumer arguments, not physical GPU pixels.','Enabling LIGHT exposes both primary global/sun and extra produced lights. Preserving baked RGB alone does not remove potential double-counted ambient/sun contribution. No production normals generation or LIGHT flag changes are authorized by this report.']}
 target=OUT/'geometry-proof.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','cases':len(rows),'normalsPairs':pair_count,'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
