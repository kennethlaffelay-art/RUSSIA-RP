"""Capture controlled MP/Game multi-directional families without runtime edits."""
from pathlib import Path
import ast,hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];BASE=WS/'work/render-upgrade-20261207/materials'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    # Reuse the already reviewed controlled-bones capture setup, before its
    # output loop. This executes baseline helper definitions only, not main.
    script=ROOT.parent/'capture_skin_profiles.py';source=script.read_text()
    tree=ast.parse(source);f=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
    body=ast.get_source_segment(source,f);body=body[:body.index(" out=ROOT/'skin-captured'")]
    body=body.replace('def main():','def prepare():',1)+'\n return ns,rewrite\n'
    ns0={'ROOT':ROOT,'WS':WS,'BASE':BASE,'ast':ast,'hashlib':hashlib,'json':json,'sys':sys,'zipfile':__import__('zipfile'),'sha':lambda p:sha(Path(p).read_bytes())}
    exec(compile(body,str(script)+'[setup-only]','exec'),ns0);builder,rewrite=ns0['prepare']()
    profiles=[];out=ROOT/'multi-captured';out.mkdir(exist_ok=True)
    for flags in(0x2042,0x6042,0xe042,0x2062,0x6062,0xe062,0x20c2,0x60c2,0xe0c2,0x2142,0x6142,0xe142):
        v,_=builder['capture']('vertex',flags,3,32);f,_=builder['capture']('fragment',flags,3,32)
        for quality in range(4):
            stages,allocs=rewrite['capture'](v,f,quality);row={'flags':hex(flags),'GameQualityControlled':quality,'MPSettingControlled':3,'RQMaxBonesControlled':32,'stages':{}}
            for stage,text in stages.items():
                path=out/f'flags-{flags:08x}-quality{quality}.{stage}.glsl';path.write_text(text,encoding='utf8',newline='\n')
                row['stages'][stage]={'file':path.relative_to(ROOT).as_posix(),'sha256':sha(text.encode()),'bytes':len(text.encode()),
                    'primaryDirUniform':'DirLightDiffuseColor'in text,'secondDirUniform':'DirLight2DiffuseColor'in text,'thirdDirUniform':'DirLight3DiffuseColor'in text,
                    'secondaryColorInFragment':stage=='fragment'and('DirLight2DiffuseColor'in text or'DirLight3DiffuseColor'in text)}
            profiles.append(row)
    report={'schema':'rrp-native-controlled-multi-directional-shader-captures-v1','productionModified':False,'hooksInstalled':0,'actualGameFrameOrShaderFlagAssignmentProven':False,
        'multiplayerSHA256':sha(builder['data']),'GameSHA256':sha(rewrite['data']),
        'controlledFlags':'bit13primary,bit14second,bit15third inferred from exact appended uniform names; live RW-light-to-flag mapping not yet established.',
        'profiles':profiles,'setupScriptSHA256':sha(script.read_bytes())}
    (ROOT/'multi-shader-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'pairs':len(profiles),'profiles':[(r['flags'],r['stages']['vertex']['secondDirUniform'],r['stages']['vertex']['thirdDirUniform'])for r in profiles if r['GameQualityControlled']==3]}))
if __name__=='__main__':main()
