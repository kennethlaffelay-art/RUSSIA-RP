"""Build isolated246 ARM and laboratory scene libraries with pinned inputs."""
from pathlib import Path
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,log):
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 log.parent.mkdir(parents=True,exist_ok=True);log.write_bytes(p.stdout+p.stderr)
 if p.returncode:raise ValueError('Compilation/inspection failed: '+str(log))
 return(p.stdout+p.stderr).decode('utf8','replace')

def main():
 ndk=json.loads((R/'toolchain/ndk.json').read_text('utf8'));compiler=Path(ndk['tools']['clang++.exe']);bin=compiler.parent
 files=[R/n for n in ('integration/scene_dispatch.cpp','materials/material_bridge.cpp','materials/material_link.cpp','materials/material_transform.cpp',
  'lighting/multi-directional-next/multi_transform.cpp','lighting/skinned-multi/skinned_multi_transform.cpp',
  'lighting/gradient-next/gradient_transform.cpp',
  'lighting/matte-next/matte_transform.cpp',
  'lighting/prelit-next/prelit_transform.cpp','lighting/car-next/car_transform.cpp','lighting/secondary-next/secondary_specular.cpp',
  'lighting/lighting_transform.cpp','lighting/skin_transform.cpp','normal_math/normal_adapter.cpp','shadows/shadow_filter.cpp','shadows/shadow_v2.cpp')]
 files += [R/'sampler/sampler_core.cpp',R/'sampler-bridge/sampler_bridge.cpp']
 assert all(p.is_file()and not p.is_symlink()for p in files),'Required candidate source absent'
 headers=[p for folder in('integration/legacy','materials','lighting','lighting/multi-directional-next','lighting/skinned-multi','lighting/gradient-next','lighting/matte-next','lighting/prelit-next','lighting/car-next','lighting/secondary-next','normal_math','shadows','sampler','sampler-bridge')for p in(R/folder).glob('*.h')]
 inputs=files+headers+[R/'integration/legacy/scene_shadow_bridge.cpp',R/'integration/scene-exports.map',Path(__file__)]
 pins={p.relative_to(R).as_posix():sha(p)for p in inputs};artifacts={}
 expected={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('install','getStatsJSON','disable')}
 for abi,target,machine,ec in [('armeabi-v7a','armv7a-linux-androideabi26',40,1),('arm64-v8a','aarch64-linux-android26',183,2),('x86_64','x86_64-linux-android26',62,2)]:
  out=R/'build/scene'/abi/'librrpshadows.so';out.parent.mkdir(parents=True,exist_ok=True)
  args=[compiler,'--target='+target,'--sysroot='+str(bin.parent/'sysroot'),'-std=c++17','-O2','-fno-fast-math','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
   '-Wall','-Wextra','-Werror=return-type','-I'+str(R/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
   '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(R/'integration/scene-exports.map'),*files,'-lGLESv2','-lEGL','-llog','-ldl','-o',out]
  run(args,out.parent/'compile.txt');run([bin/'llvm-strip.exe','--strip-unneeded',out],out.parent/'strip.txt')
  raw=out.read_bytes();assert raw[:4]==b'\x7fELF'and raw[4]==ec and struct.unpack_from('<H',raw,18)[0]==machine
  sym=run([bin/'llvm-readelf.exe','--dyn-syms','--wide',out],out.parent/'symbols.txt')
  exports={line.split()[-1]for line in sym.splitlines()if' GLOBAL 'in line and' DEFAULT 'in line and' UND 'not in line};assert exports==expected
  dyn=run([bin/'llvm-readelf.exe','-d',out],out.parent/'dynamic.txt');needed=re.findall(r'Shared library: \[([^\]]+)\]',dyn)
  assert set(needed)<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
  ph=run([bin/'llvm-readelf.exe','-l','--wide',out],out.parent/'program-headers.txt');aligns=[line.split()[-1]for line in ph.splitlines()if line.strip().startswith('LOAD ')]
  assert aligns and all(int(a,16)>=16384 for a in aligns)
  artifacts[abi]={'file':out.relative_to(R).as_posix(),'bytes':len(raw),'sha256':sha(out),'elfMachine':machine,'jniExports':sorted(exports),'loadAlignment':aligns,'needed':needed}
  print(json.dumps({'abi':abi,**artifacts[abi]}),flush=True)
 assert pins=={p.relative_to(R).as_posix():sha(p)for p in inputs},'Source changed during build'
 report={'schema':'rrp-morning-scene-build-v1','sourceSHA256':pins,'artifacts':artifacts,'productionARMABIs':['armeabi-v7a','arm64-v8a'],'x86_64LabOnly':True,'GameBridgeEnabled':False,'nativeSamplerAdapterPresent':True,'matteFragmentLightingPresent':True,'selectorCPUFastPathPresent':True,'skinCombinedNormalCorrectionPresent':True,'actualGLESOrPhoneTestedByBuild':False}
 path=R/'build/scene-build-report.json';path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(path)}))
if __name__=='__main__':main()
