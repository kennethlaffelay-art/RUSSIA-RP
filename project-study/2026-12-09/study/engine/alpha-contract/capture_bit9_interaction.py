"""Append-only alpha bit0+bit9 interaction, outside the single-bit census."""
from pathlib import Path
import ast,importlib.util,re,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_game_interaction',OUT/'capture_game_alpha.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g);a=g.a
def main():
 report=dict(schema='rrp-alpha-bit0-bit9-source-interaction-v1',status='passed-bounded-capture',nativeHostOrGameOrGLExecuted=False,Game={})
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in a.b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert a.sha(data)==pin;v=g.VM(data);rows=[]
   for cap in(0,1):
    for chip in(0,3):
     v.reset();v.u.mem_write(v.e.by_name['RQCaps']['address']+11,bytes([cap]));v.chip=chip;v.pieces=[];v.phase='builder';v.call('_Z16BuildPixelSourcej',[0x243]);src=''.join(v.pieces);assert'discard'in src
     rows.append(dict(flags='0x243',fixtureCaps11=cap,fixtureChip=chip,sourceSHA256=a.sha(src.encode()),source=src,alphaStatements=[x[-280:]+';'for x in re.sub(r'\s+','',src).split(';')if any(t in x for t in('discard','fcolor.a','gl_FragColor.a','AlphaModulate'))]))
   report['Game'][abi]=dict(GameSHA256=pin,cases=rows)
  mp=z.read('lib/arm64-v8a/libmultiplayer.so');assert a.sha(mp)==a.b.MP['arm64-v8a']
 origin=a.WS/'work/render-upgrade-20261207/materials/capture_builders.py';text=origin.read_text(encoding='utf-8-sig');fn=next(x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef)and x.name=='capture');code=ast.get_source_segment(text,fn);ns=dict(vars(a.b.chain.capture));ns.update(dict(data=mp,elf=a.b.chain.base.audit.ELF(mp),struct=struct));exec(compile(code,str(origin)+'::capture','exec'),ns);src,calls=ns['capture']('fragment',0x243)
 report['MP_ARM64']=dict(MPSHA256=a.sha(mp),flags='0x243',source=src,sourceSHA256=a.sha(src.encode()),origin=a.pin(origin),alphaStatements=[x[-280:]+';'for x in re.sub(r'\s+','',src).split(';')if any(t in x for t in('discard','fcolor.a','gl_FragColor.a','AlphaModulate'))])
 report['limits']=['Only the additional controlled0x243 combination; baseline0x43 and no-alpha controls are separately pinned.','Original generators, before final Game source rewrite/owned candidate/compiler. No active pipeline or real driver state is inferred.','Bit9 remains numerically named; all producer semantics and interactions are not exhausted.'];report['source']=a.pin(Path(__file__));a.save('bit9-source-interaction-v1.json',report)
 print({abi:[x['alphaStatements']for x in row['cases']]for abi,row in report['Game'].items()},report['MP_ARM64']['alphaStatements'])
if __name__=='__main__':main()
