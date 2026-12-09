"""Classify exact source captures, without treating flags alone as role proof."""
from pathlib import Path
import hashlib,json,re
OUT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 proof=json.loads((OUT/'final-capture-proof.json').read_text());rows=[]
 for r in proof['profiles']:
  v,f=((OUT/r['stages'][s]['file']).read_text('ascii')for s in('vertex','fragment'))
  bit6=bool(int(r['flags'],16)&0x40);vary=re.findall(r'varying\s+(?:(?:lowp|mediump|highp)\s+)?(?:float|vec[234])\s+(\w+)\s*;',v)
  row={'flags':r['flags'],'quality':r['controlledGameQuality'],'vertexSHA256':sha(v.encode()),'fragmentSHA256':sha(f.encode()),'waterBit19':bool(int(r['flags'],16)&0x80000),'bit6':bit6,'directionalCount':len(re.findall(r'uniform\s+vec3\s+DirLight(?:[23])?Direction\s*;',v)),'fog':'Out_FogAmt'in v,'skin':'Bones['in v,'varyingDeclarations':vary,'varyingConservativeVectors':len(vary),'nativePerFragmentReflection':'rrCoat'in f,'vertexSpecular':'Out_Spec='in v,'classification':'reject-native-unwritten-vE'if bit6 else'source-positive-clear6-Out_Refl','missingVaryingAssignment':bit6 and 'vE='not in re.sub(r'\s+','',v)}
  if bit6:assert row['missingVaryingAssignment']
  rows.append(row)
 result={'schema':'rrp-morning-reflection-profile-matrix-v1','profileCount':len(rows),'sourcePositivePairs':sum(not r['bit6']for r in rows),'rejectPairs':sum(r['bit6']for r in rows),'nativeQ2Q3PerFragmentReflectionPairs':sum(r['nativePerFragmentReflection']and not r['bit6']for r in rows),'shaderStageCaptured':True,'actualCompileOrLink':False,'actualPartRoleObserved':False,'profiles':rows}
 (OUT/'profile-matrix.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='profiles'}))
if __name__=='__main__':main()
