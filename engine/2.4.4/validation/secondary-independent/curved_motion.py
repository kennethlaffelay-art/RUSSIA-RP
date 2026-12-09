"""Independent perspective surface, temporal and matched-family controls."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1];INPUT=R/'research/headlight-feasibility'
s=importlib.util.spec_from_file_location('independent_secondary_oracle',OUT/'gpu_secondary.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.SIZE=256;m.base.SIZE=256;SIZE=256
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def projection():
 t=1/math.tan(math.pi/8);n=.1;f=50.;return np.array([[t,0,0,0],[0,t,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0.]])
VIEW=np.eye(4);VIEW[2,3]=-3.8;PROJ=projection()
class PreviewGPU(m.GPU):
 def set(self,p,name,value):
  if getattr(self,'preview',False):
   if name=='ViewMatrix':value=VIEW
   if name=='ProjMatrix':value=PROJ
  super().set(p,name,value)
 def draw(self,p,row,case,vertices=None):self.preview=case.get('preview',False);return super().draw(p,row,case,vertices)
def load(row):
 src={}
 for key,d in row['stages'].items():
  p=INPUT/d['file'];assert sha(p)==d['sha256'];src[key]=p.read_bytes()
 return {**row,'textured':b'uniform sampler2D Diffuse;'in src['baseline.fragment'],'fogged':b'Out_FogAmt'in src['baseline.fragment'],'fourWeights':b'BoneWeight.w'in src['baseline.vertex']},src
def mesh(row,cells=48):
 coords=np.linspace(-1.2,1.2,cells+1);points=[]
 for y in coords:
  for x in coords:
   n=m.unit([-.56*x,-.196*y,1.]);weights=[.1,.2,.3,.4]if row['fourWeights']else[.2,.3,.5,0]
   points.append([x,y,.28*(x*x+.35*y*y),*n,1,1,1,.9,(x+1.2)/2.4,(y+1.2)/2.4,*weights,28,29,30,31])
 inds=[]
 for y in range(cells):
  for x in range(cells):
   a=y*(cells+1)+x;b=a+1;c=a+cells+1;d=c+1;inds.extend((a,b,c,b,d,c))
 return np.array(points,dtype='<f4')[inds]
def perspective_surface(vertices,x,y,obj):
 v=vertices[:,:3].astype(float);world=(np.c_[v,np.ones(len(v))]@obj.T)[:,:3];clip=np.c_[world,np.ones(len(world))]@(PROJ@VIEW).T;ndc=clip[:,:2]/clip[:,3,None];tri=ndc.reshape(-1,3,2)
 p=np.array([2*(x+.5)/SIZE-1,2*(y+.5)/SIZE-1]);a=tri[:,0]-tri[:,2];b=tri[:,1]-tri[:,2];q=p-tri[:,2];det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 valid=np.abs(det)>1e-14;first=np.divide(q[:,0]*b[:,1]-q[:,1]*b[:,0],det,out=np.full(len(det),-10.),where=valid);second=np.divide(a[:,0]*q[:,1]-a[:,1]*q[:,0],det,out=np.full(len(det),-10.),where=valid);bary=np.c_[first,second,1-first-second]
 hit=np.where(np.min(bary,axis=1)>=-1e-8)[0];assert len(hit)>0,(x,y,'no surface');j=int(hit[0]);weights=bary[j]/clip.reshape(-1,3,4)[j,:,3];weights/=weights.sum()
 normals=m.unit(vertices[:,3:6].astype(float)@np.linalg.inv(obj[:3,:3]));normal=m.unit(weights@normals.reshape(-1,3,3)[j]);position=weights@world.reshape(-1,3,3)[j]
 return normal,position
def expected_extra(row,case,vertices,x,y):
 normal,position=perspective_surface(vertices,x,y,case['obj']);view=m.unit(position-[0,0,3.8]);refl=m.reflect(view,normal);extra=np.zeros(3)
 for j in range(2,row['lights']+1):
  l=np.array(case['L'+str(j)]);w=np.clip(normal@l,0,1)*np.clip(refl@l,0,1)**10;extra+=np.maximum(case['C'+str(j)],0)*w/(1+w)
 coverage=np.clip(case['alpha']*.9,0,1)*(192/255 if row['textured']else 1.)
 if row['alphaModulated']:coverage*=case['alphaMod']
 extra*=.25*np.clip(case['E'],0,1)*np.clip(coverage,0,1)
 if row['fogged']and case['fog']:extra*=.08
 return extra*255
def main():
 manifest_path=INPUT/'secondary-manifest.json';manifest=json.loads(manifest_path.read_text('utf8'));assert sha(manifest_path)=='3b31fa7cd6e57fcf429f54dfe0944db7d4b4b3318ed482175809f360e915db13'
 spec=json.loads((INPUT/'scene-spec.json').read_text('utf8'));family=json.loads((INPUT/'family-pairs.json').read_text('utf8'));gpu=PreviewGPU();failure=None;panels=[];pairs=[];images={};worst=0.;comparisons=0
 try:
  basecase=m.cases()[0][1]
  # Distinct exact programs must agree when the extra C3 color is zero.
  values={}
  for row0 in manifest['profiles']:
   row,src=load(row0);case={**basecase,'C3':[0,0,0]};programs=[gpu.program(src[k+'.vertex'],src[k+'.fragment'])for k in('baseline','candidate')];pixels=[gpu.draw(p,row,case)for p in programs];values[row['index']]=[hashlib.sha256(a.tobytes()).hexdigest()for a in pixels]
   for p in programs:gpu.delete(p)
  for pair in spec['matching2vs3FamilyPairs']:
   a,b=pair['twoLightProfile'],pair['threeLightProfile'];assert values[a]==values[b],('C3-zero-family',a,b,values[a],values[b]);pairs.append({'two':a,'three':b,'baselineAndCandidateRGBAExact':True})
  for index in spec['detailedProfileIndices']:
   row,src=load(manifest['profiles'][index]);verts=mesh(row);programs=[gpu.program(src[k+'.vertex'],src[k+'.fragment'])for k in('baseline','candidate')];case={**basecase,'preview':True};deltas=[];frames=[];sample_errors=[]
   for frame,theta in enumerate(np.linspace(-.45,.45,17)):
    st=math.sin(theta);current={**case,'L2':[st,0,math.cos(theta)],'L3':[-st,.1,math.sqrt(max(0,1-st*st-.01))]}
    before=gpu.draw(programs[0],row,current,verts);after=gpu.draw(programs[1],row,current,verts);assert np.array_equal(before[:,:,3],after[:,:,3]),(index,frame,'alpha')
    delta=after[:,:,:3].astype(float)-before[:,:,:3];deltas.append(delta);mask=before[:,:,3]!=51;positive=np.maximum(delta,0);mass=np.max(positive,axis=2);total=mass.sum();yy,xx=np.indices(mass.shape)
    frames.append({'frame':frame,'theta':float(theta),'peakRGBDelta':float(delta.max()),'meanPositiveDelta':float(positive[mask].mean()),'centroidXY':[float((xx*mass).sum()/total),float((yy*mass).sum()/total)]if total else None,'RGB255Fraction':float(np.mean(after[:,:,:3][mask]==255)),'alphaByteExact':True})
    if frame in(0,8,16):
     for variant,pixels in(('before',before),('after',after)):
      path=OUT/f'curved-{index:02d}-frame{frame:02d}-{variant}.png';Image.fromarray(np.flipud(pixels),'RGBA').save(path);images[path.name]=bind(path)
     for x,y in((128,128),(104,104),(152,104),(104,152),(152,152)):
      ex=expected_extra(row,current,verts,x,y);expected=np.minimum(before[y,x,:3].astype(float)+ex,255)-before[y,x,:3];error=np.abs(delta[y,x]-expected);comparisons+=3;worst=max(worst,float(error.max()));sample_errors.append(float(error.max()));assert error.max()<=2.1,(index,frame,(x,y),'curved extra oracle',delta[y,x].tolist(),ex.tolist(),error.tolist())
   second=np.diff(np.asarray(deltas),n=2,axis=0);mean=float(np.mean(np.abs(second)));p99=float(np.percentile(np.abs(second),99));assert mean<=1. and p99<=5.,(index,'temporal',mean,p99)
   assert max(f['peakRGBDelta']for f in frames)>=5,(index,'no visible gloss')
   panels.append({'index':index,'name':row['name'],'meshTriangles':len(verts)//3,'frames':frames,'meanAbsoluteSecondDifferenceRGB8':mean,'p99AbsoluteSecondDifferenceRGB8':p99,'maxCurvedOracleByteError':max(sample_errors)})
   for p in programs:gpu.delete(p)
   print('curved',index,'mean2',mean,'p99',p99,'oracle',max(sample_errors),flush=True)
 except BaseException as e:failure=repr(e)
 finally:gpu.close()
 report={'schema':'rrp-secondary-curved-motion-independent-v1','status':'passed'if failure is None else'failed','createdUTC':datetime.now(timezone.utc).isoformat(),'failure':failure,'actualGLVersion':gpu.c.version,'renderer':gpu.c.renderer,'matchedFamilyPairs':pairs,'curvedPanels':panels,'images':images,'curvedScalarOracleComparisons':comparisons,'maximumOracleByteError':worst,'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),OUT/'gpu_secondary.py',m.BASE,m.BASE.parent/'host_egl.py')},'artifactBinding':{'actualCPPManifest':bind(manifest_path),'sceneSpec':bind(INPUT/'scene-spec.json'),'familyPairs':bind(INPUT/'family-pairs.json')},'ownedGLContextsClosed':True,'actualGame':False,'actualES2DriverQualified':False,'AVDStarted':False,'limits':['Controlled 48x48-cell curved paint panel and static identity bone matrices, actual native production-family GLSL; no authored-vehicle/animation/liveheadlight/Game/physicalphone/FPS claim.','Double-precision CPU projected-triangle hit and perspective interpolation independently derives normals/reflection and added RGB term.','Temporal metrics concern fixture light-direction increments only, not real-frame latency or arbitrary dynamic lamp motion.']}
 target=OUT/'curved-motion-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'status':report['status'],'failure':failure,'panels':len(panels),'pairs':len(pairs),'worst':worst}),flush=True)
 return 0 if failure is None else 1
if __name__=='__main__':raise SystemExit(main())
