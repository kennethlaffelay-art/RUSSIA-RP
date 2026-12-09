"""Preserve V4 point/disabled output while improving spot-angle normalization."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
OLD=W/'work/engine-lighting-lab-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 parent=OLD/'spot-prototype-v4-manifest.json';assert sha(parent.read_bytes())=='d8ec37f02a949d9e4679834c720b6c91b6d17fdc445094e986f4341b1200afc8';m=json.loads(parent.read_bytes());out=R/'shaders';out.mkdir(exist_ok=True);rows=[]
 for row in m['profiles']:
  stages={}
  for kind,b in row['candidate'].items():
   p=W/b['path'];raw=p.read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];text=raw.decode()
   if kind=='fragment':
    a='rrpH_Axis*=inversesqrt(dot(rrpH_Axis,rrpH_Axis));';b2='rrpH_Axis/=sqrt(dot(rrpH_Axis,rrpH_Axis));';assert text.count(a)==3;text=text.replace(a,b2)
    a='dot(-rrpW_To*inversesqrt(rrpW_D2),rrpH_Axis)';b2='dot(-rrpW_To/sqrt(rrpW_D2),rrpH_Axis)';assert text.count(a)==3;text=text.replace(a,b2)
   dest=out/f"{row['flags']}-q{row['quality']}.{kind}.glsl";assert not dest.exists();dest.write_bytes(text.encode());stages[kind]=bind(dest)
  rows.append({**row,'parentV4':row['candidate'],'candidate':stages})
 result={**m,'schema':'rrp-world-spot-face-prototype-v5','parent':bind(parent),'generator':bind(Path(__file__).resolve()),'profiles':rows,'runtimeEnabled':False,'actualGame':False,'changes':['Only spot-axis and spot-direction normalization use sqrt division.','All original V3 point Lambert/normal/radial math remains exact, including spotMask0 and disabled baseline.','Addresses measured SwiftShader rsqrt norm/dot bias; narrow-cone qualification remains pending.'],'inheritedParentGenerator':m['generator']}
 target=R/'spot-prototype-v5-manifest.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'manifest':bind(target),'profiles':len(rows),'runtimeEnabled':False}))
if __name__=='__main__':main()
