"""Observe normalization intermediates using source-bound RGB24 diagnostics."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_precision_host_helpers',R/'verify_host.py');host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'precision-diagnostics';target=out/'host-report.json';assert not target.exists();manifest=out/'manifest.json';assert sha(manifest.read_bytes())=='30ca0c3198a8300d77bfc30efebceb95353b8a425c877ab14a86c8b726e9afcf';m=json.loads(manifest.read_bytes());old=W/'work/engine-sky-lab-20261209';vertex=old/'shaders/sky.vertex.glsl';assert sha(vertex.read_bytes())=='5c70d57709f72896e0c7cef962ef5923ffbb7b9c33b2d3a4152f1843c3dce11c';cases=json.loads((old/'android/source-receipt.json').read_bytes())['skyCases'];cases=[c for c in cases if c['name']in('enabled-day','small-sun-axis','large-sun-axis')];r=host.Renderer();rows=[];pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),vertex.relative_to(W).as_posix():sha(vertex.read_bytes()),(R/'verify_host.py').relative_to(W).as_posix():sha((R/'verify_host.py').read_bytes())}
 try:
  for name,b in m['diagnosticFragments'].items():
   p=R/b['path'];raw=p.read_bytes();assert sha(raw)==b['sha256'];pins[p.relative_to(W).as_posix()]=sha(raw);program=r.program(vertex.read_bytes(),raw)
   for c in cases:
    sun=host.unit(host.f32(c['sun'][:3]));dot=np.sum(host.rays()*sun,axis=-1)
    for mode in range(3):
     r.setup(program,[[-1,-1,0,0],[1,-1,1,0],[-1,1,0,1],[1,1,1,1]],[0,0,0,0]);r.call('glDisableVertexAttribArray',2);r.matrix(program,'RayMatrix',[[1.4,0,0,0],[0,0,1,0],[0,.8,.25,0],[0,0,0,1]]);r.vec(program,'SunDirection',c['sun']);r.vec(program,'DiagnosticControl',[mode,0,0,0]);actual=r.finish();assert np.all(actual[:,:,3]==255)
     encoded=np.sum((actual[:,:,:3].astype(float)/255)*np.array([1.,1/255,1/65025]),axis=-1)
     decoded=(encoded-.5)/128+1 if mode<2 else(encoded-.5)/.499;expected=np.ones((64,64))if mode<2 else dot;error=np.abs(decoded-expected)
     rows.append({'normalization':name,'case':c['name'],'mode':mode,'maxAbsoluteError':float(error.max()),'decodedRange':[float(decoded.min()),float(decoded.max())],'centerSamples':[{'xy':[x,y],'decoded':float(decoded[y,x]),'expected':float(expected[y,x]),'RGB':actual[y,x,:3].tolist()}for x,y in((31,31),(32,32),(33,33))]})
  report={'schema':'rrp-owned-sky-normalization-host-observations-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'sourceBinding':pins,'observerSourceSHA256':sha(Path(__file__).read_bytes()),'drawCount':len(rows),'observations':rows,'actualGame':False,'AndroidExecuted':False,'physicalPhone':False,'ownedContextClosed':True,'limits':['Observations, not a normative transcendental precision pass/fail test.','RGB24 packed float adds residual precision error; recorded values are decoded framebuffer data.','Only host ANGLE path is observed; Android SwiftShader inverse-square-root behavior is not inferred.']}
 finally:r.close()
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'drawCount':len(rows),'worstByMode':{str(mode):max(x['maxAbsoluteError']for x in rows if x['mode']==mode)for mode in range(3)}}))
if __name__=='__main__':main()
