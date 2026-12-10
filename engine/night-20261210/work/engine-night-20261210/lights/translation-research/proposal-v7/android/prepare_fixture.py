"""Build-only exact121case V7 shader fixture; execution owned by root."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,subprocess,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;P=R.parent;W=R.parents[5]
def sha(b):return hashlib.sha256(b).hexdigest()
def num(x):
 s=format(float(x),'.9g');return s+('f'if'.'in s or'e'in s else'.f')
def arr(x):return '{'+','.join(num(v)for v in x)+'}'
def mat(x):return '{'+','.join(arr(v)for v in x)+'}'
def main():
 helper=P/'test_host.py';spec=importlib.util.spec_from_file_location('rrp_v7_exact_cpu',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);manifest=P/'relative-light-v7-manifest-v2.json';assert sha(manifest.read_bytes())=='0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa';m=json.loads(manifest.read_bytes());old=P/'relative-light-v7-manifest.json';assert sha(old.read_bytes())==t.MANIFEST_SHA and json.loads(old.read_bytes())['profiles']==m['profiles'];casefile=P/'test-case-inputs.json';cases=json.loads(casefile.read_bytes());assert cases==t.cases()and len(cases)==121;pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(helper,manifest,old,casefile,Path(__file__),t.HELPER)}
 lines=['struct Source{const char*flags;int quality;bool alphaModulate;const char*nativeVertex;const char*nativeFragment;const char*v6Vertex;const char*v6Fragment;const char*v7Vertex;const char*v7Fragment;};static const Source sources[]={']
 for row in m['profiles']:
  parts=[]
  for kind in('native','parentV6','candidate'):
   for stage in('vertex','fragment'):
    entry=row[kind][stage];p=W/entry['path'];data=p.read_bytes();assert sha(data)==entry['sha256']and len(data)==entry['bytes'];pins[entry['path']]=entry['sha256'];parts.append('R"RRPV7('+data.decode()+')RRPV7"')
  lines.append('{'+','.join([json.dumps(row['flags']),str(row['quality']),str(row['flags']=='0x42e').lower(),*parts])+'},')
 lines.append('};struct Case{const char*name;const char*group;float tag,spotMask;float tr[3],camera[3],objectRelative[3],points[3][3],axes[3][3],inner[3],outer[3],radii[3],rgb[3][3],alphaModulate;int textureAlpha;bool nativeExact,smallPoint;float positions[3][3],linear[3][3],projectionScale[3];};static const Case cases[]={')
 for c in cases:
  tr,points,axes,inner,outer,radii,rgb,mask,pos,linear,camera,objrel,*_=t.six.data(c);lines.append('{'+','.join([json.dumps(c['name']),json.dumps(c['group']),num(c['tag']),num(mask),arr(tr),arr(camera),arr(objrel),mat(points),mat(axes),arr(inner),arr(outer),arr(radii),mat(rgb),num(c.get('alphaModulate',.7)),str(c.get('textureAlpha',171)),str(c.get('nativeExact',False)).lower(),str(c['group']=='small-point-only').lower(),mat(pos),mat(linear),arr(c.get('projectionScale',[1,1,1]))])+'},')
 lines.append('};static const float expected[][121][2][4]={')
 for row in m['profiles']:
  values=[]
  for c in cases:
   native,v7,_=t.oracle(c,row['quality'],row['flags']);values.append('{'+arr(native)+','+arr(v7)+'}')
  lines.append('{'+','.join(values)+'},')
 lines.append('};');header=R/'v7_sources.h';header.write_bytes(('\n'.join(lines)+'\n').encode());prefixPath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=prefixPath.read_text().split('struct Case{')[0].replace('#include "point_sources.h"','#include "v7_sources.h"').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';cpp=R/'v7_fixture.cpp';cpp.write_bytes((prefix+body.read_text()).encode())
 for p in(prefixPath,header,body,cpp):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'v7-fixture-x86_64';args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-ffp-contract=off','-static-libstdc++','-Wall','-Wextra','-Werror',str(cpp),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];p=subprocess.run(args,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode();assert 0<binary.stat().st_size<16*1024**2;assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-v7-all-relative-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':{'path':binary.relative_to(W).as_posix(),'bytes':binary.stat().st_size,'sha256':sha(binary.read_bytes())},'command':args,'profileCount':12,'casesPerProfile':121,'expectedDraws':4356,'RGBToleranceByte':3.,'alphaOracleToleranceByte':1.1,'actualGPUExecuted':False,'actualGame':False,'limits':['Source/build-only handoff. No ADB from fixture author; root owns execution and before/after guards.','Direct finite raw shader uniforms with CPUdouble(f32translation)-double(f32camera), not a new V7 native consumer or source policy.','V6 point discrepancies against the new all-relative contract are retained; old V6 bytepoint identity is intentionally not required.']};target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'buildReceiptSHA256':sha(target.read_bytes()),'artifact':report['artifact'],'sourcePins':len(pins)}))
if __name__=='__main__':main()
