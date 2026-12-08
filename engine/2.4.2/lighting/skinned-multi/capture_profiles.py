"""Bounded native MP builder + Game rewriter; never loads native code on host.
Only NEW evening files are written. Quality/bone inputs are synthetic controls.
"""
from pathlib import Path
import ast, hashlib, json, sys, zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
WS=ROOT.parents[3]
OLD=WS/'work/engine-upgrade-20261208'
BASE=WS/'work/render-upgrade-20261207/materials'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 path=BASE/'capture_builders.py'; source=path.read_text('utf8')
 ns={'__name__':'rrp_evening_capture','__file__':str(path)}
 exec(compile(source,str(path),'exec'),ns)
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.2.1.apk')as z:game=z.read('lib/arm64-v8a/libGame.so')
 ge=ns['ELF'](game); mb=ge.by_name['RQMaxBones']; assert mb['size']==4 and mb['address']==0x896140
 ns['RQ_MAX_BONES']=mb['address']
 fn=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef)and x.name=='capture')
 body=ast.get_source_segment(source,fn).replace('def capture(kind,flags):','def capture(kind,flags,quality,boneCount):',1)
 anchor='    u.reg_write(UC_ARM64_REG_SP,0xf00000);'; assert body.count(anchor)==1
 body=body.replace(anchor,"    u.mem_write(RQ_MAX_BONES,struct.pack('<I',boneCount))\n"+anchor)
 anchor="            raise RuntimeError(f'controlled dlsym dependency {name}')";assert body.count(anchor)==1
 body=body.replace(anchor,"            assert name=='_Z22GetMobileEffectSettingv',repr(name)\n            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return")
 anchor='        if pc==end:uc.emu_stop();return';assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37f3e0:
            value=uc.reg_read(UC_ARM64_REG_W1);assert value==boneCount*3,(value,boneCount)
            pieces.append(str(value));calls.append({'returnPC':hex(uc.reg_read(UC_ARM64_REG_X30)),'integerAppend':value})
            uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(ROOT/'controlled_capture'),'exec'),ns)
 rp=BASE/'capture_final_sources.py'; rn={'__name__':'rrp_evening_rewriter','__file__':str(rp)}
 exec(compile(rp.read_text('utf8'),str(rp),'exec'),rn)
 out=ROOT/'captured';out.mkdir(exist_ok=True)
 report={'schema':'rrp-evening-skinned-multi-capture-v1','builderSHA256':sha(path),'rewriterSHA256':sha(rp),'multiplayerSHA256':hashlib.sha256(ns['data']).hexdigest(),'gameSHA256':hashlib.sha256(game).hexdigest(),'controlledMPSetting':3,'boneCounts':[16,32,64],'qualityValues':[0,1,2,3],'nativeCodeLoadedOnHost':False,'physicalGameFrameVerified':False,'profiles':[]}
 baseFlags=(0x20c2,0x2142,0x20e2,0x2162,0x24c2,0x2542,0x24e2,0x2562,0x2166,0x2566)
 for base in baseFlags:
  for lights in(2,3):
   flags=base|(0x4000 if lights==2 else 0xc000)
   for bones in(16,32,64):
    v,_=ns['capture']('vertex',flags,3,bones); f,_=ns['capture']('fragment',flags,3,bones)
    assert f'Bones[{bones*3}]'in v
    for q in range(4):
     final,_=rn['capture'](v,f,q)
     row={'flags':hex(flags),'baseFlags':hex(base),'directionalCount':lights,'controlledRQMaxBones':bones,'controlledGameQuality':q,'stages':{}}
     for kind,text in final.items():
      p=out/f'flags-{flags:08x}-bones{bones}-quality{q}.{kind}.glsl';p.write_text(text,encoding='utf8',newline='\n')
      row['stages'][kind]={'file':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}
     report['profiles'].append(row)
 (ROOT/'capture-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'pairs':len(report['profiles']),'nativeCodeLoadedOnHost':False}))
if __name__=='__main__':main()
