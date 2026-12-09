"""Independent actual-driver relative-light candidate test; frozen V5 stays RO."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,re,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;L=R.parents[1];W=R.parents[4]
HELPER=L/'validation/test_v5_host.py';MANIFEST=R/'spot-prototype-v6-manifest.json'
s=importlib.util.spec_from_file_location('rrp_v6_frozen_helper',HELPER);h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
RGB_TOL=3.;ALPHA_TOL=1.1
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(x):return np.asarray(x,np.float32).astype(float)
def unit(v):
 scale=max(abs(float(x))for x in v)
 if scale<=1e-20:return None
 a=np.asarray(v,float)/scale;return a/math.hypot(*a)
def data(c):
 tr,points,axes,inner,outer,radii,rgb,mask=h.inputs(c);pos=f32(c.get('positions',h.POSITION));linear=f32(c.get('linear',np.eye(3)));camera=f32(tr+[0,0,3]);objrel=f32(tr-camera);local=f32(pos@linear.T);world=f32(local+tr);relative=f32(local+objrel);screen=f32(f32(world-tr)*f32(c.get('projectionScale',[1,1,1])))[:,:2]
 return tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,camera,objrel,world,relative,screen
def draw(r,p,c):
 tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,camera,objrel,*_=data(c);v=np.c_[pos,np.tile(f32([.2,.25,.3,.8]),(3,1)),np.full((3,2),.5)].astype('<f4');r.call('glBindBuffer',0x8892,r.vbo);r.call('glBufferData',0x8892,v.nbytes,C.c_void_p(v.ctypes.data),0x88e4);r.call('glViewport',0,0,64,64)
 for cap in(0xb71,0xb44,0xbd0,0xc11,0xbe2):r.call('glDisable',cap)
 r.call('glFrontFace',0x901);r.call('glClearColor',.04,.05,.06,.25);r.call('glClear',0x4000);r.call('glUseProgram',p)
 obj=np.eye(4);obj[:3,:3]=linear;obj[:3,3]=tr;view=np.eye(4);view[:3,3]=-tr;proj=np.diag(list(c.get('projectionScale',[1,1,1]))+[1]);r.matrix(p,'ObjMatrix',obj);r.matrix(p,'ViewMatrix',view);r.matrix(p,'ProjMatrix',proj);r.vec(p,'AmbientLightColor',[.15,.16,.17]);r.vec(p,'MaterialAmbient',[.4,.3,.2,.85]);r.vec(p,'MaterialDiffuse',[.8,.7,.6,1]);r.vec(p,'MaterialEmissive',list(radii)+[c['tag']]);r.scalar(p,'AlphaModulate',c.get('alphaModulate',.7));r.vec(p,'CameraPosition',camera);r.vec(p,'FogDistances',[0,0,.2]);r.vec(p,'FogColor',[.12,.16,.2]);r.sampler(p,'Diffuse',0);r.vec(p,'rrpH_Cone',list(inner)+[mask]);r.vec(p,'rrpR_CameraOrigin',camera);r.vec(p,'rrpR_ObjectOriginRelative',objrel)
 for i,suffix in enumerate(('','2','3')):r.vec(p,'DirLight'+suffix+'Direction',points[i]);r.vec(p,'DirLight'+suffix+'DiffuseColor',rgb[i]);r.vec(p,'rrpH_Spot'+str(i+1),list(axes[i])+[outer[i]])
 pixels=np.array([[[170,140,110,c.get('textureAlpha',171)]]],np.uint8);r.call('glActiveTexture',0x84c0);r.call('glBindTexture',0xde1,r.textureID);r.call('glTexImage2D',0xde1,0,0x1908,1,1,0,0x1908,0x1401,C.c_void_p(pixels.ctypes.data))
 for index,size,offset in((0,3,0),(1,4,12),(2,2,28)):r.call('glEnableVertexAttribArray',index);r.call('glVertexAttribPointer',index,size,0x1406,0,36,C.c_void_p(offset))
 r.call('glDisableVertexAttribArray',3);r.call('glVertexAttrib4f',3,0,0,1,1);r.call('glDrawArrays',4,0,3);r.call('glFinish');pixels=np.empty((64,64,4),np.uint8);r.call('glReadPixels',0,0,64,64,0x1908,0x1401,C.c_void_p(pixels.ctypes.data));assert r.call('glGetError')==0;return pixels
def oracle(c,q,flags):
 tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,camera,objrel,world,relative,screen=data(c);target=np.array([2*(32+.5)/64-1,2*(24+.5)/64-1,1.]);weights=np.linalg.solve(np.vstack((screen.T,np.ones(3))),target);assert min(weights)>.025,(c['name'],weights);pixel=weights@world;rpixel=weights@relative;normal=unit(np.cross(world[1]-world[0],world[2]-world[0]));rnormal=unit(np.cross(relative[1]-relative[0],relative[2]-relative[0]));front=np.linalg.det(np.vstack((screen.T,np.ones(3))))>0
 if not front:
  if normal is not None:normal=-normal
  if rnormal is not None:rnormal=-rnormal
 base=f32([.15,.16,.17])*f32([.4,.3,.2])+f32([.2,.25,.3]);baked=h.tone(base,q!=0);material=f32([.8,.7,.6]);alpha=float(f32(.85))*float(f32(.8));texture=np.array([170,140,110,c.get('textureAlpha',171)],float)/255;am=float(f32(c.get('alphaModulate',.7)))if flags=='0x42e'else 1.
 code=-128*float(f32(c['tag']));nearest=math.floor(code+.5);valid=1<=nearest<=64 and abs(code-nearest)<.001;packed=nearest-1;dynamic=packed%8 if valid else 0;vmask=packed//8 if valid else 0;valid=valid and not(dynamic&~vmask)and np.linalg.det(linear)>1e-12;sm=math.floor(mask+.5);spotok=0<=sm<=7 and abs(mask-sm)<.001;light=np.zeros(3);details=[]
 for i in range(3):
  spot=spotok and bool(sm&(1<<i));delta=f32(points[i]-camera)-rpixel if spot else points[i]-pixel;n=rnormal if spot else normal;distance=math.hypot(*delta);response=0.;cone=0.;t=cosine=None
  if valid and dynamic&(1<<i)and n is not None and 1e-4<radii[i]<=4096 and 1e-4<distance<radii[i]:
   radial=(1-(distance/radii[i])**2)**2;lambert=max(float(n@(delta/distance)),0.);cone=1. if spotok else 0.
   if spot:
    a=axes[i];scale=max(abs(float(z))for z in a);cone=0.
    if 1e-12<scale<=1e12 and outer[i]>=-1 and inner[i]<=1 and inner[i]-outer[i]>=1e-4:
     cosine=float(unit(a)@(-delta/distance));t=float(np.clip((cosine-outer[i])/(inner[i]-outer[i]),0,1));cone=t*t*(3-2*t)
   response=lambert*radial*cone;light+=response*np.maximum(rgb[i],0)
  details.append({'slot':i,'spot':spot,'delta':delta.tolist(),'distance':distance,'cosine':cosine,'t':t,'cone':cone,'scalarResponse':response})
 coverage=float(np.clip(texture[3]*alpha*am,0,1));changed=np.clip(baked+(h.tone(base+light*material,q!=0)-h.tone(base,q!=0))*coverage,0,1);native=np.r_[texture[:3]*baked,texture[3]*alpha];candidate=np.r_[texture[:3]*changed,texture[3]*alpha]
 if flags!='0x2a':
  dist=np.minimum(1.,np.linalg.norm(world-camera,axis=1)*float(f32(.2)));height=np.clip((160-world[:,2])/155,0,1)**1.6;amount=float(weights@(dist*height))*.92
  for rgba in(native,candidate):rgba[:3]=rgba[:3]*(1-amount)+f32([.12,.16,.2])*amount
 for rgba in(native,candidate):rgba[3]*=am
 return native*255,candidate*255,{'slots':details,'weights':weights.tolist(),'absolutePixel':pixel.tolist(),'relativePixel':rpixel.tolist(),'objectOriginRelative':objrel.tolist(),'cameraOrigin':camera.tolist(),'relativeNormal':None if rnormal is None else rnormal.tolist()}
def cases():
 result=[]
 for c in h.cases():result.append({**c,'group':'original52'})
 binary=[[-.75,-.625,0],[.75,-.625,0],[0,.75,0]]
 for tr in([0.,0.,0.],[32768.,-16384.,0.],[-32768.,16384.,0.]):
  for mask in(0,2,7):
   c=h.angular_case(2e-4,.5,1.,1,tr);c.update(name=f'binary-grid-{tr[0]}-mask-{mask}',tag=h.tag(7,7),spotMask=mask,positions=binary,group='binary-grid');result.append(c)
 for label,lin in(('nonuniform',[[.75,0,0],[0,1.125,0],[0,0,.875]]),('shear',[[.875,.125,0],[.125,.875,0],[.125,.0625,1]]),('mirror',[[-1,0,0],[0,1,0],[0,0,1]]),('singular',[[1,0,0],[0,1,0],[0,0,0]]),('near-singular',[[1,0,0],[0,1,0],[0,0,1e-14]])):
  c=h.angular_case(.26,.5);c.update(name=label,tag=h.tag(7,7),spotMask=7,linear=lin,group='affine',nativeExact=label in('mirror','singular','near-singular'));result.append(c)
 for label,extra in(('invalid-mask-negative',{'spotMask':-1}),('invalid-mask-fraction',{'spotMask':2.25}),('invalid-mask-high',{'spotMask':8}),('invalid-subset',{'tag':h.tag(2,1)}),('zero-vertex-tag',{'tag':0}),('distance-zero',{'points':[[.015625,-.234375,0],[.4,.1,.7],[-.3,.25,.9]]})):
  c=h.angular_case(.26,.5);c.update(name=label,group='guards',nativeExact=True,**extra);result.append(c)
 return result
def stage_budget(source,kind):
 total=0;names=[]
 for typ,name in re.findall(r'\b'+kind+r'\s+(?:(?:lowp|mediump|highp)\s+)?(\w+)\s+(\w+)\s*;',source.decode()):
  if typ.startswith('sampler'):continue
  count=int(typ[-1])if typ.startswith('mat')else 1;total+=count;names.append([name,typ,count])
 return total,names
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.add_argument('--output',default='host-relative-v6.json');args=ap.parse_args();m=json.loads(MANIFEST.read_bytes());assert m['parent']['sha256']==h.MANIFEST_SHA;assert sha((W/m['parent']['path']).read_bytes())==h.MANIFEST_SHA;pins={MANIFEST.relative_to(W).as_posix():sha(MANIFEST.read_bytes()),HELPER.relative_to(W).as_posix():sha(HELPER.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())}
 r=h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));precision=I();ranges=(I*2)();r.call('glGetShaderPrecisionFormat',0x8b30,0x8df2,ranges,C.byref(precision));assert precision.value>=23;caps={}
 for name,constant in(('maxFragmentUniformVectors',0x8dfd),('maxVaryingVectors',0x8dfc)):
  value=I();r.call('glGetIntegerv',constant,C.byref(value));caps[name]=value.value
 rows=[];fail=[];v5fails=[];maxv6=maxv5=0.;off=point=alpha=0;allcases=cases()
 try:
  for profile in m['profiles']:
   programs={};sources={}
   for kind in('native','parentV4','parentV5','candidate'):
    pair=[]
    for stage in('vertex','fragment'):
     b=profile[kind][stage];raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];pair.append(raw)
    sources[kind]=pair;programs[kind]=h.old.program(r,*pair)
   um=h.old.metadata(r,programs['parentV5'],True);expected={**um,'rrpR_ObjectOriginRelative':[0x8b51,1],'rrpR_CameraOrigin':[0x8b51,1]};assert h.old.metadata(r,programs['candidate'],True)==expected;assert h.old.metadata(r,programs['parentV5'],False)==h.old.metadata(r,programs['candidate'],False);fb=stage_budget(sources['candidate'][1],'uniform');vb=stage_budget(sources['candidate'][0],'varying');assert fb[0]<=16 and vb[0]<=8;records=[]
   for index,c in enumerate(allcases):
    images={kind:draw(r,p,c)for kind,p in programs.items()};en,ev,detail=oracle(c,profile['quality'],profile['flags']);pixel={kind:im[24,32].astype(float)for kind,im in images.items()};errors={kind:np.abs(value-(en if kind=='native'else ev))for kind,value in pixel.items()};e6=float(errors['candidate'][:3].max());e5=float(errors['parentV5'][:3].max());ee=float(errors['native'][:3].max());ae=max(float(x[3])for x in errors.values());maxv6=max(maxv6,e6);maxv5=max(maxv5,e5);alphaexact=all(np.array_equal(im[:,:,3],images['native'][:,:,3])for im in images.values());assert alphaexact;alpha+=1
    if ee>RGB_TOL or e6>RGB_TOL or ae>ALPHA_TOL:fail.append({'flags':profile['flags'],'q':profile['quality'],'caseIndex':index,'case':c['name'],'native':ee,'V6':e6,'alpha':ae})
    if e5>RGB_TOL:v5fails.append({'flags':profile['flags'],'q':profile['quality'],'caseIndex':index,'case':c['name'],'V5':e5})
    nativeexact=c.get('nativeExact',False)or(c['name']=='AlphaModulate-zero'and profile['flags']=='0x42e')
    if nativeexact:assert np.array_equal(images['native'],images['candidate']),(c['name'],'native RGBA');off+=1
    pointexact=c['spotMask']==0
    if pointexact:assert np.array_equal(images['candidate'],images['parentV4'])and np.array_equal(images['candidate'],images['parentV5']),(c['name'],'point RGBA');point+=1
    legacy=None
    if c['group']=='original52':
     hn,hv,_=h.oracle(c,profile['quality'],profile['flags']);assert np.max(np.abs(hn-en))<1e-8;legacy=float(np.max(np.abs(pixel['candidate'][:3]-hv[:3])))
     if legacy>RGB_TOL:fail.append({'flags':profile['flags'],'q':profile['quality'],'case':c['name'],'originalV5OracleV6Error':legacy})
    records.append({'index':index,'name':c['name'],'group':c['group'],'translation':c.get('translation',[0,0,0]),'V5RGBErrorByte':e5,'V6RGBErrorByte':e6,'originalV5OracleV6RGBErrorByte':legacy,'nativeRGBErrorByte':ee,'alphaOracleErrorByte':ae,'wholeImageNativeAlphaExact':alphaexact,'nativeRGBAExact':nativeexact,'pointRGBAExactV4V5':pointexact,'actualPixel':{k:v.tolist()for k,v in pixel.items()},'expectedV6':ev.tolist(),'reference':detail})
   rows.append({'flags':profile['flags'],'quality':profile['quality'],'fragmentUniformBudget':fb,'varyingBudget':vb,'activeUniforms':expected,'cases':records})
  report={'schema':'rrp-world-spot-relative-v6-host-qualification-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if not fail else'failed','failures':fail,'parentV5Discrepancies':v5fails,'V5MaxRGBErrorByteAgainstV6Contract':maxv5,'V6MaxRGBErrorByte':maxv6,'RGBToleranceByte':RGB_TOL,'alphaOracleToleranceByte':ALPHA_TOL,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'fragmentHighpBits':precision.value,'capabilities':caps,'caseCountPerProfile':len(allcases),'caseInputMatrix':allcases,'profiles':rows,'wholeImageNativeAlphaExactChecks':alpha,'nativeRGBAExactChecks':off,'V4V5MaskZeroPointRGBAExactChecks':point,'sourceBinding':pins,'runtimeEnabled':False,'actualGame':False,'physicalPhone':False,'limits':['Controlled CCW planar/affine triangles with actual float32 uploads and selected CPU oracle target; all-image alpha/off/point comparisons are exact.','Relative spotlight oracle explicitly rounds uploaded object/camera/light inputs and relative vertex/light arithmetic. Original unchanged V5 CPU oracle also checked on all original 624 cases.','Actual host driver test only; no native producer/uniform IDs/Game hooks/live geometry or performance qualified.','Fragment/varying declared vector counts are conservative; actual driver link plus metadata checked. Other drivers still need qualification.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());output=R/args.output;assert not output.exists();output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(output.read_bytes()),'status':report['status'],'V6max':maxv6,'V5max':maxv5,'failures':len(fail),'casesPerProfile':len(allcases),'pointExact':point,'nativeExact':off}))
 if fail:raise SystemExit(1)
if __name__=='__main__':main()
