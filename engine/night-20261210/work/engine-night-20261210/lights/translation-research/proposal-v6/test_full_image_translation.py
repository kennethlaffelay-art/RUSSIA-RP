"""Whole-image actual-driver translation stability, exact binary geometry."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[4]
s=importlib.util.spec_from_file_location('rrp_v6_host_ro',R/'test_v6_host.py');t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.parse_args();manifest=R/'spot-prototype-v6-manifest.json';m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),(R/'test_v6_host.py').relative_to(W).as_posix():sha((R/'test_v6_host.py').read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};r=t.h.old.helper.Renderer();U=C.c_uint;I=C.c_int;r.g.update({name:r.c.fn(name,typ,args)for name,(typ,args)in{'glFrontFace':(None,[U]),'glDrawArrays':(None,[U,I,I])}.items()});r.vbo=r.buffer(0x8892,np.zeros((3,9),'<f4'));r.textureID=r.texture(np.array([[[170,140,110,171]]],np.uint8));rows=[];maxv6=maxv5=0;bad=0;pixels=0
 try:
  for profile in m['profiles']:
   programs={}
   for kind in('native','parentV5','candidate'):
    pair=[]
    for stage in('vertex','fragment'):
     b=profile[kind][stage];raw=(W/b['path']).read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];pair.append(raw)
    programs[kind]=t.h.old.program(r,*pair)
   images={}
   for tr in([0.,0.,0.],[32768.,-16384.,0.],[-32768.,16384.,0.]):
    for mask in(0,2,7):
     c=t.h.angular_case(2e-4,.5,1.,1,tr);c.update(tag=t.h.tag(7,7),spotMask=mask,positions=[[-.75,-.625,0],[.75,-.625,0],[0,.75,0]]);images[tuple(tr),mask]={kind:t.draw(r,p,c)for kind,p in programs.items()}
   for mask in(0,2,7):
    origin=images[(0.,0.,0.),mask]
    for tr in((32768.,-16384.,0.),(-32768.,16384.,0.)):
     current=images[tr,mask];coverage=origin['native'][:,:,3]!=64;assert int(coverage.sum())>500;delta={kind:np.abs(current[kind][:,:,:3].astype(int)-origin[kind][:,:,:3].astype(int))for kind in programs};assert np.array_equal(origin['native'],current['native']);assert all(np.array_equal(im[:,:,3],origin['native'][:,:,3])for im in current.values());e6=int(delta['candidate'].max());e5=int(delta['parentV5'].max());maxv6=max(maxv6,e6);maxv5=max(maxv5,e5);bad+=int(e6>3);pixels+=int(coverage.sum())*3;rows.append({'flags':profile['flags'],'q':profile['quality'],'translation':tr,'mask':mask,'nativeFullRGBAExactOrigin':True,'allVersionsAlphaExactOrigin':True,'coveredRGBChannels':int(coverage.sum())*3,'V5MaxOriginRGBDifferenceByte':e5,'V6MaxOriginRGBDifferenceByte':e6,'V5ChannelsAbove3Byte':int((delta['parentV5']>3).sum()),'V6ChannelsAbove3Byte':int((delta['candidate']>3).sum())})
  report={'schema':'rrp-v6-whole-image-translation-stability-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if bad==0 else'failed','failures':bad,'renderer':r.c.renderer,'caseComparisons':len(rows),'coveredRGBChannelComparisons':pixels,'V5MaxOriginRGBDifferenceByte':maxv5,'V6MaxOriginRGBDifferenceByte':maxv6,'RGBToleranceByteUnchanged':3.,'sourceBinding':pins,'rows':rows,'runtimeEnabled':False,'actualGame':False,'limits':['Exactly binary-representable triangle vertices avoid native geometry movement; same native full RGBA verified across translations.','Origin-vs-translated full image comparison tests translation stability, not an independent physical radiance reference. Target CPU oracle remains separately qualified.','World light uniforms are actual float32 uploads and can already lose source precision; no recovery of pre-upload precision is claimed.']}
 finally:r.close()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());p=R/'host-full-image-translation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'comparisons':len(rows),'maxV5':maxv5,'maxV6':maxv6,'failures':bad,'RGBChannels':pixels}))
 if bad:raise SystemExit(1)
if __name__=='__main__':main()
