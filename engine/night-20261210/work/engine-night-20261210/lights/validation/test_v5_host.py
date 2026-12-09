"""Independent same-driver V4/V5 cone precision oracle, finite explicit uniforms."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[2]
OLD=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent/test_gpu.py'
s=importlib.util.spec_from_file_location('rrp_v5_frozen_gl_plumbing',OLD);old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
MANIFEST_SHA='8c4084908d21c26d550061b502f768442f9a9aba366b649035ed2f3b813c73c1'
RGB_TOL=3.;ALPHA_TOL=1.1;TARGET=(32,24)
POSITION=np.array([[-.8,-.7,0.],[.8,-.7,0.],[0,.8,0.]],float)
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(x):return np.asarray(x,np.float32).astype(np.float64)
def unit(v):
 scale=max(abs(float(x))for x in v);a=[float(x)/scale for x in v];length=math.hypot(*a);return np.array([x/length for x in a],float)
def tone(x,shoulder):
 a=np.asarray(x,float);return np.clip(np.where(a<=.75,a,.75+(a-.75)/(1+1.6*(a-.75))),0,1)if shoulder else np.clip(a,0,1)
def tag(dynamic,valid):return -(1+dynamic+8*valid)/128.
def angular_case(width,t,scale=1.,slot=0,translation=(0.,0.,0.)):
 outer=.7 if width==.26 else .998;inner=outer+width;cosine=outer+t*width;axis=np.array([math.sqrt(1-cosine*cosine),0,-cosine])*scale
 xy=[2*(TARGET[0]+.5)/64-1,2*(TARGET[1]+.5)/64-1]
 points=np.array([[xy[0],xy[1],.45],[.4,.1,.7],[-.3,.25,.9]])
 axes=np.array([[0,0,-1.],[0,0,-1.],[0,0,-1.]]);points[slot]=[xy[0],xy[1],.45];axes[slot]=axis
 inners=np.full(3,.95);outers=np.full(3,.7);inners[slot]=inner;outers[slot]=outer
 return {'name':f'width-{width}-t-{t}-scale-{scale}-slot-{slot}','tag':tag(1<<slot,1<<slot),'spotMask':1<<slot,'points':points.tolist(),'axes':axes.tolist(),'inner':inners.tolist(),'outer':outers.tolist(),'radii':[1.3,1.3,1.3],'translation':list(translation),'angularTarget':{'width':width,'requestedT':t,'axisScale':scale,'slot':slot},'narrow':width<.01}
def cases():
 out=[angular_case(width,t,scale)for width in(1.e-4,2.e-4,.001,.26)for t in(.1,.5,.9)for scale in(1.e-10,1.,1.e10)]
 for slot in(1,2):out.append(angular_case(1.e-4,.5,1.,slot))
 for tr in((32768.,-16384.,0.),(-32768.,16384.,0.)):
  c=angular_case(2.e-4,.5,1.,1,tr);c['name']+='-translated';c.update(tag=tag(7,7),spotMask=2);out.append(c)
 for mask in(0,2,5,7):
  c=angular_case(.26,.5);c.update(name=f'mixed-point-spot-{mask}',tag=tag(7,7),spotMask=mask);c['axes']=[[0,0,-1.],[.2,-.1,-1.],[-.3,.2,-1.]];out.append(c)
 c=angular_case(2.e-4,.5);c.update(name='maximum-world-radius',points=[[2*(TARGET[0]+.5)/64-1,2*(TARGET[1]+.5)/64-1,2000],[.4,.1,.7],[-.3,.25,.9]],radii=[4096,1.3,1.3]);out.append(c)
 for name,extra in(('zero-tag',{'tag':0.,'nativeExact':True}),('zero-colors',{'rgb':[[0,0,0]]*3,'nativeExact':True}),('zero-texture-alpha',{'textureAlpha':0,'nativeExact':True}),('zero-axis',{'axes':[[0,0,0]]*3,'nativeExact':True}),('width-below-minimum',{'inner':[.998099,.95,.95],'outer':[.998,.7,.7],'nativeExact':True}),('zero-radius',{'radii':[0,0,0],'nativeExact':True}),('AlphaModulate-zero',{'alphaModulate':0.})):
  c=angular_case(2.e-4,.5);c.update(name=name,**extra);out.append(c)
 return out
def inputs(c):
 tr=f32(c.get('translation',[0,0,0]));points=f32(np.asarray(c['points'])+tr);axes=f32(c['axes']);inner=f32(c['inner']);outer=f32(c['outer']);radii=f32(c['radii']);rgb=f32(c.get('rgb',[[1.1,.7,.4],[.25,.7,.9],[.8,.3,.15]]));mask=float(f32(c['spotMask']));return tr,points,axes,inner,outer,radii,rgb,mask
def oracle(c,quality,flags,x=32,y=24):
 tr,points,axes,inner,outer,radii,rgb,spot_mask=inputs(c);world=f32(f32(POSITION)+tr);screen=f32(world-tr)[:,:2];sx=2*(x+.5)/64-1;sy=2*(y+.5)/64-1;weights=np.linalg.solve(np.vstack((screen.T,np.ones(3))),np.array([sx,sy,1.]));assert min(weights)>.05
 pixel=weights@world;normal=unit(np.cross(world[1]-world[0],world[2]-world[0]));base=f32([.15,.16,.17])*f32([.4,.3,.2])+f32([.2,.25,.3]);baked=tone(base,quality!=0);material=f32([.8,.7,.6]);alpha=float(f32(.85))*float(f32(.8));texture=np.array([170,140,110,c.get('textureAlpha',171)],float)/255;am=float(f32(c.get('alphaModulate',.7)))if flags=='0x42e'else 1.
 code=-128*float(f32(c['tag']));nearest=math.floor(code+.5);valid=1<=nearest<=64 and abs(code-nearest)<.001;packed=nearest-1;dynamic=packed%8 if valid else 0;valid_mask=packed//8 if valid else 0;valid=valid and not(dynamic&~valid_mask);sm=math.floor(spot_mask+.5);spotok=0<=sm<=7 and abs(spot_mask-sm)<.001
 light=np.zeros(3);details=[]
 for i in range(3):
  attenuation=0.;cone=0.;cost=None;t=None;delta=points[i]-pixel;distance=math.hypot(*delta)
  if valid and dynamic&(1<<i)and 1.e-4<radii[i]<=4096 and 1.e-4<distance<radii[i]:
   radial=(1-(distance/radii[i])**2)**2;lambert=max(float(np.dot(normal,delta/distance)),0);cone=1. if spotok else 0.
   if spotok and sm&(1<<i):
    a=axes[i];scale=max(abs(float(z))for z in a);cone=0.
    if 1.e-12<scale<=1.e12 and outer[i]>=-1 and inner[i]<=1 and inner[i]-outer[i]>=1.e-4:
     cost=float(np.dot(unit(a),-delta/distance));t=max(0.,min(1.,(cost-outer[i])/(inner[i]-outer[i])));cone=t*t*(3-2*t)
   attenuation=lambert*radial*cone;light+=attenuation*np.maximum(rgb[i],0)
  details.append({'distance':distance,'cosine':cost,'actualT':t,'coneWeight':cone,'scalarResponse':attenuation})
 coverage=max(0.,min(1.,texture[3]*alpha*am));changed=np.clip(baked+(tone(base+light*material,quality!=0)-tone(base,quality!=0))*coverage,0,1)
 native=np.r_[texture[:3]*baked,texture[3]*alpha];candidate=np.r_[texture[:3]*changed,texture[3]*alpha]
 if flags!='0x2a':
  camera=f32(tr+[0,0,3]);dist=np.minimum(1.,np.linalg.norm(world-camera,axis=1)*float(f32(.2)));height=np.clip((160-world[:,2])/155,0,1)**1.6;amount=float(np.dot(weights,dist*height))*.92
  for rgba in(native,candidate):rgba[:3]=rgba[:3]*(1-amount)+f32([.12,.16,.2])*amount
 for rgba in(native,candidate):rgba[3]*=am
 return native*255,candidate*255,details
def draw(r,p,c):
 tr,points,axes,inner,outer,radii,rgb,spot_mask=inputs(c);data=np.c_[f32(POSITION),np.tile(f32([.2,.25,.3,.8]),(3,1)),np.full((3,2),.5)].astype('<f4');r.call('glBindBuffer',0x8892,r.vbo);r.call('glBufferData',0x8892,data.nbytes,C.c_void_p(data.ctypes.data),0x88e4);r.call('glViewport',0,0,64,64)
 for cap in(0xb71,0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
 r.call('glFrontFace',0x901);r.call('glClearColor',.04,.05,.06,.25);r.call('glClear',0x4000);r.call('glUseProgram',p)
 obj=np.eye(4);obj[:3,3]=tr;view=np.eye(4);view[:3,3]=-tr;r.matrix(p,'ObjMatrix',obj);r.matrix(p,'ViewMatrix',view);r.matrix(p,'ProjMatrix',np.eye(4));r.vec(p,'AmbientLightColor',[.15,.16,.17]);r.vec(p,'MaterialAmbient',[.4,.3,.2,.85]);r.vec(p,'MaterialDiffuse',[.8,.7,.6,1]);r.vec(p,'MaterialEmissive',list(radii)+[c['tag']]);r.scalar(p,'AlphaModulate',c.get('alphaModulate',.7));r.vec(p,'CameraPosition',tr+[0,0,3]);r.vec(p,'FogDistances',[0,0,.2]);r.vec(p,'FogColor',[.12,.16,.2]);r.sampler(p,'Diffuse',0);r.vec(p,'rrpH_Cone',list(inner)+[spot_mask])
 for i,suffix in enumerate(('','2','3')):r.vec(p,'DirLight'+suffix+'Direction',points[i]);r.vec(p,'DirLight'+suffix+'DiffuseColor',rgb[i]);r.vec(p,'rrpH_Spot'+str(i+1),list(axes[i])+[outer[i]])
 pixels=np.array([[[170,140,110,c.get('textureAlpha',171)]]],np.uint8);r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.textureID);r.call('glTexImage2D',0xde1,0,0x1908,1,1,0,0x1908,0x1401,C.c_void_p(pixels.ctypes.data))
 for index,size,offset in((0,3,0),(1,4,12),(2,2,28)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,36,C.c_void_p(offset))
 r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,0,0,1,1);r.call('glDrawArrays',4,0,3);r.call('glFinish');pixels=np.empty((64,64,4),np.uint8);r.call('glReadPixels',0,0,64,64,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;return pixels
def main():
 p=argparse.ArgumentParser();p.add_argument('--gpu-lease',choices=['granted'],required=True);p.parse_args();manifest=L/'spot-prototype-v5-manifest.json';assert sha(manifest.read_bytes())==MANIFEST_SHA;m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():MANIFEST_SHA,Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes()),OLD.relative_to(W).as_posix():sha(OLD.read_bytes())}
 for helper in(W/'work/engine-graphics-20261209/research/car-preview/render_car.py',W/'work/engine-graphics-20261209/research/car-preview/asset_loader.py',W/'work/engine-late-20261208/sampler/host_egl.py'):pins[helper.relative_to(W).as_posix()]=sha(helper.read_bytes())
 r=old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));precision=I();ranges=(I*2)();r.call('glGetShaderPrecisionFormat',0x8b30,0x8df2,ranges,C.byref(precision));assert precision.value>=23
 rows=[];failures=[];v4_failures=[];max_v4=max_v5=0.;off_checks=point_checks=0
 try:
  for profile in m['profiles']:
   programs={}
   for kind in('native','parentV4','candidate'):
    source=[]
    for stage in('vertex','fragment'):
     item=profile[kind][stage];data=(W/item['path']).read_bytes();assert len(data)==item['bytes']and sha(data)==item['sha256'];pins[item['path']]=item['sha256'];source.append(data)
    programs[kind]=old.program(r,*source)
   assert old.metadata(r,programs['parentV4'],True)==old.metadata(r,programs['candidate'],True);assert old.metadata(r,programs['parentV4'],False)==old.metadata(r,programs['candidate'],False)
   records=[]
   for case in cases():
    images={kind:draw(r,program,case)for kind,program in programs.items()};expected_native,expected_candidate,detail=oracle(case,profile['quality'],profile['flags']);x,y=TARGET;actual={kind:rgba[y,x,:].astype(float)for kind,rgba in images.items()};errs={kind:np.abs(pixel-(expected_native if kind=='native'else expected_candidate))for kind,pixel in actual.items()};e4=float(errs['parentV4'][:3].max());e5=float(errs['candidate'][:3].max());en=float(errs['native'][:3].max());max_v4=max(max_v4,e4);max_v5=max(max_v5,e5);alpha=max(float(e[3])for e in errs.values());assert all(np.array_equal(images['native'][:,:,3],rgba[:,:,3])for rgba in images.values())
    if en>RGB_TOL or e5>RGB_TOL or alpha>ALPHA_TOL:failures.append({'flags':profile['flags'],'q':profile['quality'],'case':case['name'],'native':en,'V5':e5,'alpha':alpha})
    if e4>RGB_TOL and case.get('narrow'):v4_failures.append({'flags':profile['flags'],'q':profile['quality'],'case':case['name'],'RGBErrorByte':e4})
    off=case.get('nativeExact',False)or(case['name']=='AlphaModulate-zero'and profile['flags']=='0x42e')
    if off:assert np.array_equal(images['native'],images['candidate'])and np.array_equal(images['native'],images['parentV4']),(case['name'],'off RGBA');off_checks+=1
    if case['spotMask']==0:assert np.array_equal(images['candidate'],images['parentV4']),(case['name'],'mask0 point changed');point_checks+=1
    records.append({'name':case['name'],'angularTarget':case.get('angularTarget'),'actualFloat32Widths':(inputs(case)[3]-inputs(case)[4]).tolist(),'referenceSlots':detail,'nativeRGBErrorByte':en,'V4RGBErrorByte':e4,'V5RGBErrorByte':e5,'alphaByteExact':True,'nativeRGBAExact':bool(off),'V4PointRGBAExact':case['spotMask']==0,'actualPixel':{k:v.tolist()for k,v in actual.items()},'expectedCandidate':expected_candidate.tolist()})
   rows.append({'flags':profile['flags'],'quality':profile['quality'],'cases':records})
  report={'schema':'rrp-spot-v5-independent-host-narrow-cone-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if not failures else'failed','V5passed':not failures,'V4NarrowFailureObserved':bool(v4_failures),'V4NarrowFailures':v4_failures,'V4MaxRGBErrorByte':max_v4,'V5MaxRGBErrorByte':max_v5,'RGBToleranceByte':RGB_TOL,'alphaOracleToleranceByte':ALPHA_TOL,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'fragmentHighpBits':precision.value,'profiles':rows,'caseCountPerProfile':len(cases()),'nativeRGBAExactChecks':off_checks,'V4MaskZeroPointRGBAExactChecks':point_checks,'sourceBinding':pins,'actualGame':False,'runtimeEnabled':False,'physicalPhone':False,'nativeProducer':False,'failures':failures,'limits':['Controlled CCW planar geometry with explicit finite float32 uniforms and selected target pixel; whole-image alpha/native-off/mask0 comparisons are exact.','V4 and V5 run in the same actual driver/context with the same RGB3/alpha1.1 acceptance thresholds; V4 wide-cone historical qualifications remain separately scoped.','No live Game producer, source selection, headlight model geometry, native RQ or physical-device performance is qualified.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());target=R/'host-narrow-v5.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'V5passed':report['V5passed'],'V4NarrowFailureObserved':report['V4NarrowFailureObserved'],'V4max':max_v4,'V5max':max_v5,'V5failures':len(failures),'V4narrowFailures':len(v4_failures),'casesPerProfile':len(cases())}))
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
