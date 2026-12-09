"""One current MP ARM64 fragment-builder alpha flag census, before stream finalization.
Reuses the existing bounded collector function by AST, never its old APK top level.
String append/format boundaries are explicit; no GL compiler, host Game or hooks.
"""
from pathlib import Path
from datetime import datetime,timezone
import ast,importlib.util,json,re,struct,zipfile
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_alpha_inventory',OUT/'inspect_alpha.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def main():
 origin=a.WS/'work/render-upgrade-20261207/materials/capture_builders.py';text=origin.read_text(encoding='utf-8-sig');fn=next(x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef)and x.name=='capture');code=ast.get_source_segment(text,fn)
 with zipfile.ZipFile(a.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:data=z.read('lib/arm64-v8a/libmultiplayer.so')
 assert a.sha(data)==a.b.MP['arm64-v8a'];e=a.b.chain.base.audit.ELF(data)
 ns=dict(vars(a.b.chain.capture));ns.update(dict(data=data,elf=e,struct=struct))
 exec(compile(code,str(origin)+'::capture','exec'),ns)
 rows=[];baseline=None
 for flags in[0x42]+[0x42|(1<<i)for i in range(24)if not 0x42&(1<<i)]:
  try:
   source,calls=ns['capture']('fragment',flags)
   if baseline is None:baseline=source
   compact=re.sub(r'\s+','',source)
   rows.append(dict(flags=hex(flags),addedBits=hex(flags^0x42),sourceSHA256=a.sha(source.encode()),bytes=len(source),hasDiscard='discard'in source,alphaStatements=[x.strip()for x in source.split(';')if any(t in x for t in('discard','Alpha','fcolor.a','fcolor.w'))],fragmentSource=source,appendCount=len(calls)))
  except Exception as error:rows.append(dict(flags=hex(flags),addedBits=hex(flags^0x42),collectorStoppedAtUnmodeledBoundary=str(error)[:350]))
 report=dict(schema='rrp-current-mp-fragment-alpha-builder-v1',createdUTC=datetime.now(timezone.utc).isoformat(),MPSHA256=a.sha(data),ABI='arm64-v8a',nativeHostOrGameOrGLExecuted=False,originCollector=a.pin(origin),collectorFunctionASTSourceSHA256=a.sha(code.encode()),cases=rows,limits=['Only unchanged MP ARM64 builder control and append-helper instructions execute. Stream construction/finalization and bounded C library operations are explicit collector boundaries from the pinned origin harness.','This captures MP builder text before the separate Game shader rewriter and owned source candidate/driver compilation. It is not the final linked shader or a proof that the MP builder hook is active.','Flags are controlled baseline0x42 plus individual bits, not actual draw flags of a selected car, skin, object or material. An unmodeled helper stop is a collector limit, not a game crash.','ARM32 builders are statically inventoried, not executed by this alpha-only collector.'])
 a.save('fragment-builder-alpha-v1.json',report)
 print(json.dumps({'cases':len(rows),'discardCases':[(x['flags'],x.get('alphaStatements'))for x in rows if x.get('hasDiscard')],'unmodeledCases':[x['flags']for x in rows if'collectorStoppedAtUnmodeledBoundary'in x]}))
if __name__=='__main__':main()
