"""Capture exact packaged Game rewrite for bit24 pairs; original outputs untouched."""
from pathlib import Path
import gc,hashlib,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];BASE=WS/'work/render-upgrade-20261207/materials'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 path=BASE/'capture_final_sources.py';ns={'__name__':'rrp_morning_game_rewrite','__file__':str(path)};exec(compile(path.read_text('utf8'),str(path),'exec'),ns)
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:current=z.read('lib/arm64-v8a/libGame.so')
 assert sha(current)==sha(ns['data'])=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
 out=ROOT/'rewritten';out.mkdir(exist_ok=True);rows=[];seen=set()
 capture=json.loads((ROOT/'capture-proof.json').read_text())
 for row in capture['profiles']:
  v,f=(ROOT/row['stages'][s]['file']for s in('vertex','fragment'));key=(row['flags'],row['stages']['vertex']['sha256'],row['stages']['fragment']['sha256'])
  if key in seen:continue
  seen.add(key)
  for quality in range(4):
   stages,allocs=ns['capture'](v.read_text('ascii'),f.read_text('ascii'),quality);result={'flags':row['flags'],'inputMPQuality':row['quality'],'controlledGameQuality':quality,'inputVertexSHA256':key[1],'inputFragmentSHA256':key[2],'allocations':allocs,'stages':{}}
   for stage,text in stages.items():
    raw=text.encode('ascii');name=f'actual-{int(row["flags"],16):08x}-mpq{row["quality"]}-gq{quality}.{stage}.glsl';(out/name).write_bytes(raw);result['stages'][stage]={'file':'rewritten/'+name,'sha256':sha(raw),'bytes':len(raw),'rrCoat':'rrCoat'in text,'Out_Refl':'Out_Refl'in text,'OutSpec':'Out_Spec'in text}
   rows.append(result);gc.collect()
 proof={'schema':'rrp-morning-bit24-Game-rewrite-capture-v1','GameSHA256':sha(current),'captureSourceSHA256':sha(path.read_bytes()),'actualGLExecuted':False,'nativeHostCodeLoaded':False,'profiles':rows}
 (ROOT/'final-capture-proof.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps({'pairs':len(rows),'rrCoatPairs':sum(r['stages']['fragment']['rrCoat']for r in rows)}))
if __name__=='__main__':main()
