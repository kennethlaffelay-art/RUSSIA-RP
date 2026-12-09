"""Additional derivative-degeneration witness using exact V6 programs."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[4]
spec=importlib.util.spec_from_file_location('rrp_v6_host_ro',R/'test_v6_host.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
PROBE=b'''#version 100
#extension GL_OES_standard_derivatives : require
precision highp float;
varying highp vec4 rrpW_World;varying highp vec3 rrpR_World;
varying highp vec3 rrpW_Base;varying lowp vec4 Out_Color;
varying mediump vec2 Out_Tex0;uniform sampler2D Diffuse;
void main(){highp vec3 a=cross(dFdx(rrpW_World.xyz),dFdy(rrpW_World.xyz));
highp vec3 b=cross(dFdx(rrpR_World),dFdy(rrpR_World));
highp float an=max(max(abs(a.x),abs(a.y)),abs(a.z));
highp float bn=max(max(abs(b.x),abs(b.y)),abs(b.z));
gl_FragColor=vec4(an>1.e-20?1.:0.,bn>1.e-20?1.:0.,rrpW_World.w>1.e-12?1.:0.,texture2D(Diffuse,Out_Tex0).a*Out_Color.a);
if(dot(rrpW_Base,vec3(1.))< -1.e10)gl_FragColor=Out_Color;}
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args();manifest=R/'spot-prototype-v6-manifest.json';m=json.loads(manifest.read_bytes());probe=R/'normal-guard-diagnostic.fragment.glsl';assert not probe.exists()or probe.read_bytes()==PROBE
 if not probe.exists():probe.write_bytes(PROBE)
 pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),(R/'test_v6_host.py').relative_to(W).as_posix():sha((R/'test_v6_host.py').read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes()),probe.relative_to(W).as_posix():sha(PROBE)};r=t.h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,typ,args)for name,(typ,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));rows=[];witnesses=0;worst=0.
 try:
  for profile in m['profiles']:
   programs={}
   for kind in('native','parentV5','candidate'):
    pair=[]
    for stage in('vertex','fragment'):
     b=profile[kind][stage];raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];pair.append(raw)
    programs[kind]=t.h.old.program(r,*pair)
   vertex=(W/profile['candidate']['vertex']['path']).read_bytes();programs['probe']=t.h.old.program(r,vertex,PROBE)
   for trans in([32768.,-16384.,0.],[-32768.,16384.,0.]):
    for scale in(.0078125,.015625,.03125):
     c=t.h.angular_case(.26,.5,translation=trans);c.update(name=f'normal-small-{trans[0]}-{scale}',linear=np.diag([scale,scale,1.]).tolist(),projectionScale=[1/scale,1/scale,1.],points=[[0,0,.45],[.4,.1,.7],[-.3,.25,.9]],axes=[[0,0,-1.]]*3,inner=[.95]*3,outer=[.7]*3,spotMask=1,tag=t.h.tag(1,1));images={name:t.draw(r,p,c)for name,p in programs.items()};en,ev,detail=t.oracle(c,profile['quality'],profile['flags']);pixel=images['candidate'][24,32].astype(float);error=float(np.max(np.abs(pixel[:3]-ev[:3])));worst=max(worst,error);assert error<=3.,(profile['flags'],profile['quality'],c['name'],error);assert all(np.array_equal(im[:,:,3],images['native'][:,:,3])for name,im in images.items()if name!='probe'),(profile['flags'],'alpha');probePixel=images['probe'][24,32].tolist();witness=probePixel[:3]==[0,255,255];delta=int(np.max(np.abs(images['candidate'][24,32,:3].astype(int)-images['native'][24,32,:3].astype(int))));v5delta=int(np.max(np.abs(images['parentV5'][24,32,:3].astype(int)-images['native'][24,32,:3].astype(int))));witnesses+=int(witness and delta>3 and v5delta==0);rows.append({'flags':profile['flags'],'q':profile['quality'],'translation':trans,'scaleXY':scale,'diagnosticOldNValidRelativeNValidDetValid':probePixel[:3],'relativeNRescuesSpot':witness and delta>3 and v5delta==0,'nativePixel':images['native'][24,32].tolist(),'V5Pixel':images['parentV5'][24,32].tolist(),'V6Pixel':pixel.tolist(),'expectedV6':ev.tolist(),'V6MaxRGBErrorByte':error,'V6NativeMaxRGBDeltaByte':delta,'V5NativeMaxRGBDeltaByte':v5delta,'wholeImageAlphaExact':True,'reference':detail})
  assert witnesses>0
  report={'schema':'rrp-v6-relative-normal-independent-guard-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','renderer':r.c.renderer,'caseCount':len(rows),'relativeNRescueWitnesses':witnesses,'V6MaxRGBErrorByte':worst,'RGBToleranceByteUnchanged':3.,'sourceBinding':pins,'rows':rows,'diagnosticFragmentIsMeasurementOnly':True,'runtimeEnabled':False,'actualGame':False,'limits':['Source geometry and projection retain native float32 quantization; this test deliberately exposes separate absolute/relative derivative normal validity.','Diagnostic colors encode Boolean guards and do not estimate normal floating point registers.','LAB-only shader test, not a Game/native transport or physical phone test.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());p=R/'host-relative-normal-guard.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'cases':len(rows),'rescueWitnesses':witnesses,'maxRGBErrorByte':worst}))
if __name__=='__main__':main()
