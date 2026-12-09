"""Capture native unlit/prelit references; no runtime shader or geometry change."""
from pathlib import Path
import gc,hashlib,importlib.util,json
R=Path(__file__).resolve().parent;G=R.parents[1];W=G.parents[1]
A=G/'research/graphics-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}

def main():
 out=R/'references';assert not out.exists();out.mkdir()
 spec=importlib.util.spec_from_file_location('rrp_reference_capture',A/'capture_matte_profiles.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
 bp=A/'helpers/capture_builders.py';rp=A/'helpers/capture_final_sources.py'
 builder=h.namespace(bp,'world_reference_builder')
 body=h.function(bp,'capture').replace('def capture(kind,flags):','def capture(kind,flags,quality):',1)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')";assert body.count(old)==1
 body=body.replace(old,"            assert name=='_Z22GetMobileEffectSettingv',repr(name)\n            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return")
 anchor='        if pc==end:uc.emu_stop();return';assert body.count(anchor)==1
 body=body.replace(anchor,"        if pc==0xc10000:\n            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return\n"+anchor)
 exec(compile(body,str(R/'bounded-builder'),'exec'),builder)
 rewrite=h.namespace(rp,'world_reference_rewriter');body=h.function(rp,'capture')
 for old,new in (('u.mem_map(0,0x8000000)','u.mem_map(0,0x4000000)'),('0x4000000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x4100000)','0x3e00000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x3d00000)'),('0x7000000','0x3f00000')):
  assert old in body;body=body.replace(old,new)
 exec(compile(body,str(R/'bounded-rewriter'),'exec'),rewrite)
 rows=[]
 for flags in(0x8,0xa,0x2a,0x6a,0x42a,0x42e):
  raw={}
  for kind in('vertex','fragment'):
   text,calls=builder['capture'](kind,flags,3);gc.collect();raw[kind]=text
   p=out/f'raw-{flags:08x}.{kind}.glsl';p.write_bytes(text.encode());assert p.stat().st_size<65536
  for quality in range(4):
   sources,allocations=rewrite['capture'](raw['vertex'],raw['fragment'],quality);gc.collect();stages={}
   for kind,text in sources.items():
    p=out/f'final-{flags:08x}-q{quality}.{kind}.glsl';p.write_bytes(text.encode());stages[kind]=bind(p)
   rows.append({'flags':hex(flags),'quality':quality,'stages':stages,'allocations':allocations,
    'normalAttributeDeclared':'attribute vec3 Normal;'in sources['vertex'],
    'DirUniformsDeclared':'DirLightDirection'in(sources['vertex']+sources['fragment']),
    'environmentDeclared':'EnvMap'in(sources['vertex']+sources['fragment'])})
  print(json.dumps({'captured':hex(flags),'qualities':4}),flush=True)
 report={'schema':'rrp-world-unlit-native-reference-v1','state':'research-only-no-runtime-change',
  'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__).resolve(),A/'capture_matte_profiles.py',bp,rp)},
  'MP_SHA256':sha(builder['data']),'Game_SHA256':sha(rewrite['data']),'mapBytesPerVM':67108864,'profiles':rows,
  'limits':['Controlled flags are native source references, not proof of actual model frequency.','No automatic normals/LIGHT flag changes, new uniform transport, actual Game, driver or component activation.','Native fixed-ID parameter producer/consumer and safe tagged role transport must be proved separately.']}
 p=R/'reference-manifest.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'manifest':bind(p),'profiles':len(rows)}))
if __name__=='__main__':main()
