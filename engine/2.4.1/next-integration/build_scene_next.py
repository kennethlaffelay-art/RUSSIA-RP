"""Build isolated scene-next libraries only; never signs/replaces an APK."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,log):
    p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));log.parent.mkdir(parents=True,exist_ok=True);log.write_bytes(p.stdout+p.stderr)
    if p.returncode:raise ValueError('Isolated scene-next compilation failed; inspect '+str(log))
    return(p.stdout+p.stderr).decode('utf8',errors='replace')
def main():
    ndk=json.loads((ROOT/'toolchain/ndk.json').read_text());compiler=pathlib.Path(ndk['tools']['clang++.exe']);bin=compiler.parent
    files=[ROOT/'integration/scene_dispatch.cpp',ROOT/'materials/material_bridge.cpp',HERE/'material_link.cpp',ROOT/'materials/material_transform.cpp',
        ROOT/'lighting/multi-directional-next/multi_transform.cpp',ROOT/'lighting/lighting_transform.cpp',ROOT/'lighting/skin_transform.cpp',ROOT/'normal_math/normal_adapter.cpp',ROOT/'shadows/shadow_filter.cpp',ROOT/'shadows/shadow_v2.cpp']
    headers=[p for folder in('integration/legacy','materials','lighting','lighting/multi-directional-next','normal_math','shadows')for p in(ROOT/folder).glob('*.h')]
    inputs=files+headers+[ROOT/'integration/legacy/scene_shadow_bridge.cpp',ROOT/'integration/scene-exports.map',HERE/'prepare_wrapper.py',HERE/'wrapper-proof.json',pathlib.Path(__file__)]
    pins={p.relative_to(ROOT).as_posix():sha(p)for p in inputs};reports={}
    assert sha(ROOT/'materials/material_link.cpp')=='8810cae0e42c8c3fd238ed8923f7a484ee45605c8a13f846443365c7e0435af5'
    assert sha(ROOT/'lighting/multi-directional-next/multi_transform.cpp')=='7a30c34ebd96a7839d3f5a5d135ab38f21a7057decbe8d5e8426716effd475bd'
    expected={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('install','getStatsJSON','disable')}
    for abi,target,machine,ec in[('armeabi-v7a','armv7a-linux-androideabi26',40,1),('arm64-v8a','aarch64-linux-android26',183,2),('x86_64','x86_64-linux-android26',62,2)]:
        out=ROOT/'build/scene-next'/abi/'librrpshadows.so';out.parent.mkdir(parents=True,exist_ok=True)
        args=[compiler,'--target='+target,'--sysroot='+str(bin.parent/'sysroot'),'-std=c++17','-O2','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
            '-Wall','-Wextra','-Werror=return-type','-I'+str(ROOT/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
            '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(ROOT/'integration/scene-exports.map'),*files,'-lGLESv2','-lEGL','-llog','-ldl','-o',out]
        run(args,out.parent/'compile.txt');run([bin/'llvm-strip.exe','--strip-unneeded',out],out.parent/'strip.txt')
        raw=out.read_bytes();assert raw[:4]==b'\x7fELF'and raw[4]==ec and struct.unpack_from('<H',raw,18)[0]==machine
        sym=run([bin/'llvm-readelf.exe','--dyn-syms','--wide',out],out.parent/'symbols.txt')
        exports={line.split()[-1]for line in sym.splitlines()if' GLOBAL 'in line and' DEFAULT 'in line and' UND 'not in line};assert exports==expected
        dyn=run([bin/'llvm-readelf.exe','-d',out],out.parent/'dynamic.txt');needed=re.findall(r'Shared library: \[([^\]]+)\]',dyn)
        assert set(needed)<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
        ph=run([bin/'llvm-readelf.exe','-l','--wide',out],out.parent/'program-headers.txt');aligns=[line.split()[-1]for line in ph.splitlines()if line.strip().startswith('LOAD ')]
        assert aligns and all(int(a,16)>=16384 for a in aligns)
        reports[abi]={'file':out.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':sha(out),'elfMachine':machine,'jniExports':sorted(exports),'loadAlignment':aligns,'needed':needed}
        print(json.dumps({'abi':abi,**reports[abi]}),flush=True)
    assert pins=={p.relative_to(ROOT).as_posix():sha(p)for p in inputs},'Source changed during isolated build'
    report={'schema':'rrp-isolated-scene-next-build-v1','sourceSHA256':pins,'artifacts':reports,'productionSourcesOrAPKModified':False,'original2_4SceneBuildUntouched':True,
        'GameBridgeEnabled':False,'actualGLESOrPhoneTestedByBuild':False,'productionARMABIs':['armeabi-v7a','arm64-v8a'],'x86_64LabOnly':True}
    path=HERE/'scene-next-build-report.json';path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(path),'productionSourcesOrAPKModified':False}))
if __name__=='__main__':main()
