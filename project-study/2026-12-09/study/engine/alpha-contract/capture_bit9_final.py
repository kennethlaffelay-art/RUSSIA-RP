"""Preservation of the newly identified cutout-output-alpha interaction."""
from pathlib import Path
import importlib.util,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_bit9_final_base',OUT/'capture_final_alpha.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f);a=f.a
def main():
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:mp=z.read('lib/arm64-v8a/libmultiplayer.so');game=z.read('lib/arm64-v8a/libGame.so')
 assert a.sha(mp)==a.b.MP['arm64-v8a']and a.sha(game)==a.b.PINS['arm64-v8a'];ns=dict(vars(a.b.chain.capture));ns.update(dict(data=mp,elf=a.b.chain.base.audit.ELF(mp),struct=struct));mporigin=a.WS/'work/render-upgrade-20261207/materials/capture_builders.py';mpcapture,mph=f.collector(mporigin,ns)
 gs=dict(vars(a.b.chain.capture));gs.update(dict(data=game,elf=a.b.chain.base.audit.ELF(game),struct=struct));gorigin=a.WS/'work/render-upgrade-20261207/materials/capture_final_sources.py';rewrite,gh=f.collector(gorigin,gs)
 vs,_=mpcapture('vertex',0x243);fs,_=mpcapture('fragment',0x243);rows=[]
 for quality in range(4):
  final,allocs=rewrite(vs,fs,quality);assert'gl_FragColor.a < 0.5'in final['fragment']and'gl_FragColor.a = Out_Color.a;'in final['fragment'];rows.append(dict(flags='0x243',fixtureGameQuality=quality,fragmentUnchanged=final['fragment']==fs,fragmentSHA256=a.sha(final['fragment'].encode()),fragmentSource=final['fragment'],allocations=allocs))
 a.save('bit9-final-source-v1.json',dict(schema='rrp-alpha-cutout-output-preservation-v1',status='passed',ABI='arm64-v8a',MPSHA256=a.sha(mp),GameSHA256=a.sha(game),cases=rows,collectorOrigins=[a.pin(mporigin),a.pin(gorigin)],source=a.pin(Path(__file__)),nativeHostOrGameOrGLExecuted=False,limits=['Original MP builder plus current Game pre-existing source rewriter only, before final compile/link and owned candidate.','Bounded collectors and allocations are explicit models; quality is a controlled input. Physical pipeline/material flag selection remains unknown.']))
if __name__=='__main__':main()
