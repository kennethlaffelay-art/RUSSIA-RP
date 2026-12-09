"""Read-only current depth/cull inventory and frozen pass-source binding."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=OUT.parents[4]
s=importlib.util.spec_from_file_location('rrp_depth_sampler_static',ROOT/'cache/sampler-policy/inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def sha(x):return hashlib.sha256(x).hexdigest()
def pin(p):return dict(path=p.relative_to(WS).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
def save(n,obj):
 p=OUT/n;raw=(json.dumps(obj,indent=2)+'\n').encode()
 if p.exists():assert json.loads(p.read_text(encoding='utf-8-sig'))==obj,('Evidence differs',p)
 else:p.write_bytes(raw)
 print(json.dumps(dict(file=n,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))),flush=True)
def main():
 buildpath=WS/'work/engine-late-20261208/build/scene-build-report.json';build=json.loads(buildpath.read_text(encoding='utf-8-sig'));source=[]
 for name,p in build['sourceSHA256'].items():
  if any(t in name for t in('shadows/','materials/material_link','materials/material_bridge','scene_dispatch','scene_shadow_bridge')):
   path=WS/'work/engine-late-20261208'/name;assert sha(path.read_bytes())==p;source.append(pin(path))
 report=dict(schema='rrp-depth-cull-inputs-v1',createdUTC=datetime.now(timezone.utc).isoformat(),APK={'path':'outputs/RUSSIA-RP-2.4.3.apk','sha256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'},frozenBuild=pin(buildpath),frozenSource=source,ABIs={},nativeHostOrGameOrGLExecuted=False)
 with zipfile.ZipFile(WS/report['APK']['path'])as z:
  for abi,p in b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');mp=z.read('lib/'+abi+'/libmultiplayer.so');assert sha(data)==p and sha(mp)==b.MP[abi];scene=z.read('lib/'+abi+'/librrpshadows.so');assert sha(scene)==build['artifacts'][abi]['sha256'];e=b.chain.base.audit.ELF(data)
   names=[x['name']for x in e.symbols if x['section']and x['type']==2 and (x['name'].startswith('_Z')and any(t in x['name']for t in('RQ_Command_rqEnableDepthRead','RQ_Command_rqEnableDepthWrite','RQ_Command_rqCull','RQ_Command_rqDisableCull','RQ_Command_rqDepthFunc','GLCull','GLDepthFunc','RwRenderStateGet','RwRenderStateSet','_rwOpenGLGetRenderState','rwIsDepthWriteOn')))]
   print(abi,[(n,hex(e.by_name[n]['address']),e.by_name[n]['size'])for n in names],flush=True);_,inv=b.chain.base.inventory(data,names)
   for f in inv['functions'].values():
    for c in f['calls']:c.pop('precedingInstructions',None)
   save('native-'+abi+'.json',dict(GameSHA256=p,functions=inv['functions']))
   report['ABIs'][abi]=dict(GameSHA256=p,MPSHA256=sha(mp),sceneLibrarySHA256=sha(scene),sceneLibraryMatchesFrozenBuild=True)
 inherited=[ROOT/'engine/alpha-contract/HANDOFF.json',ROOT/'cache/sampler-policy/HANDOFF.json',ROOT/'engine/resource-lifecycle/HANDOFF.json',ROOT/'engine/render-stage/current-stage-contract.json',WS/'work/engine-evening-20261208/shadows/handoff.json',WS/'work/engine-evening-20261208/validation/qualification/shadow-batch-independent-qualification.json']
 report['inheritedEvidence']=[pin(p)for p in inherited];save('pinned-inputs.json',report)
if __name__=='__main__':main()
