"""Exact V7 all-relative CPU oracle and same-driver V6/native comparison."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;P=R.parent/'proposal-v6';W=R.parents[4]
HELPER=P/'test_v6_host.py';s=importlib.util.spec_from_file_location('rrp_v7_ro_v6_plumbing',HELPER);six=importlib.util.module_from_spec(s);s.loader.exec_module(six)
MANIFEST_SHA='4025abf1ad1b340a59084abaa283c59e648d8be54f6cb3640eb3cf8ebbabdacf'
def sha(b):return hashlib.sha256(b).hexdigest()
def oracle(c,q,flags):
 tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,camera,objrel,world,relative,screen=six.data(c);target=np.array([2*(32+.5)/64-1,2*(24+.5)/64-1,1.]);weights=np.linalg.solve(np.vstack((screen.T,np.ones(3))),target);assert min(weights)>.025;pixel=weights@relative;normal=six.unit(np.cross(relative[1]-relative[0],relative[2]-relative[0]));front=np.linalg.det(np.vstack((screen.T,np.ones(3))))>0
 if not front and normal is not None:normal=-normal
 base=six.f32([.15,.16,.17])*six.f32([.4,.3,.2])+six.f32([.2,.25,.3]);baked=six.h.tone(base,q!=0);material=six.f32([.8,.7,.6]);alpha=float(six.f32(.85))*float(six.f32(.8));texture=np.array([170,140,110,c.get('textureAlpha',171)],float)/255;am=float(six.f32(c.get('alphaModulate',.7)))if flags=='0x42e'else 1.
 code=-128*float(six.f32(c['tag']));nearest=math.floor(code+.5);valid=1<=nearest<=64 and abs(code-nearest)<.001;packed=nearest-1;dynamic=packed%8 if valid else 0;vmask=packed//8 if valid else 0;valid=valid and not(dynamic&~vmask)and np.linalg.det(linear)>1e-12;sm=math.floor(mask+.5);spotok=0<=sm<=7 and abs(mask-sm)<.001;light=np.zeros(3);details=[]
 for i in range(3):
  spot=spotok and bool(sm&(1<<i));delta=six.f32(points[i]-camera)-pixel;distance=math.hypot(*delta);response=0.;cone=0.;t=cosine=None
  if valid and dynamic&(1<<i)and normal is not None and 1e-4<radii[i]<=4096 and 1e-4<distance<radii[i]:
   radial=(1-(distance/radii[i])**2)**2;lambert=max(float(normal@(delta/distance)),0.);cone=1. if spotok else 0.
   if spot:
    a=axes[i];scale=max(abs(float(z))for z in a);cone=0.
    if 1e-12<scale<=1e12 and outer[i]>=-1 and inner[i]<=1 and inner[i]-outer[i]>=1e-4:
     cosine=float(six.unit(a)@(-delta/distance));t=float(np.clip((cosine-outer[i])/(inner[i]-outer[i]),0,1));cone=t*t*(3-2*t)
   response=lambert*radial*cone;light+=response*np.maximum(rgb[i],0)
  details.append({'slot':i,'spot':spot,'deltaAlwaysRelative':delta.tolist(),'distance':distance,'cosine':cosine,'t':t,'cone':cone,'scalarResponse':response})
 coverage=float(np.clip(texture[3]*alpha*am,0,1));changed=np.clip(baked+(six.h.tone(base+light*material,q!=0)-six.h.tone(base,q!=0))*coverage,0,1);native=np.r_[texture[:3]*baked,texture[3]*alpha];candidate=np.r_[texture[:3]*changed,texture[3]*alpha]
 if flags!='0x2a':
  dist=np.minimum(1.,np.linalg.norm(world-camera,axis=1)*float(six.f32(.2)));height=np.clip((160-world[:,2])/155,0,1)**1.6;amount=float(weights@(dist*height))*.92
  for rgba in(native,candidate):rgba[:3]=rgba[:3]*(1-amount)+six.f32([.12,.16,.2])*amount
 for rgba in(native,candidate):rgba[3]*=am
 return native*255,candidate*255,{'slots':details,'weights':weights.tolist(),'relativePixel':pixel.tolist(),'objectOriginRelative':objrel.tolist(),'cameraOrigin':camera.tolist(),'relativeNormal':None if normal is None else normal.tolist()}
def cases():
 result=six.cases();assert len(result)==72;start=len(result)
 for tr in([0.,0.,0.],[32768.,-16384.,0.],[-32768.,16384.,0.]):
  for slot in range(3):
   c=six.h.angular_case(.26,.5,slot=slot,translation=tr);c.update(name=f'point-slot-{slot}-translation-{tr[0]}',spotMask=0,group='point-slot');result.append(c)
 for tr in([32768.,-16384.,0.],[-32768.,16384.,0.]):
  for scale in(.0078125,.015625,.03125):
   for mask in(0,2,5):
    c=six.h.angular_case(.26,.5,translation=tr);c.update(name=f'small-mixed-{tr[0]}-{scale}-mask-{mask}',linear=np.diag([scale,scale,1.]).tolist(),projectionScale=[1/scale,1/scale,1.],points=[[0,0,.45],[0,0,.45],[0,0,.45]],axes=[[0,0,-1.]]*3,inner=[.95]*3,outer=[.7]*3,spotMask=mask,tag=six.h.tag(7,7),group='small-point-mixed');result.append(c)
   for slot in range(3):
    c=six.h.angular_case(.26,.5,slot=slot,translation=tr);c.update(name=f'small-point-{tr[0]}-{scale}-slot-{slot}',linear=np.diag([scale,scale,1.]).tolist(),projectionScale=[1/scale,1/scale,1.],points=[[0,0,.45],[0,0,.45],[0,0,.45]],spotMask=0,group='small-point-only');result.append(c)
 for label,extra in(('point-zero-tag',{'tag':0}),('point-zero-colors',{'rgb':[[0,0,0]]*3}),('point-zero-radius',{'radii':[0,0,0]}),('point-zero-distance',{'points':[[.015625,-.234375,0],[.4,.1,.7],[-.3,.25,.9]]})):
  c=six.h.angular_case(.26,.5,translation=[-32768.,16384.,0.]);c.update(name=label,spotMask=0,group='point-off-guard',nativeExact=True,positions=[[-.75,-.625,0],[.75,-.625,0],[0,.75,0]],**extra);result.append(c)
 assert len(result)-start==49 and len(result)==121;return result
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args();path=R/'relative-light-v7-manifest.json';assert sha(path.read_bytes())==MANIFEST_SHA;m=json.loads(path.read_bytes());cs=cases();old=json.loads((P/'host-relative-v6.json').read_bytes());assert cs[:72]==old['caseInputMatrix'];matrix=R/'test-case-inputs.json';assert not matrix.exists();matrix.write_text(json.dumps(cs,indent=2)+'\n');pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(path,Path(__file__),HELPER,matrix,P/'host-relative-v6.json')};r=six.h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetActiveUniform':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetActiveAttrib':(None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));precision=I();ranges=(I*2)();r.call('glGetShaderPrecisionFormat',0x8b30,0x8df2,ranges,C.byref(precision));assert precision.value>=23;fail=[];v6bad=[];rows=[];maxv7=maxv6=0.;off=alpha=witness=0
 try:
  for profile in m['profiles']:
   programs={};sources={}
   for kind in('native','parentV6','candidate'):
    pair=[]
    for stage in('vertex','fragment'):
     entry=profile[kind][stage];data=(W/entry['path']).read_bytes();assert len(data)==entry['bytes']and sha(data)==entry['sha256'];pins[entry['path']]=entry['sha256'];pair.append(data)
    sources[kind]=pair;programs[kind]=six.h.old.program(r,*pair)
   um=six.h.old.metadata(r,programs['parentV6'],True);assert six.h.old.metadata(r,programs['candidate'],True)==um;assert six.h.old.metadata(r,programs['candidate'],False)==six.h.old.metadata(r,programs['parentV6'],False);oldVary=six.stage_budget(sources['parentV6'][0],'varying')[0];newVary=six.stage_budget(sources['candidate'][0],'varying')[0];assert newVary==oldVary-1;records=[]
   for index,c in enumerate(cs):
    images={kind:six.draw(r,p,c)for kind,p in programs.items()};en,ev,detail=oracle(c,profile['quality'],profile['flags']);pixel={kind:im[24,32].astype(float)for kind,im in images.items()};error={kind:np.abs(value-(en if kind=='native'else ev))for kind,value in pixel.items()};e7=float(error['candidate'][:3].max());e6=float(error['parentV6'][:3].max());ee=float(error['native'][:3].max());ae=max(float(x[3])for x in error.values());maxv7=max(maxv7,e7);maxv6=max(maxv6,e6);assert all(np.array_equal(im[:,:,3],images['native'][:,:,3])for im in images.values());alpha+=1
    if ee>3 or e7>3 or ae>1.1:fail.append({'flags':profile['flags'],'q':profile['quality'],'case':index,'name':c['name'],'native':ee,'V7':e7,'alpha':ae})
    if e6>3:v6bad.append({'flags':profile['flags'],'q':profile['quality'],'case':index,'name':c['name'],'V6ErrorAgainstAllRelativeContract':e6})
    nativeexact=c.get('nativeExact',False)or(c['name']=='AlphaModulate-zero'and profile['flags']=='0x42e')
    if nativeexact:assert np.array_equal(images['native'],images['candidate']),(c['name'],'nativeoffRGBA');off+=1
    pointRescue=c['group']=='small-point-only'and np.array_equal(images['native'][24,32],images['parentV6'][24,32])and np.max(np.abs(pixel['candidate'][:3]-pixel['native'][:3]))>3
    witness+=int(pointRescue);records.append({'index':index,'name':c['name'],'group':c['group'],'V7RGBErrorByte':e7,'V6RGBErrorAgainstV7ContractByte':e6,'nativeRGBErrorByte':ee,'alphaOracleErrorByte':ae,'wholeImageNativeAlphaExact':True,'nativeRGBAExact':nativeexact,'pointRescueWitness':bool(pointRescue),'actualPixel':{kind:v.tolist()for kind,v in pixel.items()},'expectedV7':ev.tolist(),'reference':detail})
   rows.append({'flags':profile['flags'],'q':profile['quality'],'V6VaryingVectors':oldVary,'V7VaryingVectors':newVary,'activeUniformsExactV6':um,'cases':records})
  assert witness>0;result={'schema':'rrp-v7-all-relative-host-qualification-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if not fail else'failed','failures':fail,'sourceBinding':pins,'profiles':rows,'caseCountPerProfile':121,'original72InputsBytePreservedInJSON':True,'RGBToleranceByteUnchanged':3.,'alphaOracleToleranceByteUnchanged':1.1,'V7MaxRGBErrorByte':maxv7,'V6MaxRGBErrorAgainstV7ContractByte':maxv6,'V6DiscrepanciesPreserved':v6bad,'nativeOffRGBAExactChecks':off,'wholeImageAlphaExactChecks':alpha,'smallSinglePointRescueWitnesses':witness,'renderer':r.c.renderer,'actualGLVersion':r.c.version,'fragmentHighpBits':precision.value,'pointV6ByteIdentityRequired':False,'runtimeEnabled':False,'actualGame':False,'physicalPhone':False,'limits':['All-role relative delta/normal oracle intentionally supersedes V6 absolute point branch; V6 errors against this new contract remain recorded, not labelled as a failure of its old contract.','Controlled float32-uploaded planar/affine triangles and target oracle, plus whole-image alpha/native-off controls; no real renderer/source/queue or physical GPU qualification.','V7 reduces one declared varying vector and shares lighting arithmetic; no performance/FPS claim follows without separate measurements.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());p=R/'host-qualification.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'status':result['status'],'V7max':maxv7,'V6max':maxv6,'failures':len(fail),'cases':len(cs)*12,'pointRescueWitnesses':witness,'nativeExact':off}))
 if fail:raise SystemExit(1)
if __name__=='__main__':main()
