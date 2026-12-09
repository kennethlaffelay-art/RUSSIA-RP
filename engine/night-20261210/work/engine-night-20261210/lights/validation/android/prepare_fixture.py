"""Embed exact V4/V5/native sources and the independent float32-upload oracle."""
from pathlib import Path
import hashlib,importlib.util,json,subprocess
R=Path(__file__).resolve().parent;V=R.parent;L=V.parent;W=L.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def number(x):
 s=format(float(x),'.9g');return s+('f'if'.'in s or'e'in s else'.f')
def arr(x):return '{'+','.join(number(v)for v in x)+'}'
def mat(x):return '{'+','.join(arr(v)for v in x)+'}'
def main():
 helper=V/'test_v5_host.py';spec=importlib.util.spec_from_file_location('rrp_v5_independent_cpu_reference',helper);ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
 manifest=L/'spot-prototype-v5-manifest.json';assert sha(manifest.read_bytes())==ref.MANIFEST_SHA;m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes()),helper.relative_to(W).as_posix():sha(helper.read_bytes())}
 lines=['struct Source{const char*flags;int quality;bool fog,alphaModulate;const char*nativeVertex;const char*nativeFragment;const char*v4Vertex;const char*v4Fragment;const char*v5Vertex;const char*v5Fragment;};static const Source sources[]={']
 for row in m['profiles']:
  parts=[]
  for kind in('native','parentV4','candidate'):
   for stage in('vertex','fragment'):
    b=row[kind][stage];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];parts.append('R"RRPV5('+data.decode()+')RRPV5"')
  lines.append('{'+','.join([json.dumps(row['flags']),str(row['quality']),str(row['flags']!='0x2a').lower(),str(row['flags']=='0x42e').lower(),*parts])+'},')
 lines.append('};struct Case{const char*name;float tag,spotMask;float tr[3],points[3][3],axes[3][3],inner[3],outer[3],radii[3],rgb[3][3],alphaModulate;int textureAlpha;bool nativeExact,pointExact,originNarrow,translated;};static const Case cases[]={')
 cases=ref.cases()
 for i,c in enumerate(cases):
  tr,points,axes,inner,outer,radii,rgb,mask=ref.inputs(c);translated=bool(any(tr));name=c['name']+('-tx'+str(tr[0])if translated else'');origin=bool(c.get('narrow')and not translated and not c.get('nativeExact')and c['name']!='AlphaModulate-zero')
  lines.append('{'+','.join([json.dumps(name),number(c['tag']),number(mask),arr(tr),mat(points),mat(axes),arr(inner),arr(outer),arr(radii),mat(rgb),number(c.get('alphaModulate',.7)),str(c.get('textureAlpha',171)),str(c.get('nativeExact',False)).lower(),str(mask==0).lower(),str(origin).lower(),str(translated).lower()])+'},')
 lines.append('};static const float expected[][52][2][4]={')
 for row in m['profiles']:
  values=[]
  for c in cases:
   native,candidate,_=ref.oracle(c,row['quality'],row['flags']);values.append('{'+arr(native)+','+arr(candidate)+'}')
  lines.append('{'+','.join(values)+'},')
 lines.append('};');header=R/'v5_sources.h';assert not header.exists();header.write_bytes(('\n'.join(lines)+'\n').encode())
 old=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=old.read_bytes().decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "v5_sources.h"').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';cpp=R/'v5_fixture.cpp';assert not cpp.exists();cpp.write_bytes((prefix+body.read_text('utf8')).encode())
 for p in(Path(__file__).resolve(),header,cpp,body):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');binary=R/'v5-fixture-x86_64';assert not binary.exists();args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(cpp),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(binary)];p=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode()
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-V5-narrow-Android-fixture-build-v1','sourceBinding':pins,'oldUtilityPrefix':{'path':old.relative_to(W).as_posix(),'sha256':sha(old.read_bytes())},'artifact':{'path':binary.relative_to(W).as_posix(),'bytes':binary.stat().st_size,'sha256':sha(binary.read_bytes())},'command':args,'profileCount':12,'casesPerProfile':len(cases),'expectedDraws':12*len(cases)*3,'actualGPUExecuted':False,'actualGame':False,'thresholds':{'RGBByte':3.,'alphaByte':1.1}}
 target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'buildReportSHA256':sha(target.read_bytes()),'artifact':report['artifact']}))
if __name__=='__main__':main()
