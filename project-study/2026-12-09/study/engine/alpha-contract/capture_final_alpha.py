"""Two alpha source controls through current MP builder and Game rewriter.
Only existing collector functions are AST-extracted; no old APK code is loaded.
"""
from pathlib import Path
import ast,importlib.util,json,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_final_inputs',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def collector(path,ns):
 text=path.read_text(encoding='utf-8-sig');fn=next(x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef)and x.name=='capture');code=ast.get_source_segment(text,fn);exec(compile(code,str(path)+'::capture','exec'),ns);return ns['capture'],a.sha(code.encode())
def main():
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:mp=z.read('lib/arm64-v8a/libmultiplayer.so');game=z.read('lib/arm64-v8a/libGame.so')
 assert a.sha(mp)==a.b.MP['arm64-v8a']and a.sha(game)==a.b.PINS['arm64-v8a']
 ns=dict(vars(a.b.chain.capture));ns.update(dict(data=mp,elf=a.b.chain.base.audit.ELF(mp),struct=struct))
 origin=a.WS/'work/render-upgrade-20261207/materials/capture_builders.py';mpcapture,mph=collector(origin,ns)
 gs=dict(vars(a.b.chain.capture));gs.update(dict(data=game,elf=a.b.chain.base.audit.ELF(game),struct=struct))
 gorigin=a.WS/'work/render-upgrade-20261207/materials/capture_final_sources.py';rewrite,gh=collector(gorigin,gs)
 rows=[]
 for flags in(0x42,0x43):
  vs,_=mpcapture('vertex',flags);fs,_=mpcapture('fragment',flags)
  for quality in range(4):
   final,allocs=rewrite(vs,fs,quality);assert ('discard'in final['fragment'])==bool(flags&1)
   if flags&1:assert 'gl_FragColor.a < 0.2'in final['fragment']
   rows.append(dict(flags=hex(flags),fixtureGameQuality=quality,fragmentUnchangedByGameRewriter=final['fragment']==fs,vertexUnchangedByGameRewriter=final['vertex']==vs,fragmentSHA256=a.sha(final['fragment'].encode()),vertexSHA256=a.sha(final['vertex'].encode()),fragmentSource=final['fragment'],hasDiscard='discard'in final['fragment'],allocations=allocs))
 a.save('final-alpha-source-v1.json',dict(schema='rrp-current-alpha-source-game-rewrite-v1',status='passed',ABI='arm64-v8a',MPSHA256=a.sha(mp),GameSHA256=a.sha(game),cases=rows,MPCollectorOrigin=a.pin(origin),GameCollectorOrigin=a.pin(gorigin),MPCollectorFunctionSHA256=mph,GameCollectorFunctionSHA256=gh,nativeHostOrGameOrGLExecuted=False,limits=['Original MP builder appends and current Game pre-existing source rewriter execute only in bounded Unicorn guest memory. C++ stream construction/finalization, allocation and original Build entry are explicit recording/stop boundaries.','Controlled quality0..3, two flags0x42/0x43 and no real GL compiler/context. This is source preservation, not linked shader or actual draw selection.','The later owned frozen material-link candidate transform is reviewed separately as source eligibility/edit policy, not executed or promoted to active on-device state.','ARM32 alpha builders remain static inventory; native alpha state/codec leaves are independently tested on both ABIs.']))
if __name__=='__main__':main()
