"""Bounded pinned ARM64 shader-builder research; never loads native Game/MP.
Only this folder is written. The old capture is reused unchanged except for
the previously unsupported GetMobileEffectSetting stub, varied explicitly.
"""
from pathlib import Path
import ast,datetime,hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
WS=ROOT.parents[2]
BASE=WS/'work/render-upgrade-20261207/materials'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 source=(BASE/'capture_builders.py').read_text('utf8')
 namespace={'__name__':'rrp_lighting_readonly_baseline','__file__':str(BASE/'capture_builders.py')}
 exec(compile(source,str(BASE/'capture_builders.py'),'exec'),namespace)
 function=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef)and x.name=='capture')
 body=ast.get_source_segment(source,function)
 body=body.replace('def capture(kind,flags):','def capture(kind,flags,quality):',1)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')"
 new="""            assert name=='_Z22GetMobileEffectSettingv',repr(name)
            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return"""
 assert body.count(old)==1
 body=body.replace(old,new)
 anchor='        if pc==end:uc.emu_stop();return'
 assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(ROOT/'controlled_capture_function'),'exec'),namespace)
 capture=namespace['capture']
 report={'schema':'rrp-lighting-builder-capture-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'method':'bounded ARM64 Unicorn execution of pinned multiplayer source builder; exact GetMobileEffectSetting symbol returns controlled0/1/2/3',
  'baselineCaptureSHA256':sha(BASE/'capture_builders.py'),'multiplayerSHA256':hashlib.sha256(namespace['data']).hexdigest(),
  'physicalGameFrameVerified':False,'nativeCodeLoadedOnHost':False,'profiles':[]}
 out=ROOT/'captured';out.mkdir(exist_ok=True)
 for flags in (0x2042,0x2062,0x2462,0x20c2,0x2142,0x2162,0x2002,0x2022):
  for quality in range(4):
   row={'flags':hex(flags),'controlledQuality':quality,'stages':{}}
   for stage in ('vertex','fragment'):
    try:
     text,calls=capture(stage,flags,quality)
     name=f'actual-{flags:08x}-setting{quality}.{stage}.glsl'
     p=out/name;p.write_text(text,encoding='utf8',newline='\n')
     row['stages'][stage]={'file':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size,'appendCalls':calls}
    except Exception as e:row['stages'][stage]={'error':str(e)}
   report['profiles'].append(row)
 (ROOT/'builder-capture-proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({row['flags']+'-q'+str(row['controlledQuality']):{k:('ok'if'file'in v else v['error'])for k,v in row['stages'].items()}for row in report['profiles']},indent=2))

if __name__=='__main__':main()
