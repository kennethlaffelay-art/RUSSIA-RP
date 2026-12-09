"""Read-only alpha contract input inventory; no native loading or asset parsing."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=OUT.parents[4]
s=importlib.util.spec_from_file_location('rrp_alpha_sampler_base',ROOT/'cache/sampler-policy/inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def sha(x):return hashlib.sha256(x).hexdigest()
def pin(p):return dict(path=p.relative_to(WS).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes()))
def save(n,obj):
 p=OUT/n;raw=(json.dumps(obj,indent=2)+'\n').encode()
 if p.exists():assert json.loads(p.read_text(encoding='utf-8-sig'))==obj,('Evidence differs',p)
 else:p.write_bytes(raw)
 print(json.dumps(dict(file=n,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))),flush=True)
def main():
 report=dict(schema='rrp-alpha-inputs-v1',createdUTC=datetime.now(timezone.utc).isoformat(),APK={'path':'outputs/RUSSIA-RP-2.4.3.apk','sha256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'},ABIs={},nativeHostOrGameOrGLExecuted=False)
 build=json.loads((WS/'work/engine-late-20261208/build/scene-build-report.json').read_text(encoding='utf-8-sig'));source=[]
 for name,p in build['sourceSHA256'].items():
  if any(t in name for t in('material','transform','known_','normal_','scene_dispatch')):
   path=WS/'work/engine-late-20261208'/name;assert sha(path.read_bytes())==p;source.append(pin(path))
 report['frozenSceneBuild']=pin(WS/'work/engine-late-20261208/build/scene-build-report.json');report['frozenSourceFiles']=source
 with zipfile.ZipFile(WS/report['APK']['path'])as z:
  for abi,p in b.PINS.items():
   game=z.read('lib/'+abi+'/libGame.so');mp=z.read('lib/'+abi+'/libmultiplayer.so');assert sha(game)==p and sha(mp)==b.MP[abi]
   lib=z.read('lib/'+abi+'/librrpshadows.so');assert sha(lib)==build['artifacts'][abi]['sha256']
   ge=b.chain.base.audit.ELF(game);pe=b.chain.base.audit.ELF(mp)
   names=[x['name']for x in ge.symbols if x['section']and x['type']==2 and any(t in x['name'].lower()for t in('alphafunc','alphatest','glblend','gldepth','handlblend','handleblend','rqblend','rqdepth','rqalpha'))]
   print(abi,'symbols',[(n,hex(ge.by_name[n]['address']),ge.by_name[n]['size'])for n in names],flush=True)
   names=[n for n in names if ge.by_name[n]['size']<=2500]
   _,inv=b.chain.base.inventory(game,names)
   for f in inv['functions'].values():
    for c in f['calls']:c.pop('precedingInstructions',None)
   save('native-state-'+abi+'.json',{'GameSHA256':p,'functions':inv['functions'],'relatedShaderBuilderSymbols':{label:[x for x in e.symbols if x['section']and x['type']==2 and any(t in x['name']for t in('BuildPixel','BuildVertex','BuildFragment','EvaluateRenderFlags'))]for label,e in(('Game',ge),('MP',pe))}})
   report['ABIs'][abi]=dict(GameSHA256=p,MPSHA256=sha(mp),sceneLibrarySHA256=sha(lib),sceneLibraryMatchesFrozenReceipt=True)
 attrs=ROOT/'engine/model-attributes';report['attributeReceipts']=[pin(attrs/n)for n in('MODEL-ATTRIBUTES-MANIFEST.json','aggregate.json','supplemental.json','attributes.json','model-table.json','facts.json')]
 save('pinned-inputs.json',report)
if __name__=='__main__':main()
