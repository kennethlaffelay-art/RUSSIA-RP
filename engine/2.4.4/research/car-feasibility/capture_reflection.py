"""Read-only bounded source-builder captures for existing bit24 reflection family."""
from pathlib import Path
import ast,gc,hashlib,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];BASE=WS/'work/render-upgrade-20261207/materials'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 source=(BASE/'capture_builders.py').read_text('utf8');ns={'__name__':'rrp_morning_readonly_capture','__file__':str(BASE/'capture_builders.py')}
 exec(compile(source,str(BASE/'capture_builders.py'),'exec'),ns)
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:current=z.read('lib/arm64-v8a/libmultiplayer.so')
 assert sha(current)==sha(ns['data'])=='2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd'
 fn=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef)and x.name=='capture');body=ast.get_source_segment(source,fn)
 body=body.replace('def capture(kind,flags):','def capture(kind,flags,quality):',1)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')";new="""            assert name=='_Z22GetMobileEffectSettingv',repr(name)
            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return"""
 assert body.count(old)==1;body=body.replace(old,new)
 anchor='        if pc==end:uc.emu_stop();return';assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(ROOT/'controlled_capture_function'),'exec'),ns)
 out=ROOT/'captured';out.mkdir(exist_ok=True);rows=[]
 for flags in(0x1000062,0x1002022,0x1002062,0x1002462,0x1006062,0x1006462,0x100e062,0x100e462,0x1000022,0x1002422,0x1006022,0x1006422,0x100e022,0x100e422):
  for quality in range(4):
   row={'flags':hex(flags),'quality':quality,'stages':{}}
   for stage in('vertex','fragment'):
    try:
     text,calls=ns['capture'](stage,flags,quality);raw=text.encode('ascii');name=f'actual-{flags:08x}-q{quality}.{stage}.glsl';(out/name).write_bytes(raw)
     row['stages'][stage]={'file':'captured/'+name,'sha256':sha(raw),'bytes':len(raw),'Out_Refl':'Out_Refl'in text,'vE':'varying mediump vec3 vE;'in text,'appendCalls':calls}
    except Exception as e:row['stages'][stage]={'error':str(e)}
    gc.collect()
   rows.append(row)
 result={'schema':'rrp-morning-bit24-source-capture-v1','sourceBuilderSHA256':sha(source.encode()),'multiplayerSHA256':sha(current),'controlledQuality':[0,1,2,3],'flagsWaterBit19Clear':True,'nativeHostCodeLoaded':False,'GLExecuted':False,'oldStagesModified':False,'method':'Same pinnedARM64 append-builder VM; exactGetMobileEffectSetting dependency alone controlled. No Android startup.','profiles':rows}
 (ROOT/'capture-proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'profiles':len(rows),'positivePairs':sum(all('file'in s for s in r['stages'].values())for r in rows),'OutReflPairs':sum(all(s.get('Out_Refl')for s in r['stages'].values())for r in rows)}))
if __name__=='__main__':main()
