"""NDK typed ABI caller invokes exact mobile sky helper in synthetic Unicorn state."""
from pathlib import Path
import hashlib,importlib.util,json,struct,subprocess,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_sky_abi_base',ROOT.parent/'headlights/verify_native_abi.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
FUNC='_ZN7CClouds15SetUpOneSkyPolyE7CVectorS0_S0_S0_hhhhhh'
END=0x3f00000;STACK=0x3800000;PROBE_BASE=0x2000000

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
    assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
    report={'schema':'rrp-native-sky-helper-abi-v1','baseAPK_SHA256':sha(apk.read_bytes()),'actualAndroidGameExecuted':False,'nativeCodeLoadedOnHost':False,'syntheticStateOnly':True,'hooksInstalled':0,'abis':{}}
    with zipfile.ZipFile(apk)as z:
        for abi,target in [('arm64-v8a','aarch64-linux-android26'),('armeabi-v7a','armv7a-linux-androideabi26')]:
            out=ROOT/'build'/abi;out.mkdir(parents=True,exist_ok=True);lib=out/'libsky-abi-probe.so'
            args=[base.NDK/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared','-nostdlib','-fno-exceptions','-fno-rtti','-fno-stack-protector','-Wl,--no-undefined',ROOT/'sky_abi_probe.cpp','-o',lib]
            build=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.log').write_bytes(build.stdout+build.stderr);assert build.returncode==0
            data=z.read('lib/'+abi+'/libGame.so');probe=lib.read_bytes();bits=64 if abi=='arm64-v8a'else 32
            u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
            u.mem_map(0,0x4000000);g=base.load(u,data,0);p=base.load(u,probe,PROBE_BASE)
            pointer=PROBE_BASE+p.by_name['ProbeSkyOriginal']['address'];u.mem_write(pointer,struct.pack('<Q'if bits==64 else'<I',g.by_name[FUNC]['address']))
            if bits==32:
                u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
            verts=g.by_name['TempVertexBuffer'];indices=g.by_name['TempBufferRenderIndexList'];vc=g.by_name['TempBufferVerticesStored'];ic=g.by_name['TempBufferIndicesStored']
            assert verts['size']==131072 and indices['size']==8192
            positions=[1.25,-2.5,3.75,4.125,5.25,-6.5,-7.75,8.,9.5,10.,-11.25,12.5]
            cases=[]
            for label,vstart,istart,colors in [('start',0,0,[11,22,33,44,55,66]),('nonzero-offset',7,11,[0,255,1,254,127,128]),('boundary-colors',100,200,[255,255,255,0,0,0])]:
                u.mem_write(verts['address'],bytes([0xa5])*verts['size']);u.mem_write(indices['address'],bytes([0x5a])*indices['size'])
                u.mem_write(vc['address'],struct.pack('<I',vstart));u.mem_write(ic['address'],struct.pack('<I',istart))
                u.mem_write(PROBE_BASE+p.by_name['ProbeVertices']['address'],struct.pack('<12f',*positions));u.mem_write(PROBE_BASE+p.by_name['ProbeColors']['address'],bytes(colors));u.mem_write(PROBE_BASE+p.by_name['ProbeReturned']['address'],bytes(4))
                if bits==64:u.reg_write(a64.UC_ARM64_REG_SP,STACK);u.reg_write(a64.UC_ARM64_REG_X30,END)
                else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK);u.reg_write(a32.UC_ARM_REG_LR,END|1)
                u.emu_start(PROBE_BASE+p.by_name['RunSkyProbe']['address'],END,count=10000)
                assert struct.unpack('<I',bytes(u.mem_read(PROBE_BASE+p.by_name['ProbeReturned']['address'],4)))[0]==1
                assert struct.unpack('<I',bytes(u.mem_read(vc['address'],4)))[0]==vstart+4
                assert struct.unpack('<I',bytes(u.mem_read(ic['address'],4)))[0]==istart+6
                raw=bytes(u.mem_read(verts['address']+vstart*36,144))
                for n in range(4):
                    assert struct.unpack_from('<3f',raw,n*36)==tuple(positions[n*3:n*3+3])
                    assert raw[n*36+12:n*36+24]==bytes([0xa5])*12
                    assert raw[n*36+24:n*36+28]==bytes(colors[:3]if n<2 else colors[3:])+b'\xff'
                    assert raw[n*36+28:n*36+36]==bytes(8)
                expected=[vstart+n for n in (0,2,1,1,2,3)]
                assert list(struct.unpack('<6H',bytes(u.mem_read(indices['address']+istart*2,12))))==expected
                assert bytes(u.mem_read(verts['address']+(vstart+4)*36,36))==bytes([0xa5])*36
                assert bytes(u.mem_read(indices['address']+(istart+6)*2,2))==bytes([0x5a])*2
                cases.append({'name':label,'passed':True,'initialVertexCount':vstart,'initialIndexCount':istart,'firstPairRGBA':colors[:3]+[255],'secondPairRGBA':colors[3:]+[255],'positionsPreserved':True,'untouchedNormalBytes':True,'zeroUVs':True,'indices':expected,'followingCanariesPreserved':True})
            report['abis'][abi]={'passed':True,'cases':cases,'nativeFunction':g.by_name[FUNC],'gameSHA256':sha(data),'probeSHA256':sha(probe),'probeSourceSHA256':sha((ROOT/'sky_abi_probe.cpp').read_bytes()),'bufferSymbols':{s['name']:s for s in (verts,indices,vc,ic)},'vertexBytes':36,'colorOffset':24,'alpha':255,'newVertexCount':4,'newIndexCount':6}
    report['passed']=True
    (ROOT/'sky-abi-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':True,'actualNativeABIs':2,'syntheticCases':6,'productionModified':False}))
if __name__=='__main__':main()
