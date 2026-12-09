"""Adversarial high-contrast angular edges, independently observed on host GPU."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
s=importlib.util.spec_from_file_location('rrp_sun_stress_gl',R/'verify_host.py');host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
def sha(b):return hashlib.sha256(b).hexdigest()
def cases():
 ray=host.rays()[32,32];up=np.array([0.,0.,1.]);perp=up-np.dot(up,ray)*ray;perp/=np.linalg.norm(perp);rows=[]
 for outer in(.5,.9,.99,.999,.9999):
  for width in(1.e-5,2.e-5,1.e-4,1.e-3,5.e-3):
   if outer+width>1:continue
   for fraction in(.1,.5,.9):
    cosine=outer+width*fraction;direction=ray*cosine+perp*math.sqrt(1-cosine*cosine)
    for scale in(1.e-10,1.,1.e10):
     rows.append({'name':f'outer{outer}-width{width}-fraction{fraction}-scale{scale}','top':[0,0,0],'bottom':[0,0,0],'core':[1,1,1,float(np.float32(outer))],'corona':[0,0,0],'sun':[*np.asarray(direction*scale,np.float32).astype(float),float(np.float32(outer+width))],'atmosphere':[1,0,0,0],'nominalWidth':width,'requestedCentreFraction':fraction})
 return rows
def main():
 out=R/'sun-edge-stress';out.mkdir(exist_ok=False);source=Path(__file__);old=W/'work/engine-sky-lab-20261209';v3=W/'work/engine-night-20261210/sky/sky-cloud-shader-manifest-v3.json';manifests=[old/'sky-cloud-shader-manifest-v2.json',v3];assert sha(v3.read_bytes())=='665d6f15e69d9da0c49fd977eff4fe2d5b7e2ad2776a9d4edc534e81555df9f0';pins={source.relative_to(W).as_posix():sha(source.read_bytes()),(R/'verify_host.py').relative_to(W).as_posix():sha((R/'verify_host.py').read_bytes())};testcases=cases();r=host.Renderer();result=[]
 try:
  for variant,manifest in zip(('v2','v3'),manifests):
   pins[manifest.relative_to(W).as_posix()]=sha(manifest.read_bytes());m=json.loads(manifest.read_bytes());shaderrows=m['shaders'];fragmentkey='sky-atmosphere-'+variant+'.fragment.glsl';sources=[]
   for key in('sky.vertex.glsl',fragmentkey):
    b=shaderrows[key];p=W/b['path'];data=p.read_bytes();assert sha(data)==b['sha256']and len(data)==b['bytes'];pins[b['path']]=b['sha256'];sources.append(data)
   program=r.program(*sources);rows=[];bad=0;worst=0.
   for case in testcases:
    actual=host.draw_sky(r,program,case);expected=host.oracle_sky(case,True);delta=np.abs(actual.astype(float)-expected);error=float(delta[:,:,:3].max());worst=max(worst,error);failed=error>2.5;bad+=failed;index=np.unravel_index(np.argmax(delta[:,:,:3]),delta[:,:,:3].shape);y,x,ch=index
    rows.append({'name':case['name'],'nominalWidth':case['nominalWidth'],'actualFloat32Width':case['sun'][3]-case['core'][3],'centreActual':actual[32,32].tolist(),'centreExpected':expected[32,32].tolist(),'maxRGBErrorByte':error,'maxAt':[int(x),int(y),int(ch)],'maxActual':int(actual[y,x,ch]),'maxExpected':float(expected[y,x,ch]),'passed':not failed,'alpha255Exact':bool(np.all(actual[:,:,3]==255))})
   result.append({'variant':variant,'passed':not bad,'cases':len(rows),'failedCases':bad,'maxRGBErrorByte':worst,'byNominalWidth':{str(w):{'cases':sum(x['nominalWidth']==w for x in rows),'failed':sum(not x['passed']for x in rows if x['nominalWidth']==w),'maxByte':max(x['maxRGBErrorByte']for x in rows if x['nominalWidth']==w)}for w in sorted({c['nominalWidth']for c in rows})},'results':rows})
  report={'schema':'rrp-independent-host-angular-edge-stress-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':all(v['passed']for v in result),'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'sourceBinding':pins,'casesEach':len(testcases),'draws':len(testcases)*len(result),'acceptanceToleranceByte':2.5,'results':result,'actualGame':False,'AndroidExecuted':False,'nativeTransport':False,'ownedContextClosed':True,'limits':['Deliberately high-contrast black sky/white sun and narrow angle controls; these are adversarial LAB inputs, not current native weather/time.','Uniforms including edge cosines and direction are rounded to float32 before oracle evaluation.','Independent double formula is a target; actual GLSL intrinsic/interpolation error is observed, not assumed bitwise equivalent.','Failure here narrows qualified input domain; fixed12case host passes remain valid for their earlier exact fixtures.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==h for n,h in pins.items());p=out/'host-stress-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'results':[{k:v[k]for k in('variant','passed','cases','failedCases','maxRGBErrorByte','byNominalWidth')}for v in result]}))
 if not report['passed']:raise SystemExit(1)
if __name__=='__main__':main()
