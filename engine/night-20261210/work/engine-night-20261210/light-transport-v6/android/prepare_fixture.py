"""Build source-bound native producer/context-only V6 consumer GLES2 fixture."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;T=R.parent;N=T.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 core=T/'light_transport_v6.h';assert sha(core.read_bytes())=='151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de';rangeheader=N/'lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h';assert sha(rangeheader.read_bytes())=='549e701e5f95e0372b3cffd013e2d04719ce7f665e57f798519f070c1115a5a6';manifest=N/'lights/translation-research/proposal-v6/spot-prototype-v6-manifest.json';assert sha(manifest.read_bytes())=='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7';policy=T/'source-policy.json';meta=json.loads(policy.read_bytes());assert meta['manifest']['sha256']==sha(manifest.read_bytes())and meta['generatedHeaderSHA256']==sha((T/'qualified_sources_v6.h').read_bytes());pins={}
 for p in(core,rangeheader,manifest,policy,T/'qualified_sources_v6.h',N/'light-transport/light_transport.h',N/'light-transport/bounded_storage.h',N/'lights/translation-research/proposal-v6/relative_snapshot.h',W/'work/engine-skin-20261210/materials/sha256.h',Path(__file__)):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 lines=['#pragma once','struct EmbeddedSource{unsigned id;const char*flags;int quality;const char*vertex;const char*fragment;const char*nativeVertex;const char*nativeFragment;};static const EmbeddedSource embedded[]={']
 for row in meta['profiles']:
  parts=[]
  for kind in('candidate','baseline'):
   for stage in('vertex','fragment'):
    b=row[kind][stage];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];parts.append('R"RRPCONSUMER('+data.decode()+')RRPCONSUMER"')
  lines.append('{'+','.join([str(row['id']),json.dumps(row['flags']),str(row['quality']),*parts])+'},')
 vertices=np.c_[np.array([[-.8,-.7,0],[.8,-.7,0],[0,.8,0]],'<f4'),np.tile(np.array([.2,.25,.3,.8],'<f4'),(3,1)),np.full((3,2),.5,dtype='<f4')].astype('<f4');meshsha=sha(vertices.tobytes());lines.append('};static const char*meshSHA256="'+meshsha+'";');lines.append('static const float vertices[]={' +','.join(format(float(x),'.9g')+('f'if'.'in format(float(x),'.9g')or'e'in format(float(x),'.9g')else'.f')for x in vertices.ravel())+'};')
 helper=[]
 for tr in((0.,0.,0.),(-32768.,16384.,0.)):
  world=(vertices[:,:3]+np.array(tr,np.float32)).astype(np.float32);screen=(world-np.array(tr,np.float32)).astype(np.float32)[:,:2].astype(float);matrix=np.vstack((screen.T,np.ones(3)));maximum=1.;covered=0
  for y in range(64):
   for x in range(64):
    weights=np.linalg.solve(matrix,[2*(x+.5)/64-1,2*(y+.5)/64-1,1])
    if min(weights)<0:continue
    covered+=1
    for hx,hy in((x//2*2,y//2*2),(x//2*2+1,y//2*2),(x//2*2,y//2*2+1),(x//2*2+1,y//2*2+1)):
     lam=np.linalg.solve(matrix,[2*(hx+.5)/64-1,2*(hy+.5)/64-1,1]);maximum=max(maximum,float(sum(abs(lam))))
  assert maximum<2. and covered>500;helper.append({'objectTranslation':tr,'uploadedFloat32ScreenVertices':screen.tolist(),'coveredSamples':covered,'helperScreenBarycentricL1MaximumDouble':maximum,'suppliedCertificateBound':2.,'clipW':1.})
 header=R/'embedded_sources.h';header.write_bytes(('\n'.join(lines)+'\n').encode());prefixPath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=prefixPath.read_text().split('struct Case{')[0].replace('#include "point_sources.h"','#include "embedded_sources.h"\n#include "../qualified_sources_v6.h"\n#include "../../../engine-skin-20261210/materials/sha256.h"\n#include <atomic>\n#include <condition_variable>\n#include <functional>\n#include <memory>\n#include <mutex>\n#include <set>\n#include <sstream>\n#include <thread>').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';cpp=R/'consumer_fixture.cpp';cpp.write_bytes((prefix+body.read_text()).encode());helperPath=R/'helper-bounds.json';helperPath.write_text(json.dumps({'meshSHA256':meshsha,'vertices':vertices.tolist(),'rasterCertificates':helper,'producerImplemented':'controlled immutable fixture geometry only','actualRendererCertificateProducer':False},indent=2)+'\n')
 for p in(prefixPath,header,body,cpp,helperPath):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'consumer-fixture-x86_64';args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-static-libstdc++','-pthread','-Wall','-Wextra','-Werror',str(cpp),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];p=subprocess.run(args,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode();assert 0<binary.stat().st_size<16*1024**2
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-v6-native-consumer-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':bind(binary),'command':args,'profileCount':12,'logicalObjects':14,'floatLanes':48,'nativeProducerThread':True,'contextOnlyConsumerThread':True,'meshSHA256':meshsha,'controlledRasterCertificates':helper,'actualGPUExecuted':False,'actualGame':False,'rangeCertificateProducerImplemented':False,'limits':['Source-bound standalone native ELF only. Its copied geometry/raster certificates are derived for its controlled triangle, not discovered in a Game renderer.','NativeAlphaModulate=.7, finiteRGBA8texture, identity clip/projection and bounded nativefog uniforms are fixture-owned prerequisites.','Component context epoch revocation is tested without destroying the actual EGL context; handles may be deliberately reused only inside this owned fixture.']};target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'buildReceipt':bind(target),'artifact':report['artifact'],'sourcePins':len(pins)}))
if __name__=='__main__':main()
