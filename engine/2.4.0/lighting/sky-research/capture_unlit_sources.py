"""Capture controlled generic color families; do not assert live sky draw flags."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
BASE=WS/'work/render-upgrade-20261207/materials'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    ns={'__name__':'rrp_sky_readonly_builder','__file__':str(BASE/'capture_builders.py')}
    src=(BASE/'capture_builders.py').read_text();exec(compile(src,str(BASE/'capture_builders.py'),'exec'),ns)
    game={'__name__':'rrp_sky_readonly_rewriter','__file__':str(BASE/'capture_final_sources.py')}
    gs=(BASE/'capture_final_sources.py').read_text();exec(compile(gs,str(BASE/'capture_final_sources.py'),'exec'),game)
    out=ROOT/'controlled-shaders';out.mkdir(exist_ok=True)
    report={'schema':'rrp-controlled-unlit-shader-captures-v1','nativeGameFrameFlagsObserved':False,
        'multiplayerSHA256':sha(ns['data']),'gameSHA256':sha(game['data']),
        'builderScriptSHA256':sha(src.encode()),'rewriterScriptSHA256':sha(gs.encode()),
        'scope':'Exact builder and Game rewriter bytes, controlled generic color flags0x10/0x30. These are comparison families, not proof of actual sky program selection.',
        'profiles':[]}
    for flags in (0x10,0x30):
        v,vc=ns['capture']('vertex',flags);f,fc=ns['capture']('fragment',flags)
        for quality in range(4):
            stages,allocs=game['capture'](v,f,quality);row={'flags':hex(flags),'controlledQuality':quality,'stages':{},'rewriterAllocations':allocs}
            for stage,text in stages.items():
                path=out/f'flags-{flags:08x}-quality{quality}.{stage}.glsl';path.write_text(text,encoding='utf8',newline='\n')
                row['stages'][stage]={'file':str(path.relative_to(ROOT)).replace('\\','/'),'bytes':len(text.encode()),'sha256':sha(text.encode()),'hasSkySpecificUniform':any(x in text for x in ('SkyTop','SkyBottom','SunDirection','TimeCycle','CloudCoverage')),'hasGlobalColorAttributeOrVarying':'GlobalColor'in text or'Out_Color'in text}
            report['profiles'].append(row)
    (ROOT/'controlled-shader-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'capturedPairs':8,'actualSkyProgramSelectionProven':False,'productionModified':False}))
if __name__=='__main__':main()
