"""Pin already-qualified cache/backend sources and three native ABI outputs."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
projects=[]
for label,rel,entry in [('mesh-bounds','mesh-bounds-v1/build/r-e499c10b/report.json','mesh-bounds-v1/test_driver.cpp'),('light-volume-cull','light-volume-cull-v1/build/r-35bdfa8a/report.json','light-volume-cull-v1/test_driver.cpp'),('mesh-backend-adapter','mesh-backend-lab/build/r-0711c921/report.json','mesh-backend-lab/test_driver.cpp')]:
 p=N/rel;raw=p.read_bytes();d=json.loads(raw);assert d['status']=='passed'and d['deterministic']['failures']==0
 for name,pin in d['sourceBinding'].items():assert sha((W/name).read_bytes())==pin
 flags=None;expected={}
 for abi,target in [('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26'),('x86_64','x86_64-linux-android26')]:
  a=d['artifacts'][abi];body=(W/a['path']).read_bytes();assert len(body)==a['bytes']and sha(body)==a['sha256']and a['undefinedImports']==0
  command=next(c for c in d['commands']if '--target='+target in c);assert command[-2]=='-o'and command[-4].endswith('test_driver.cpp')and command[-3].endswith('.a')
  f=command[2:-4];assert flags is None or flags==f;flags=f
  expected[abi]={'target':target,'bytes':a['bytes'],'sha256':a['sha256'],'elfClass':a['elfClass'],'machine':a['machine']}
 projects.append({'label':label,'entryCpp':(N/entry).relative_to(W).as_posix(),'sourceBuildReport':{'path':p.relative_to(W).as_posix(),'sha256':sha(raw)},'sourceBinding':d['sourceBinding'],'compileFlags':flags,'expected':expected})
manifest={'schema':'rrp-night-components-cross-host-input-v1','sourcePrefix':'engine/night-20261210/','projects':projects,'NDK':{'revision':'27.3.13750724','url':'https://dl.google.com/android/repository/android-ndk-r27d-windows.zip','bytes':781506724,'sha1':'56607cbccd3642d4a1991f6bb3114a00f884f426','sha256':'82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59'},'runtimeEnabled':False,'actualGame':False,'scope':'Cross-compile exact native test components only; no APK, Game, Android, GPU, private key or runtime activation.'}
out=R/'inputs.json';assert not out.exists();out.write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'manifestSHA256':sha(out.read_bytes()),'projects':len(projects),'uniqueInputs':len(set(k for p in projects for k in p['sourceBinding']))}))
