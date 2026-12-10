"""Build NEW owned native V7+cache fixture; never executes ADB or an APK."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,subprocess,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;T=R.parent;N=T.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def num(x):
 s=format(float(x),'.9g');return s+('f'if'.'in s or'e'in s else'.f')
def main():
 backend=N/'light-transport-v7/backend.h';assert sha(backend.read_bytes())=='3734e9ce5dc4efd6fd987a9597b3acab8cf241b3bb10140e0b26071be4a2f78d'
 core=N/'light-transport-v6/light_transport_v6.h';assert sha(core.read_bytes())=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de'
 cache=N/'uniform-cache-v1/uniform_cache.h';assert sha(cache.read_bytes())=='3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1'
 rangeheader=N/'lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h';assert sha(rangeheader.read_bytes())=='549e701e5f95e0372b3cffd013e2d04719ce7f665e57f798519f070c1115a5a6'
 manifest=N/'lights/translation-research/proposal-v7/relative-light-v7-manifest-v2.json';assert sha(manifest.read_bytes())=='0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa'
 policy=N/'light-transport-v7/source-policy.json';meta=json.loads(policy.read_bytes());assert meta['manifest']['sha256']==sha(manifest.read_bytes())and meta['generatedHeaderSHA256']==sha((N/'light-transport-v7/qualified_sources_v7.h').read_bytes())
 oracle=N/'lights/translation-research/proposal-v7/test_host.py';spec=importlib.util.spec_from_file_location('v7_controlled_fixture_oracle',oracle);o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)
 pins={}
 for p in(backend,core,cache,rangeheader,manifest,policy,N/'light-transport-v7/qualified_sources_v7.h',N/'light-transport/light_transport.h',N/'light-transport/bounded_storage.h',N/'lights/translation-research/proposal-v6/relative_snapshot.h',W/'work/engine-skin-20261210/materials/sha256.h',Path(__file__),T/'derive_fixture.py',R/'fixture-derivation.json',oracle,o.HELPER,o.six.HELPER,Path(o.six.h.__file__)):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 lines=['#pragma once','struct EmbeddedSource{unsigned id;const char*flags;int quality;const char*vertex;const char*fragment;const char*nativeVertex;const char*nativeFragment;};static const EmbeddedSource embedded[]={']
 for row in meta['profiles']:
  parts=[]
  for kind in('candidate','baseline'):
   for stage in('vertex','fragment'):
    b=row[kind][stage];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];parts.append('R"RRPCONSUMER('+data.decode()+')RRPCONSUMER"')
  lines.append('{'+','.join([str(row['id']),json.dumps(row['flags']),str(row['quality']),*parts])+'},')
 vertices=np.c_[np.array([[-.8,-.7,0],[.8,-.7,0],[0,.8,0]],'<f4'),np.tile(np.array([.2,.25,.3,.8],'<f4'),(3,1)),np.full((3,2),.5,dtype='<f4')].astype('<f4');meshsha=sha(vertices.tobytes());lines.append('};static const char*meshSHA256="'+meshsha+'";');lines.append('static const float vertices[]={' +','.join(num(x)for x in vertices.ravel())+'};')
 targets=[];caseRows=[]
 for row in meta['profiles']:
  perFrame=[]
  for tr in([0.,0.,0.],[-32768.,16384.,0.]):
   perOffset=[]
   for offset in(0.,.125):
    perShift=[]
    for shift in(0.,.7):
     c=o.six.h.angular_case(.26,.5,translation=tr);points=np.array([[np.float32(np.float32(-.4)+np.float32(shift)),0,.45],[.4,.1,.7],[-.3,.25,.9]],np.float32);position=vertices[:,:3].copy();position[:,0]=np.float32(position[:,0]+np.float32(offset));c.update(name=f'fixture-tr{tr[0]}-obj{offset}-light{shift}',positions=position.astype(float).tolist(),points=points.astype(float).tolist(),axes=(-points).astype(float).tolist(),inner=[.95]*3,outer=[.7]*3,radii=[.85,1.3,1.5],rgb=[[1.1,.7,.4],[.25,.7,.9],[.8,.3,.15]],spotMask=2,tag=o.six.h.tag(7,7));native,candidate,detail=o.oracle(c,row['quality'],row['flags']);perShift.append(np.array([native,candidate]).astype(np.float32).tolist());caseRows.append({'source':row['id'],'frameTranslation':tr,'objectOffset':offset,'lightShift':shift,'case':c,'nativeExpectedHistoricalDouble':native.tolist(),'candidateExpectedHistoricalDouble':candidate.tolist(),'details':detail})
    perOffset.append(perShift)
   perFrame.append(perOffset)
  targets.append(perFrame)
 def brace(x):return '{'+','.join(brace(y)if isinstance(y,list)else num(y)for y in x)+'}'
 lines.append('static const float targetExpected[12][2][2][2][2][4]='+brace(targets)+';')
 targetPath=R/'target-oracles.json';targetPath.write_text(json.dumps({'schema':'controlled-V7-cache-fixture-f32-table-v1','actualRendererCertificateProducer':False,'targetPixel':[32,24],'RGBToleranceByte':3.,'alphaToleranceByte':1.1,'rows':caseRows},indent=2)+'\n')
 helper=[]
 for tr in((0.,0.,0.),(-32768.,16384.,0.)):
  for offset in(0.,.125):
   objectOrigin=np.array(tr,np.float32);objectOrigin[0]=np.float32(objectOrigin[0]+np.float32(offset));world=(vertices[:,:3]+objectOrigin).astype(np.float32);screen=(world-np.array(tr,np.float32)).astype(np.float32)[:,:2].astype(float);matrix=np.vstack((screen.T,np.ones(3)));maximum=1.;covered=0
   for y in range(64):
    for x in range(64):
     weights=np.linalg.solve(matrix,[2*(x+.5)/64-1,2*(y+.5)/64-1,1])
     if min(weights)<0:continue
     covered+=1
     for hx,hy in((x//2*2,y//2*2),(x//2*2+1,y//2*2),(x//2*2,y//2*2+1),(x//2*2+1,y//2*2+1)):
      lam=np.linalg.solve(matrix,[2*(hx+.5)/64-1,2*(hy+.5)/64-1,1]);maximum=max(maximum,float(sum(abs(lam))))
   assert maximum<2. and covered>500;helper.append({'cameraXY':tr,'objectOffset':offset,'uploadedFloat32ScreenVertices':screen.tolist(),'coveredSamples':covered,'helperScreenBarycentricL1MaximumDouble':maximum,'suppliedCertificateBound':2.,'clipW':1.})
 header=R/'embedded_sources.h';header.write_bytes(('\n'.join(lines)+'\n').encode());prefixPath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=prefixPath.read_text().split('struct Case{')[0].replace('#include "point_sources.h"','#include "embedded_sources.h"\n#include "../../light-transport-v7/qualified_sources_v7.h"\n#include "../prepared_mesh.h"\n#include "../mesh_fixtures.h"\n#include "../../../engine-skin-20261210/materials/sha256.h"\n#include <atomic>\n#include <condition_variable>\n#include <functional>\n#include <memory>\n#include <mutex>\n#include <set>\n#include <sstream>\n#include <thread>').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';cpp=R/'consumer_fixture.cpp';cpp.write_bytes((prefix+body.read_text()).encode());helperPath=R/'helper-bounds.json';helperPath.write_text(json.dumps({'meshSHA256':meshsha,'vertices':vertices.tolist(),'rasterCertificates':helper,'producerImplemented':'controlled immutable fixture geometry only','actualRendererCertificateProducer':False},indent=2)+'\n')
 for p in(prefixPath,header,body,cpp,helperPath,targetPath,T/'prepared_mesh.h',T/'mesh_fixtures.h',T/'mesh-fixtures.json',T/'prepare_fixtures.py',N/'mesh-bounds-v1/mesh_bounds.h',N/'mesh-bounds-v1/range_adapter.h',N/'mesh-bounds-v1/proof.json',T/'build/r-0711c921/report.json'):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'consumer-fixture-x86_64';args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-static-libstdc++','-pthread','-Wall','-Wextra','-Werror',str(cpp),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];p=subprocess.run(args,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode();assert 0<binary.stat().st_size<16*1024**2
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-owned-mesh-computed-bounds-v7-backend-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':bind(binary),'command':args,'profileCount':12,'logicalObjects':14,'floatLanes':48,'nativeProducerThread':True,'contextOnlyConsumerThread':True,'meshSHA256':meshsha,'controlledRasterCertificates':helper,'actualGPUExecuted':False,'actualGame':False,'rangeCertificateProducerImplemented':False,'limits':['Source-bound standalone native ELF only. Certificates derive from its controlled triangle, not a Game renderer.','NativeAlphaModulate=.7, finiteRGBA8texture, identity clip/projection and bounded nativefog uniforms are fixture prerequisites.','Context epoch revocation is tested without destroying EGL; handles may be deliberately reused only inside this owned fixture.','Old ticket producer rejection invokes the caller original route; no private backend queue injection or stale-current-camera consumer counter claim.','Original callback writes zero new uniforms itself; preceding failed cache upload may have already written a partial candidate program, which is never drawn.','No TSAN, realGame, physical GPU, FPS or performance claim.']};target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'buildReceipt':bind(target),'artifact':report['artifact'],'sourcePins':len(pins)}))
if __name__=='__main__':main()
