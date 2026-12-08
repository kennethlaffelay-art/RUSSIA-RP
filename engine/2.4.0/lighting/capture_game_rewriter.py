"""Capture final shader text after exact pinned Game rewriter, own outputs only."""
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[2]
BASE=WS/'work/render-upgrade-20261207/materials'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 path=BASE/'capture_final_sources.py'
 ns={'__name__':'rrp_lighting_readonly_game_capture','__file__':str(path)}
 exec(compile(path.read_text('utf8'),str(path),'exec'),ns)
 report={'schema':'rrp-lighting-game-rewriter-capture-v1','baselineSHA256':sha(path),'gameSHA256':hashlib.sha256(ns['data']).hexdigest(),
  'method':'bounded exact ARM64 Game entry rewriter; no GLES/process/game execution','physicalGameFrameVerified':False,'profiles':[]}
 out=ROOT/'rewritten';out.mkdir(exist_ok=True)
 # The four controlled builder settings currently emit identical strings. Keep
 # every setting in evidence, but emit one deduplicated pair per Game quality.
 for vertex in sorted((ROOT/'captured').glob('*-setting0.vertex.glsl')):
  fragment=vertex.with_name(vertex.name.replace('.vertex.','.fragment.'))
  for quality in range(4):
   stages,allocs=ns['capture'](vertex.read_text('utf8'),fragment.read_text('utf8'),quality)
   row={'inputVertexSHA256':sha(vertex),'inputFragmentSHA256':sha(fragment),'controlledGameQuality':quality,'allocations':allocs,'stages':{}}
   for stage,text in stages.items():
    dest=out/(vertex.name.split('-setting')[0]+f'-quality{quality}.{stage}.glsl')
    dest.write_text(text,encoding='utf8',newline='\n')
    row['stages'][stage]={'file':str(dest.relative_to(ROOT)),'sha256':sha(dest),'bytes':dest.stat().st_size}
   report['profiles'].append(row)
 (ROOT/'game-rewriter-capture-proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'pairs':len(report['profiles']),'gameSHA256':report['gameSHA256']}))

if __name__=='__main__':main()
