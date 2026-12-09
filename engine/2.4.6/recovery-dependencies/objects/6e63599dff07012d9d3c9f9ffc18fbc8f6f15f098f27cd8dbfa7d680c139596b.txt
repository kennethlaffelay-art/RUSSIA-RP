"""Read-only bounded native PRELIT shader-bit8 MP/Game capture; dedicated inventory only."""
from pathlib import Path
from datetime import datetime,timezone
import ast,gc,hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
BASE=OUT.parents[1]/'research/graphics-audit/helpers'

def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
def namespace(path,name):
 ns={'__name__':name,'__file__':str(path)}
 exec(compile(path.read_text('utf8'),str(path),'exec'),ns)
 return ns
def function(path,name):
 text=path.read_text('utf8');node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)and n.name==name)
 return ast.get_source_segment(text,node)

def main():
 builder_path=BASE/'capture_builders.py';rewrite_path=BASE/'capture_final_sources.py'
 builder=namespace(builder_path,'morning_matte_builder')
 body=function(builder_path,'capture').replace('def capture(kind,flags):','def capture(kind,flags,quality):',1)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')"
 assert body.count(old)==1
 body=body.replace(old,"""            assert name=='_Z22GetMobileEffectSettingv',repr(name)
            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return""")
 anchor='        if pc==end:uc.emu_stop();return';assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(OUT/'bounded-builder-capture'),'exec'),builder)
 rewrite=namespace(rewrite_path,'morning_matte_game_rewrite')
 body=function(rewrite_path,'capture')
 for old,new in (('u.mem_map(0,0x8000000)','u.mem_map(0,0x4000000)'),('0x4000000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x4100000)','0x3e00000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x3d00000)'),('0x7000000','0x3f00000')):
  assert old in body,(old,'bounded-map relocation anchor');body=body.replace(old,new)
 exec(compile(body,str(OUT/'bounded-game-rewrite'),'exec'),rewrite)
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  assert sha(z.read('lib/arm64-v8a/libmultiplayer.so'))==sha(builder['data'])=='2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd'
  assert sha(z.read('lib/arm64-v8a/libGame.so'))==sha(rewrite['data'])=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 captured=OUT/'captured';captured.mkdir(exist_ok=True)
 rows=[];unique=set()
 for textured in (False,True):
  for directional_count,bits in ((1,0x2000),(2,0x6000),(3,0xe000)):
   for fog in (False,True):
    for alpha in (False,True):
     flags=bits|0xa|(0x20 if textured else 0)|(0x400 if fog else 0)|(4 if alpha else 0)
     assert not flags&0x10 and not flags&0x80 and not flags&0x100
     vertex,_=builder['capture']('vertex',flags,3);gc.collect()
     fragment,_=builder['capture']('fragment',flags,3);gc.collect()
     raw={}
     for stage,text in (('vertex',vertex),('fragment',fragment)):
      path=captured/f'raw-{flags:08x}.{stage}.glsl'
      with path.open('x',encoding='utf8',newline='\n')as f:f.write(text)
      raw[stage]=bind(path)
     for quality in range(4):
      final,allocations=rewrite['capture'](vertex,fragment,quality);gc.collect()
      stages={}
      for stage,text in final.items():
       path=captured/f'final-{flags:08x}-q{quality}.{stage}.glsl'
       with path.open('x',encoding='utf8',newline='\n')as f:f.write(text)
       stages[stage]=bind(path)
      text=final['vertex']+'\n'+final['fragment']
      import re
      baked=re.findall(r'ambEmissLight\s*=\s*AmbientLightColor[^;]*;',final['vertex'])
      assert len(baked)==1 and 'GlobalColor.xyz' in baked[0] and 'MaterialDiffuse.xyz' in baked[0]
      assert 'MaterialEmissive' not in baked[0],baked
      assert 'EnvMap'not in text and 'vE'not in text and 'Out_Spec'not in text and 'Bones['not in text
      assert ('uniform sampler2D Diffuse;'in final['fragment'])==textured
      assert ('DirLight2DiffuseColor'in final['vertex'])==(directional_count>=2)
      assert ('DirLight3DiffuseColor'in final['vertex'])==(directional_count>=3)
      prior=W/f'work/engine-upgrade-20261208/lighting/rewritten/actual-{flags:08x}-quality{quality}.vertex.glsl'
      prior_equal=None
      if prior.exists():
       prior_equal=prior.read_text('utf8')==final['vertex'];assert prior_equal
      key=(stages['vertex']['sha256'],stages['fragment']['sha256']);unique.add(key)
      rows.append({'name':f'0x{flags:x}-quality{quality}','flags':hex(flags),'GameQualityControlled':quality,'MPSettingControlled':3,
       'textured':textured,'fogFlag':fog,'alphaFlag':alpha,'directionalCount':directional_count,
       'BonesParameterPresent':False,'vertexColorSemanticFlag':True,'actualShaderBakedRGBBit':'0x8','GlobalColorAttributeMayStillSupplyAlpha':True,
       'rawStages':raw,'stages':stages,'gameRewriterAllocations':allocations,
       'nativeBakedAmbientStatement':baked[0],'nativeBakedAmbientUsesEmissive':False,'primaryWrapPresent':'rrWrap('in final['vertex'],'colorShoulderPresent':'rrShoulder('in final['vertex'],
       'priorCapturedNormalizedTextEqual':prior_equal})
     print(hex(flags),'Q0..3 captured',flush=True)
 report={'schema':'rrp-prelit-matte-native-profile-inventory-v1','status':'captured-not-GPU-qualified',
  'createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in (Path(__file__).resolve(),builder_path,rewrite_path)},
  'multiplayerSHA256':sha(builder['data']),'GameSHA256':sha(rewrite['data']),'exact243BinariesMatched':True,
  'MPVMMapBytes':0x4000000,'GameVMMapBytes':0x4000000,'VMInstancesDestroyedSequentially':True,
  'capturedSourceFilesUseLF':True,'profiles':rows,'profileCount':len(rows),'uniqueFinalPairCount':len(unique),
  'scope':'Exact bounded ARM64 native PRELIT shader-bit8 MP builder and final Game rewrite,96controlled flags/quality pairs, original baked-RGB ambient formula retained; no handwritten GLSL.',
  'excludedInitially':['Unlit/no-normal families; requires separate actual assignment proof','Bones/skinning flags0x80/0x100 and numeric Bones bounds','EnvMap/specular families0x40 already covered separately','Unknown/future builder strings'],
  'actualGame':False,'actualGLDriver':False,'AVDStarted':False,
  'limits':['Controlled flags are exact source-family evidence, not proof of actual model/material frequency or which world object uses them.',
   'Native stream append, formatting/libc and quality-selector boundaries are explicit existing capture stubs; no Android/JNI startup/GL/compiler/runtime hook execution.',
   'Compile/link/varying/fragment precision/normalmatrix/alpha/fog/lifecycle qualification remains required for any candidate.']}
 target=OUT/'prelit-profile-manifest.json';assert not target.exists()
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'manifest':bind(target),'profiles':len(rows),'uniqueFinalPairs':len(unique)}),flush=True)

if __name__=='__main__':main()
