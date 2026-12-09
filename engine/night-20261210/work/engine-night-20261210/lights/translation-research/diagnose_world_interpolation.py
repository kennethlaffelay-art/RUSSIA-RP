"""Independent host measurement of absolute-world interpolation precision.

The diagnostic fragment is explicitly a measurement instrument, not V6. Exact
V5 vertex and exact V5 full fragment are also drawn in the same context.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;L=R.parent;W=R.parents[3]
HELPER=L/'validation/test_v5_host.py';MANIFEST=L/'spot-prototype-v5-manifest.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(x):return np.asarray(x,np.float32).astype(float)
def norm(v):v=np.asarray(v,float);return v/math.hypot(*v)
DIAGNOSTIC=b'''#version 100
precision highp float;
varying highp vec4 rrpW_World;
varying highp vec3 rrpW_Base;
varying lowp vec4 Out_Color;
varying mediump vec2 Out_Tex0;
uniform sampler2D Diffuse;
uniform highp vec3 DirLight2Direction;
void main(){
 highp vec3 toLight=DirLight2Direction-rrpW_World.xyz;
 highp float retain=dot(rrpW_Base,vec3(1.))+rrpW_World.w;
 lowp vec4 texel=texture2D(Diffuse,Out_Tex0);
 gl_FragColor=vec4(clamp(toLight.xy*64.+.5,0.,1.),clamp(toLight.z,0.,1.),texel.a*Out_Color.a);
 // Retain original varyings in the linked measurement interface. This finite
 // controlled fixture never takes this branch; it is not a runtime policy.
 if(retain< -1.e10)gl_FragColor=texel*Out_Color;
}
'''
def reference(h,c,pos,mode='double-interpolation'):
 tr,points,axes,inner,outer,radii,rgb,smask=h.inputs(c);world=f32(f32(pos)+tr);screen=f32(world-tr)[:,:2];sx,sy=2*(32+.5)/64-1,2*(24+.5)/64-1;weights=np.linalg.solve(np.vstack((screen.T,np.ones(3))),np.array([sx,sy,1.]));pixel=weights@world
 if mode=='rounded-interpolation':pixel=f32(pixel)
 normal=norm(np.cross(world[1]-world[0],world[2]-world[0]));light=np.zeros(3);details=[]
 for i in range(3):
  delta=points[i]-pixel;dist=math.hypot(*delta);cone=1.
  if int(smask)&(1<<i):
   cosine=float(np.dot(norm(axes[i]),-delta/dist));t=np.clip((cosine-outer[i])/(inner[i]-outer[i]),0,1);cone=t*t*(3-2*t)
  else:cosine=t=None
  response=max(float(normal@(delta/dist)),0)*(1-(dist/radii[i])**2)**2*cone if 1.e-4<dist<radii[i]else 0.;light+=response*rgb[i];details.append({'slot':i,'cosine':cosine,'t':None if t is None else float(t),'cone':float(cone),'response':float(response)})
 base=f32([.15,.16,.17])*f32([.4,.3,.2])+f32([.2,.25,.3]);alpha=float(f32(.85))*float(f32(.8));texture=np.array([170,140,110,171])/255.;coverage=texture[3]*alpha;color=np.clip(base+light*f32([.8,.7,.6]),0,1);changed=np.clip(np.clip(base,0,1)+(color-np.clip(base,0,1))*coverage,0,1);rgba=np.r_[texture[:3]*changed,texture[3]*alpha]*255
 return rgba,{'vertexWorld':world.tolist(),'screen':screen.tolist(),'weights':weights.tolist(),'interpolatedWorld':pixel.tolist(),'pointUniform':points[1].tolist(),'expectedToXY':(points[1]-pixel)[:2].tolist(),'slots':details}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args();assert sha(MANIFEST.read_bytes())=='8c4084908d21c26d550061b502f768442f9a9aba366b649035ed2f3b813c73c1';manifest=json.loads(MANIFEST.read_bytes());s=importlib.util.spec_from_file_location('rrp_translation_readonly_v5',HELPER);h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
 pins={HELPER.relative_to(W).as_posix():sha(HELPER.read_bytes()),MANIFEST.relative_to(W).as_posix():sha(MANIFEST.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};profile=manifest['profiles'][0];assert profile['flags']=='0x2a'and profile['quality']==0;v=(W/profile['candidate']['vertex']['path']).read_bytes();f=(W/profile['candidate']['fragment']['path']).read_bytes();assert sha(v)==profile['candidate']['vertex']['sha256']and sha(f)==profile['candidate']['fragment']['sha256'];pins[profile['candidate']['vertex']['path']]=sha(v);pins[profile['candidate']['fragment']['path']]=sha(f)
 diagnostic=R/'world-to-light-diagnostic.fragment.glsl';assert not diagnostic.exists()or diagnostic.read_bytes()==DIAGNOSTIC;diagnostic.write_bytes(DIAGNOSTIC);r=h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,t,args)for name,(t,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I]),'glGetShaderPrecisionFormat':(None,[U,U,C.POINTER(I),C.POINTER(I)])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));rows=[]
 try:
  full=h.old.program(r,v,f);probe=h.old.program(r,v,DIAGNOSTIC)
  positions={'original':h.POSITION.copy(),'binary-grid':np.array([[-.75,-.625,0],[.75,-.625,0],[0,.75,0]],float)}
  for geometry,pos in positions.items():
   h.POSITION=pos.copy();images={}
   for label,tr in(('origin',[0.,0.,0.]),('positive-large',[32768.,-16384.,0.]),('negative-large',[-32768.,16384.,0.])):
    c=h.angular_case(2.e-4,.5,1.,1,tr);c.update(tag=h.tag(7,7),spotMask=2);actual=h.draw(r,full,c);measured=h.draw(r,probe,c);rgba=actual[24,32].astype(float);code=measured[24,32,:2].astype(float);ref,info=reference(h,c,pos);rounded,rinfo=reference(h,c,pos,'rounded-interpolation');original,*_=h.oracle(c,0,'0x2a');checkRef=h.oracle(c,0,'0x2a')[1];assert np.max(np.abs(ref-checkRef))<1e-8
    intervals=[[(channel-.5)/255/64-.5/64,(channel+.5)/255/64-.5/64]for channel in code]
    expectedTo=info['expectedToXY'];zeroExcluded=any(not(a-1e-12<=e<=b+1e-12)for(a,b),e in zip(intervals,expectedTo));images[label]=actual
    rows.append({'geometry':geometry,'translation':tr,'label':label,'actualFullV5Pixel':rgba.tolist(),'doubleInterpolationOracle':ref.tolist(),'roundedInterpolationOracle':rounded.tolist(),'doubleOracleMaxRGBErrorByte':float(np.max(np.abs(rgba[:3]-ref[:3]))),'roundedOracleMaxRGBErrorByte':float(np.max(np.abs(rgba[:3]-rounded[:3]))),'diagnosticRGCodes':code.tolist(),'diagnosticToXYIntervals':intervals,'diagnosticExcludesCPUExpectedTo':zeroExcluded,'referenceDetails':info,'roundedReferenceDetails':rinfo})
   for row in rows:
    if row['geometry']!=geometry:continue
    label=row['label'];row['alphaEqualOrigin']=bool(np.array_equal(images['origin'][:,:,3],images[label][:,:,3]));row['coverageEqualOrigin']=bool(np.array_equal(images['origin'][:,:,3]>0,images[label][:,:,3]>0));row['originTranslationRGBMaxDifferenceByte']=int(np.max(np.abs(images['origin'][:,:,:3].astype(int)-images[label][:,:,:3].astype(int))))
  result={'schema':'rrp-absolute-world-interpolator-precision-diagnosis-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'measured','actualGLVersion':r.c.version,'renderer':r.c.renderer,'rows':rows,'RGBToleranceByteUnchanged':3.,'sourceBinding':pins,'diagnosticFragmentSHA256':sha(DIAGNOSTIC),'exactOriginalV5VertexUsed':True,'exactOriginalV5FullFragmentUsedForRGB':True,'shaderV6Implemented':False,'originalFilesChanged':False,'actualGame':False,'physicalGPUPhone':False,'limits':['Diagnosticfragmentisameasurementinstrumentwithretainedvaryings, notanapprovedproductionshaderorV6.','RGBA8readback yieldsboundedToXYintervals withquantizationuncertainty; notexactfloatregisterreadout.','OnlyIntelANGLEdriverisobservedhere; AndroidSwiftShaderseparateproofoffersdifferentinterpolationbehavior.','Constanttranslation/planarcontrolledscene, notarbitraryworldgeometry/livestates.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==s for n,s in pins.items());p=R/'world-interpolation-diagnosis.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'rows':[{k:row[k]for k in('geometry','label','doubleOracleMaxRGBErrorByte','roundedOracleMaxRGBErrorByte','diagnosticRGCodes','diagnosticExcludesCPUExpectedTo','alphaEqualOrigin','coverageEqualOrigin','originTranslationRGBMaxDifferenceByte')}for row in rows]}))
if __name__=='__main__':main()
