"""Freeze exact captured non-water Out_Refl profiles; never infer part roles."""
from pathlib import Path
import hashlib,json
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
CAPTURE=ROOT/'research/car-feasibility'
FLAGS={0x1002022,0x1002422,0x1006022,0x1006422,0x100e022,0x100e422}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 proof=json.loads((CAPTURE/'final-capture-proof.json').read_text());pairs=[];seen={};rows=[]
 for r in proof['profiles']:
  if int(r['flags'],16)not in FLAGS:continue
  stages=[(CAPTURE/r['stages'][s]['file']).read_bytes()for s in('vertex','fragment')]
  assert [sha(b)for b in stages]==[r['stages'][s]['sha256']for s in('vertex','fragment')]
  key=tuple(sha(b)for b in stages)
  if key not in seen:seen[key]=len(pairs);pairs.append((r,stages))
  rows.append({'flags':r['flags'],'quality':r['controlledGameQuality'],'profile':seen[key],'vertexSHA256':key[0],'fragmentSHA256':key[1]})
 assert len(rows)==24 and len(pairs)==24
 text='#pragma once\n#include <cstddef>\nnamespace rrp::materials::car_detail {\nstruct KnownPair {unsigned flags,quality;const char* vertex;const char* fragment;};\ninline constexpr KnownPair knownPairs[]={\n'
 for r,stages in pairs:
  v,f=(b.decode('ascii')for b in stages);assert ')RRPGLSL"'not in v+f
  text+=f'{{{r["flags"]},{r["controlledGameQuality"]},R"RRPGLSL({v})RRPGLSL",R"RRPGLSL({f})RRPGLSL"}},\n'
 text+='};\ninline constexpr std::size_t knownPairCount=sizeof(knownPairs)/sizeof(knownPairs[0]);\n}\n'
 (OUT/'known_car_profiles.h').write_bytes(text.encode('ascii'))
 report={'schema':'rrp-car-OutRefl-exact-profiles-v1','captureProofSHA256':sha((CAPTURE/'final-capture-proof.json').read_bytes()),'GameSHA256':proof['GameSHA256'],'waterBit19':False,'environmentBit6':False,'staticOnly':True,'exactRows':rows,'uniquePairs':24,'knownHeaderSHA256':sha(text.encode('ascii')),'generatorSHA256':sha(Path(__file__).read_bytes()),'physicalCarMaterialAssignmentProven':False}
 (OUT/'profiles.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'rows':len(rows),'uniquePairs':len(pairs),'headerSHA256':report['knownHeaderSHA256']}))
if __name__=='__main__':main()
