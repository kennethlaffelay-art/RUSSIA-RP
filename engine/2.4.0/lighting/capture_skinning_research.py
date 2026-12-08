"""Research-only exact string-builder capture with bounded ostream integer stub.
No arbitrary constructor/helper is emulated; negative results are retained.
"""
from pathlib import Path
import ast,hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[2]
BASE=WS/'work/render-upgrade-20261207/materials'

def main():
 path=BASE/'capture_builders.py';source=path.read_text('utf8')
 ns={'__name__':'rrp_skinning_readonly_research','__file__':str(path)}
 exec(compile(source,str(path),'exec'),ns)
 function=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef)and x.name=='capture')
 body=ast.get_source_segment(source,function).replace('def capture(kind,flags):','def capture(kind,flags,quality):',1)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')"
 assert body.count(old)==1
 body=body.replace(old,"""            assert name=='_Z22GetMobileEffectSettingv',repr(name)
            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return""")
 anchor='        if pc==end:uc.emu_stop();return'
 assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37f3e0: # Exact PLT basic_ostream::operator<<(int), symbol proved.
            value=uc.reg_read(UC_ARM64_REG_W1);assert 0<=value<=256,value
            pieces.append(str(value));calls.append({'returnPC':hex(uc.reg_read(UC_ARM64_REG_X30)),'integerAppend':value})
            uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(ROOT/'controlled_skinning_capture'),'exec'),ns)
 capture=ns['capture'];out=ROOT/'skinning-research';out.mkdir(exist_ok=True)
 report={'schema':'rrp-lighting-skinning-research-v1','baselineSHA256':hashlib.sha256(path.read_bytes()).hexdigest(),'multiplayerSHA256':hashlib.sha256(ns['data']).hexdigest(),
  'integerStubSymbol':'_ZNSt6__ndk113basic_ostreamIcNS_11char_traitsIcEEElsEi','nativeCodeLoaded':False,'integrated':False,'profiles':[]}
 for flags in(0x20c2,0x2142,0x2162,0x24c2,0x2542,0x2546):
  row={'flags':hex(flags),'controlledSetting':3,'stages':{}}
  for kind in('vertex','fragment'):
   try:
    text,calls=capture(kind,flags,3);p=out/f'actual-{flags:08x}.{kind}.glsl';p.write_text(text,encoding='utf8',newline='\n')
    row['stages'][kind]={'file':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'integerAppends':[c['integerAppend']for c in calls if'integerAppend'in c]}
   except Exception as e:row['stages'][kind]={'error':str(e)}
  report['profiles'].append(row)
 (ROOT/'skinning-research-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))

if __name__=='__main__':main()
