"""Compile combined scene module; this does not enable unreviewed features in an APK."""
import hashlib,json,pathlib,re,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,log):
 p=subprocess.run(list(map(str,args)),capture_output=True,text=True,encoding='utf8',errors='replace');log.parent.mkdir(parents=True,exist_ok=True);log.write_text(p.stdout+p.stderr)
 if p.returncode:raise ValueError('Native scene compilation failed; inspect '+str(log))
 return p.stdout+p.stderr
def main():
 ndk=json.loads((ROOT/'toolchain/ndk.json').read_text('utf8'));compiler=pathlib.Path(ndk['tools']['clang++.exe']);bin=compiler.parent
 files=[ROOT/'integration/scene_dispatch.cpp',ROOT/'materials/material_bridge.cpp',ROOT/'materials/material_link.cpp',ROOT/'materials/material_transform.cpp',ROOT/'lighting/lighting_transform.cpp',ROOT/'lighting/skin_transform.cpp',ROOT/'normal_math/normal_adapter.cpp',ROOT/'shadows/shadow_filter.cpp',ROOT/'shadows/shadow_v2.cpp']
 inputs=files+[ROOT/'integration/legacy/scene_shadow_bridge.cpp']+[p for folder in ('integration/legacy','materials','lighting','normal_math','shadows') for p in (ROOT/folder).glob('*.h')]+[ROOT/'integration/scene-exports.map']
 source={p.relative_to(ROOT).as_posix():sha(p) for p in inputs};reports={}
 expected={'Java_com_russiarp_scene_ShadowBridge_'+n for n in ('install','getStatsJSON','disable')}
 for abi,target,machine,ec in [('armeabi-v7a','armv7a-linux-androideabi26',40,1),('arm64-v8a','aarch64-linux-android26',183,2),('x86_64','x86_64-linux-android26',62,2)]:
  out=ROOT/'build/scene'/abi/'librrpshadows.so';out.parent.mkdir(parents=True,exist_ok=True)
  args=[compiler,'--target='+target,'--sysroot='+str(bin.parent/'sysroot'),'-std=c++17','-O2','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++','-Wall','-Wextra','-Werror=return-type','-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined','-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(ROOT/'integration/scene-exports.map'),*files,'-lGLESv2','-lEGL','-llog','-ldl','-o',out]
  run(args,out.parent/'compile.log');run([bin/'llvm-strip.exe','--strip-unneeded',out],out.parent/'strip.log')
  raw=out.read_bytes()
  if raw[:4]!=b'\x7fELF' or raw[4]!=ec or struct.unpack_from('<H',raw,18)[0]!=machine:raise ValueError('Wrong scene ABI')
  syms=run([bin/'llvm-readelf.exe','--dyn-syms','--wide',out],out.parent/'symbols.txt')
  exports={line.split()[-1] for line in syms.splitlines() if ' GLOBAL ' in line and ' DEFAULT ' in line and ' UND ' not in line}
  if exports!=expected:raise ValueError('Scene JNI/export mismatch')
  dynamic=run([bin/'llvm-readelf.exe','-d',out],out.parent/'dynamic.txt');needed=re.findall(r'Shared library: \[([^\]]+)\]',dynamic)
  if not set(needed)<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}:raise ValueError('Unexpected scene runtime dependency')
  ph=run([bin/'llvm-readelf.exe','-l','--wide',out],out.parent/'program-headers.txt');aligns=[line.split()[-1] for line in ph.splitlines() if line.strip().startswith('LOAD ')]
  if not aligns or any(int(a,16)<16384 for a in aligns):raise ValueError('Scene alignment contract')
  reports[abi]={'file':out.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha(out),'elfMachine':machine,'jniExports':sorted(exports),'loadAlignment':aligns,'needed':needed};print(json.dumps({'abi':abi,**reports[abi]}),flush=True)
 if source!={p.relative_to(ROOT).as_posix():sha(p) for p in inputs}:raise ValueError('Scene sources changed during build')
 report={'schema':'rrp-render240-scene-native-build-v1','sourceSHA256':source,'artifacts':reports,'productionABIs':['armeabi-v7a','arm64-v8a'],'x86_64LabOnly':True,'physicalARMGameVerified':False}
 (ROOT/'build/scene-build-report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
