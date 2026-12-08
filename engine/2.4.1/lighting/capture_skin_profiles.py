"""Capture exact skinned MP builder + final Game rewrite with controlled
exported Game RQMaxBones input. Only this lighting folder is written.
"""
from pathlib import Path
import ast,hashlib,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[2]
BASE=WS/'work/render-upgrade-20261207/materials'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 path=BASE/'capture_builders.py';source=path.read_text('utf8')
 ns={'__name__':'rrp_skin_builder_capture','__file__':str(path)}
 exec(compile(source,str(path),'exec'),ns)
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.2.1.apk')as z:game=z.read('lib/arm64-v8a/libGame.so')
 gameELF=ns['ELF'](game);maxBones=gameELF.by_name['RQMaxBones'];assert maxBones['size']==4 and maxBones['address']==0x896140
 ns['RQ_MAX_BONES']=maxBones['address']
 function=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef)and x.name=='capture')
 body=ast.get_source_segment(source,function).replace('def capture(kind,flags):','def capture(kind,flags,quality,boneCount):',1)
 marker='    u.reg_write(UC_ARM64_REG_SP,0xf00000);'
 assert body.count(marker)==1
 body=body.replace(marker,"    u.mem_write(RQ_MAX_BONES,struct.pack('<I',boneCount))\n"+marker)
 old="            raise RuntimeError(f'controlled dlsym dependency {name}')"
 assert body.count(old)==1
 body=body.replace(old,"""            assert name=='_Z22GetMobileEffectSettingv',repr(name)
            uc.reg_write(UC_ARM64_REG_X0,0xc10000);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return""")
 anchor='        if pc==end:uc.emu_stop();return'
 assert body.count(anchor)==1
 body=body.replace(anchor,"""        if pc==0xc10000:
            uc.reg_write(UC_ARM64_REG_W0,quality);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37f3e0: # Exact PLT basic_ostream::operator<<(int)
            value=uc.reg_read(UC_ARM64_REG_W1);assert value==boneCount*3,(value,boneCount)
            pieces.append(str(value));calls.append({'returnPC':hex(uc.reg_read(UC_ARM64_REG_X30)),'integerAppend':value})
            uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
"""+anchor)
 exec(compile(body,str(ROOT/'controlled_skin_capture'),'exec'),ns)
 rewritePath=BASE/'capture_final_sources.py';rewrite={'__name__':'rrp_skin_game_rewrite','__file__':str(rewritePath)}
 exec(compile(rewritePath.read_text('utf8'),str(rewritePath),'exec'),rewrite)
 out=ROOT/'skin-captured';out.mkdir(exist_ok=True)
 report={'schema':'rrp-skin-lighting-source-capture-v1','baselineBuilderSHA256':sha(path),'baselineRewriterSHA256':sha(rewritePath),
  'multiplayerSHA256':hashlib.sha256(ns['data']).hexdigest(),'gameSHA256':hashlib.sha256(game).hexdigest(),
  'controlledGameInput':maxBones,'controlledBoneCounts':[16,32,64],'g_libGTASAEmulatedBase':0,
  'boneLengthDerivation':ns['disassemble'](ns['elf'],{'address':0x1ba4b4,'size':16}),
  'nativeCodeLoadedOnHost':False,'physicalGameFrameVerified':False,'profiles':[]}
 flagsList=(0x20c2,0x2142,0x20e2,0x2162,0x24c2,0x2542,0x24e2,0x2562,0x2166,0x2566)
 for flags in flagsList:
  for bones in(16,32,64):
   v,vc=ns['capture']('vertex',flags,3,bones);f,fc=ns['capture']('fragment',flags,3,bones)
   assert f'Bones[{bones*3}]'in v
   for quality in range(4):
    final,allocs=rewrite['capture'](v,f,quality)
    row={'flags':hex(flags),'controlledMPSetting':3,'controlledRQMaxBones':bones,'controlledGameQuality':quality,'stages':{}}
    for kind,text in final.items():
     p=out/f'actual-{flags:08x}-bones{bones}-quality{quality}.{kind}.glsl';p.write_text(text,encoding='utf8',newline='\n')
     row['stages'][kind]={'file':str(p.relative_to(ROOT)),'sha256':sha(p),'bytes':p.stat().st_size}
    report['profiles'].append(row)
 (ROOT/'skin-capture-proof.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'pairs':len(report['profiles']),'RQMaxBones':maxBones,'runtimeGameExecuted':False}))

if __name__=='__main__':main()
