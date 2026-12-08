"""Build source-owned renderer for both game ABIs and a separate x86_64 GL lab."""
import hashlib,json,pathlib,re,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(args,log):
    result=subprocess.run(list(map(str,args)),capture_output=True,text=True,encoding='utf8',errors='replace')
    log.parent.mkdir(parents=True,exist_ok=True);log.write_text(result.stdout+result.stderr,encoding='utf8')
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    return result.stdout+result.stderr
def main():
    ndk=json.loads((ROOT/'toolchain/ndk.json').read_text('utf8'))
    compiler=pathlib.Path(ndk['tools']['clang++.exe']);binary=compiler.parent
    source=ROOT/'native';build=ROOT/'build/native';build.mkdir(parents=True,exist_ok=True)
    code_files=lambda:[p for p in source.iterdir() if p.is_file() and (p.suffix in ('.h','.cpp','.glsl') or p.name=='CMakeLists.txt')]
    inputs={p.name:sha(p) for p in code_files()}
    targets={'armeabi-v7a':('armv7a-linux-androideabi26',40,1),
             'arm64-v8a':('aarch64-linux-android26',183,2),'x86_64':('x86_64-linux-android26',62,2)}
    reports={}
    expected={'Java_com_russiarp_render_NativeRenderer_'+n for n in ('processFrame','onContextCreated','requestShutdown','getStatsJSON')}
    boundary_exports={'RRP_Renderer_WorldBoundarySession_v1','RRP_Renderer_BeforeHUD_v1'}
    for abi,(target,machine,elfclass) in targets.items():
        dest=build/abi/'librrprender.so';dest.parent.mkdir(exist_ok=True)
        args=[compiler,'--target='+target,'--sysroot='+str(binary.parent/'sysroot'),'-std=c++17','-O3','-g0','-fPIC','-shared',
              '-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++','-Wall','-Wextra','-Werror=return-type',
              '-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
              '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrprender.so',source/'render_core.cpp',
              '-lGLESv2','-lEGL','-llog','-ldl','-o',dest]
        run(args,dest.parent/'compile.log')
        run([binary/'llvm-strip.exe','--strip-unneeded',dest],dest.parent/'strip.log')
        raw=dest.read_bytes();assert raw[:4]==b'\x7fELF' and raw[4]==elfclass and struct.unpack_from('<H',raw,18)[0]==machine
        dynamic=run([binary/'llvm-readelf.exe','-d',dest],dest.parent/'dynamic.txt')
        needed=re.findall(r'Shared library: \[([^\]]+)\]',dynamic)
        if not set(needed).issubset({'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}):raise ValueError('Unreviewed native runtime dependency '+str(needed))
        symbols=run([binary/'llvm-readelf.exe','--dyn-syms','--wide',dest],dest.parent/'symbols.txt')
        exports={line.split()[-1] for line in symbols.splitlines() if ' GLOBAL ' in line and ' DEFAULT ' in line and ' UND ' not in line}
        if exports!=expected|boundary_exports:raise ValueError('JNI/private C ABI export mismatch '+str(exports))
        program=run([binary/'llvm-readelf.exe','-l','--wide',dest],dest.parent/'program-headers.txt')
        loads=[line.split()[-1] for line in program.splitlines() if line.strip().startswith('LOAD ')]
        if not loads or any(int(a,16)<16384 for a in loads):raise ValueError('Native library lacks 16KiB load alignment')
        reports[abi]={'file':str(dest.relative_to(ROOT)),'bytes':dest.stat().st_size,'sha256':sha(dest),
                      'elfMachine':machine,'needed':needed,'jniExports':sorted(expected),'privateBoundaryExports':sorted(boundary_exports),'loadAlignment':loads}
        print(json.dumps({'abi':abi,**reports[abi]}),flush=True)
    if inputs!={p.name:sha(p) for p in code_files()}:raise ValueError('Renderer source changed during compilation; rebuild required')
    report={'ndkRevision':ndk['revision'],'sourceSHA256':inputs,'artifacts':reports,'productionABIs':['armeabi-v7a','arm64-v8a'],
            'x86_64LabOnly':True,'sharedGameRuntimeReplaced':False,'GLRuntimeTested':False}
    (ROOT/'build/native-build-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
if __name__=='__main__':main()
