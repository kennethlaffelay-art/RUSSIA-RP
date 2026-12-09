"""Derive a precision candidate without changing the saved V2 failure."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
OLD=W/'work/engine-sky-lab-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 parent=OLD/'sky-cloud-shader-manifest-v2.json';assert sha(parent.read_bytes())=='7fb2922c7088ba4a8d7bae296c976400c63ead1635c37a53188c19e7eb030eb6';m=json.loads(parent.read_bytes())
 rows={};out=R/'shaders';out.mkdir(exist_ok=True)
 for name,b in m['shaders'].items():
  p=W/b['path'];raw=p.read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];text=raw.decode()
  if name=='sky-atmosphere-v2.fragment.glsl':
   anchor='highp float strength=clamp(Atmosphere.x,0.,1.);';assert text.count(anchor)==1
   text=text.replace(anchor,'if(scale>1.e-12){ray=SkyRay/scale;ray/=sqrt(dot(ray,ray));}elevation=clamp(ray.z,0.,1.);\n '+anchor)
   anchor='sun*=inversesqrt(dot(sun,sun));';assert text.count(anchor)==1;text=text.replace(anchor,'sun/=sqrt(dot(sun,sun));')
   name='sky-atmosphere-v3.fragment.glsl'
  dest=out/name;assert not dest.exists();dest.write_bytes(text.encode());rows[name]=bind(dest)
 report={'schema':'rrp-owned-sky-cloud-shader-proposal-v3','parent':bind(parent),'generator':bind(Path(__file__).resolve()),'shaders':rows,'runtimeEnabled':False,'actualGame':False,'contracts':m['contracts'],'limits':m['limits'],'changes':['Preserve original approximate normalization and exact return before the zero-strength/underwater gate.','Only the enhanced path recomputes ray and sun normalization through sqrt division. This is a candidate precision fix, not a passed GPU result.'],'savedFailure':bind(OLD/'android/diagnostic-v2/result-9db182c3/execution-receipt.json')}
 p=R/'sky-cloud-shader-manifest-v3.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'manifest':bind(p),'runtimeEnabled':False}))
if __name__=='__main__':main()
