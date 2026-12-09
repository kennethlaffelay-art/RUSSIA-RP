"""Compile exact frozen V6/V5/V4/native sources with f32 CPU reference data."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,subprocess,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;P=R.parent;W=R.parents[5]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def num(x):
 s=format(float(x),'.9g');return s+('f'if'.'in s or'e'in s else'.f')
def arr(x):return '{'+','.join(num(v)for v in x)+'}'
def mat(x):return '{'+','.join(arr(v)for v in x)+'}'
def main():
 helper=P/'test_v6_host.py';spec=importlib.util.spec_from_file_location('rrp_v6_exact_cpu_reference',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);manifest=P/'spot-prototype-v6-manifest.json';assert sha(manifest.read_bytes())=='554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7';handoff=P/'HOST-HANDOFF.json';assert sha(handoff.read_bytes())=='5045b42bdfb172e13e5ebbe21b131aea263aba8de3db93b249b2d4988120025a';m=json.loads(manifest.read_bytes());pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(helper,manifest,handoff,P/'relative_snapshot.h',P/'relative_snapshot_tests.cpp',W/'work/engine-night-20261210/light-transport/light_transport.h',W/'work/engine-night-20261210/light-transport/bounded_storage.h',W/'work/engine-night-20261210/lights/validation/test_v5_host.py')}
 host=P/'host-relative-v6.json';assert sha(host.read_bytes())=='bfb99535b108c1f3431027f9d265810e43f09f26a383de01818c16b5faec1f78';hm=json.loads(host.read_bytes());pins[host.relative_to(W).as_posix()]=sha(host.read_bytes());cases=t.cases();assert cases==hm['caseInputMatrix']and len(cases)==72
 for tr in([32768.,-16384.,0.],[-32768.,16384.,0.]):
  for scale in(.0078125,.015625,.03125):
   c=t.h.angular_case(.26,.5,translation=tr);c.update(name=f'normal-small-{tr[0]}-{scale}',linear=np.diag([scale,scale,1.]).tolist(),projectionScale=[1/scale,1/scale,1.],points=[[0,0,.45],[.4,.1,.7],[-.3,.25,.9]],axes=[[0,0,-1.]]*3,inner=[.95]*3,outer=[.7]*3,spotMask=1,tag=t.h.tag(1,1),group='normal-guard');cases.append(c)
 lines=['struct Source{const char*flags;int quality;bool fog,alphaModulate;int fragmentVectors,varyingVectors;const char*nativeVertex;const char*nativeFragment;const char*v4Vertex;const char*v4Fragment;const char*v5Vertex;const char*v5Fragment;const char*v6Vertex;const char*v6Fragment;};static const Source sources[]={']
 for row in m['profiles']:
  parts=[]
  for kind in('native','parentV4','parentV5','candidate'):
   for stage in('vertex','fragment'):
    b=row[kind][stage];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];parts.append('R"RRPV6('+data.decode()+')RRPV6"')
  fragment=(W/row['candidate']['fragment']['path']).read_text();vertex=(W/row['candidate']['vertex']['path']).read_text();fb=len(re.findall(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?\w+\s+\w+\s*;',fragment));vb=len(re.findall(r'\bvarying\s+(?:(?:lowp|mediump|highp)\s+)?\w+\s+\w+\s*;',vertex));assert fb<=16 and vb<=8
  lines.append('{'+','.join([json.dumps(row['flags']),str(row['quality']),str(row['flags']!='0x2a').lower(),str(row['flags']=='0x42e').lower(),str(fb),str(vb),*parts])+'},')
 lines.append('};struct Case{const char*name;const char*group;float tag,spotMask;float tr[3],points[3][3],axes[3][3],inner[3],outer[3],radii[3],rgb[3][3],alphaModulate;int textureAlpha;bool nativeExact,pointExact,originNarrow,translated,original,normalGuard;float positions[3][3],linear[3][3],projectionScale[3];};static const Case cases[]={')
 for c in cases:
  tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,*_=t.data(c);translated=bool(any(tr));origin=bool(c.get('narrow')and not translated and not c.get('nativeExact')and c['name']!='AlphaModulate-zero')
  lines.append('{'+','.join([json.dumps(c['name']),json.dumps(c['group']),num(c['tag']),num(mask),arr(tr),mat(points),mat(axes),arr(inner),arr(outer),arr(radii),mat(rgb),num(c.get('alphaModulate',.7)),str(c.get('textureAlpha',171)),str(c.get('nativeExact',False)).lower(),str(mask==0).lower(),str(origin).lower(),str(translated).lower(),str(c['group']=='original52').lower(),str(c['group']=='normal-guard').lower(),mat(pos),mat(linear),arr(c.get('projectionScale',[1,1,1]))])+'},')
 lines.append('};static const float expected[][78][3][4]={')
 for row in m['profiles']:
  values=[]
  for c in cases:
   native,v6,_=t.oracle(c,row['quality'],row['flags']);legacy=t.h.oracle(c,row['quality'],row['flags'])[1]if c['group']=='original52'else v6;values.append('{'+arr(native)+','+arr(legacy)+','+arr(v6)+'}')
  lines.append('{'+','.join(values)+'},')
 lines.append('};');probe=P/'normal-guard-diagnostic.fragment.glsl';pins[probe.relative_to(W).as_posix()]=sha(probe.read_bytes());lines.append('static const char*normalProbe=R"RRPPROBE('+probe.read_text()+')RRPPROBE";');header=R/'v6_sources.h';header.write_bytes(('\n'.join(lines)+'\n').encode());matrix=R/'case-input-matrix.json';matrix.write_text(json.dumps(cases,indent=2)+'\n')
 old=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=old.read_bytes().decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "v6_sources.h"\n#include "../relative_snapshot.h"').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';cpp=R/'v6_fixture.cpp';cpp.write_bytes((prefix+body.read_text()).encode())
 for p in(Path(__file__),header,matrix,body,cpp,old):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'v6-fixture-x86_64';assert not binary.exists();args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fno-builtin','-static-libstdc++','-Wall','-Wextra','-Werror',str(cpp),str(P/'relative_snapshot_tests.cpp'),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];p=subprocess.run(args,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-V6-relative-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':bind(binary),'command':args,'profileCount':12,'casesPerProfile':len(cases),'originalCasesPerProfile':52,'hostExactMatrixCasesPerProfile':72,'normalGuardCasesPerProfile':6,'expectedDraws':12*(78*4+6),'logicalPacketObjects':14,'floatLanes':48,'actualGPUExecuted':False,'actualGame':False,'thresholds':{'RGBByte':3.,'alphaByte':1.1},'limits':['V6 uploads its own canonicalized48-lane packet; native/V4/V5 retain identical raw finite case uniforms for comparison.','Invalid roles/axis/masks can canonicalize to zero for V6; output still must match native and the unchanged oracle.','Snapshot frame/context/entity data are synthetic trusted fixture values, not a Game producer.']};target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'buildReportSHA256':sha(target.read_bytes()),'artifact':report['artifact'],'draws':report['expectedDraws']}))
if __name__=='__main__':main()
