"""Rebuild the other production ABI from the same authenticated recovered inputs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
OUT=Path(__file__).resolve().parent
R=OUT.parents[1];W=R.parents[1]
EXPECTED='0cd592661468b0830176f404b3b37b00dc7fdae4d7a08f323db0977d25bd48fc'
FILES=('integration/scene_dispatch.cpp','materials/material_bridge.cpp','materials/material_link.cpp',
 'materials/material_transform.cpp','lighting/multi-directional-next/multi_transform.cpp',
 'lighting/skinned-multi/skinned_multi_transform.cpp','lighting/gradient-next/gradient_transform.cpp',
 'lighting/lighting_transform.cpp','lighting/skin_transform.cpp','normal_math/normal_adapter.cpp',
 'shadows/shadow_filter.cpp','shadows/shadow_v2.cpp','sampler/sampler_core.cpp','sampler-bridge/sampler_bridge.cpp')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def run(args,log):
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 log.write_bytes(p.stdout+p.stderr);assert p.returncode==0,(log.name,p.returncode)
 return (p.stdout+p.stderr).decode('utf8','replace')
def main():
 proof=OUT/'rebuild-proof.json';prior=json.loads(proof.read_text('utf8'))
 source=OUT/'recovered-inputs';build=json.loads((source/'build/scene-build-report.json').read_text('utf8')) if (source/'build/scene-build-report.json').exists() else json.loads((R/'build/scene-build-report.json').read_text('utf8'))
 pins=build['sourceSHA256'];assert len(pins)==43
 for n,pin in pins.items():assert sha(source/n)==pin,n
 dest=OUT/'arm32';dest.mkdir(exist_ok=False);target=dest/'librrpshadows.so'
 ndk=json.loads((R/'toolchain/ndk.json').read_text('utf8'));compiler=Path(ndk['tools']['clang++.exe']);bin=compiler.parent
 args=[compiler,'--target=armv7a-linux-androideabi26','--sysroot='+str(bin.parent/'sysroot'),'-std=c++17','-O2','-fno-fast-math','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
 '-Wall','-Wextra','-Werror=return-type','-I'+str(source/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
 '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(source/'integration/scene-exports.map'),
 *[source/n for n in FILES],'-lGLESv2','-lEGL','-llog','-ldl','-o',target,'-H']
 trace=run(args,dest/'compile-headers.txt');run([bin/'llvm-strip.exe','--strip-unneeded',target],dest/'strip.txt')
 assert target.stat().st_size==806140 and sha(target)==EXPECTED
 headers=[];outside=[]
 for line in trace.splitlines():
  match=re.match(r'^\.+ (.+)$',line)
  if not match:continue
  p=Path(match.group(1).strip()).resolve()
  if not p.exists():continue
  if p.is_relative_to(source.resolve()):
   n=p.relative_to(source.resolve()).as_posix();assert n in pins;headers.append(n)
  elif not p.is_relative_to(compiler.parents[3].resolve()):outside.append(str(p))
 assert not outside,outside
 for n,pin in pins.items():assert sha(source/n)==pin,n
 report={'schema':'rrp-243-arm32-archive-rebuild-proof-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
 'priorARM64ProofSHA256':sha(proof),'buildReportSHA256':sha(R/'build/scene-build-report.json'),'sourceInputCount':43,'sourcePins':pins,
 'authenticatedRecoveredInputsReused':True,'compiledABI':'armeabi-v7a','outputSHA256':sha(target),'outputBytes':target.stat().st_size,
 'packagedLibraryByteIdentical':True,'projectHeaders':sorted(set(headers)),'outsideProjectHeaderDependencies':outside,
 'compilerArguments':list(map(str,args)),'compileTraceSHA256':sha(dest/'compile-headers.txt'),'scriptSHA256':sha(__file__),
 'limits':['Native ARM32 rebuild only; ARM64 has its separate prior proof.','No Android installation, Game, phone, GPU or FPS validation.'],
 'existingBuildOutputsChanged':False,'AVDStarted':False}
 (dest/'rebuild-proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'status':'passed','ABI':'armeabi-v7a','sha256':EXPECTED,'reportSHA256':sha(dest/'rebuild-proof.json')}),flush=True)
if __name__=='__main__':main()
