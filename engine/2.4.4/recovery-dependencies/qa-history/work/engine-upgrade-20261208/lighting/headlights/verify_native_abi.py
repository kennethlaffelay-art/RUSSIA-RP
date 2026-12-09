"""Execute a test-only NDK C++ forwarder + exact native AddLight in Unicorn.
All game state/camera/records are synthetic mapped memory. No real process,
JNI, hook installation, emulator/phone connection, or external native loading.
"""
from pathlib import Path
import hashlib,json,math,struct,subprocess,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
sys.path.insert(0,str(WS/'work/scene-upgrade-20261206/native-research'))
sys.path.insert(0,str(WS/'work/render-upgrade-20261207/materials/toolchain'))
from audit_shadows import ELF,disassemble
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
ADD='_ZN12CPointLights8AddLightEh7CVectorS0_ffffhbP7CEntity'
END=0x3f00000;STACK=0x3800000;PROBE_BASE=0x2000000

def sha(b):return hashlib.sha256(b).hexdigest()
def fbits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
def close(a,b):return abs(a-b)<=max(2e-6,abs(b)*2e-6)

def load(u,data,base):
 e=ELF(data);bits=e.bits
 phoff=struct.unpack_from('<Q'if bits==64 else'<I',data,32 if bits==64 else 28)[0]
 phsize,phnum=struct.unpack_from('<HH',data,54 if bits==64 else 42)
 for n in range(phnum):
  p=phoff+n*phsize
  if bits==64:typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,p)
  else:typ,off,va,pa,fs,ms,flags,align=struct.unpack_from('<IIIIIIII',data,p)
  if typ==1:u.mem_write(base+va,data[off:off+fs])
 for section in e.sections:
  if section['type']not in(4,9):continue
  for p in range(section['offset'],section['offset']+section['size'],section['entsize']):
   off,info=struct.unpack_from('<QQ'if bits==64 else'<II',data,p);typ=info&((1<<(32 if bits==64 else 8))-1);idx=info>>(32 if bits==64 else 8)
   add=struct.unpack_from('<q',data,p+16)[0]if bits==64 else struct.unpack('<I',bytes(u.mem_read(base+off,4)))[0]
   if(bits==64 and typ==1027)or(bits==32 and typ==23):value=base+add
   elif(bits==64 and typ in(1025,1026,257))or(bits==32 and typ in(21,22,2)):
    symbol=e.symbols[idx];value=(base+symbol['address'])if symbol['section']else 0x3f01000
    if typ in(257,2):value+=add
   else:continue
   u.mem_write(base+off,struct.pack('<Q'if bits==64 else'<I',value))
 return e

def compile_probe(abi,target):
 out=ROOT/'build'/abi;out.mkdir(parents=True,exist_ok=True);lib=out/'libheadlight-abi-probe.so'
 args=[NDK/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-shared','-nostdlib','-fno-exceptions','-fno-rtti','-fno-stack-protector','-Wl,--no-undefined',ROOT/'abi_probe.cpp','-o',lib]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.log').write_bytes(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError('Compile failed '+str(out/'compile.log'))
 return lib

def run_abi(abi,target,game):
 lib=compile_probe(abi,target);probe=lib.read_bytes();bits=64 if abi=='arm64-v8a'else 32
 u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0,0x4000000);g=load(u,game,0);p=load(u,probe,PROBE_BASE)
 camera=g.by_name['TheCamera'];assert camera['size']>=64
 u.mem_write(camera['address'],bytes(64))
 original=g.by_name[ADD]['address'];pointer=PROBE_BASE+p.by_name['ProbeOriginal']['address']
 u.mem_write(pointer,struct.pack('<Q'if bits==64 else'<I',original))
 start=PROBE_BASE+p.by_name['ObserveAndForward']['address']
 if bits==32:
  u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
 cases=[];lightSize=56 if bits==64 else 48
 assert g.by_name['_ZN12CPointLights7aLightsE']['size']==lightSize*32
 for label,pos,before,accepted in [('near',(1.25,-2.5,3.75),0,True),('camera-faded',(0,0,30),0,True),('outside-camera-radius',(0,0,40),0,False),('last-slot',(1.25,-2.5,3.75),31,True),('capacity-full',(1.25,-2.5,3.75),32,False)]:
  floats=[*pos,0.,1.,0.,20.,.9,.7,.5];kind=1;fog=1;shadows=1;entity=0x12345678
  counter=g.by_name['_ZN12CPointLights9NumLightsE']['address'];array=g.by_name['_ZN12CPointLights7aLightsE']['address']
  u.mem_write(counter,struct.pack('<I',before));u.mem_write(array,bytes(lightSize*32))
  u.mem_write(PROBE_BASE+p.by_name['ProbeReturns']['address'],bytes(4))
  u.mem_write(STACK-1024,bytes(2048))
  if bits==64:
   u.reg_write(a64.UC_ARM64_REG_SP,STACK);u.reg_write(a64.UC_ARM64_REG_X30,END)
   for n,value in enumerate(floats[:8]):u.reg_write(getattr(a64,'UC_ARM64_REG_S'+str(n)),fbits(value))
   for n,value in enumerate((kind,fog,shadows,entity)):u.reg_write(getattr(a64,'UC_ARM64_REG_X'+str(n)),value)
   u.mem_write(STACK,struct.pack('<f',floats[8]));u.mem_write(STACK+8,struct.pack('<f',floats[9]))
  else:
   u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK);u.reg_write(a32.UC_ARM_REG_LR,END|1)
   u.reg_write(a32.UC_ARM_REG_R0,kind)
   for n,value in enumerate(pos,1):u.reg_write(getattr(a32,'UC_ARM_REG_R'+str(n)),fbits(value))
   args=struct.pack('<7fIII',*floats[3:],fog,shadows,entity);u.mem_write(STACK,args)
  try:u.emu_start(start,END,count=10000)
  except Exception as error:
   pc=u.reg_read(a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC)
   raise RuntimeError(f'{abi} {label}: {error}; PC={pc:#x}')from error
  captured=struct.unpack('<10f',bytes(u.mem_read(PROBE_BASE+p.by_name['ProbeFloats']['address'],40)))
  assert all(close(a,b)for a,b in zip(captured,floats)),(abi,label,'observer arguments',captured)
  assert bytes(u.mem_read(PROBE_BASE+p.by_name['ProbeKinds']['address'],3))==bytes((kind,fog,shadows))
  assert struct.unpack('<Q'if bits==64 else'<I',bytes(u.mem_read(PROBE_BASE+p.by_name['ProbeEntity']['address'],bits//8)))[0]==entity
  assert struct.unpack('<I',bytes(u.mem_read(PROBE_BASE+p.by_name['ProbeReturns']['address'],4)))[0]==1
  count=struct.unpack('<I',bytes(u.mem_read(counter,4)))[0];assert count==before+int(accepted),(abi,label,count)
  row={'case':label,'nativeAccepted':accepted,'countBefore':before,'countAfter':count,'typedForwardingPreserved':True}
  if accepted:
   record=bytes(u.mem_read(array+before*lightSize,lightSize));actual=struct.unpack_from('<10f',record)
   distance=math.sqrt(sum(v*v for v in pos));fade=1. if distance<35*.75 else 1.-(distance/35-.75)*4
   expected=[*floats[:7],*(c*fade for c in floats[7:])]
   assert all(close(a,b)for a,b in zip(actual,expected)),(abi,label,'native record',actual,expected)
   assert record[48 if bits==64 else 44:51 if bits==64 else 47]==bytes((kind,fog,shadows))
   assert struct.unpack_from('<Q'if bits==64 else'<I',record,40)[0]==entity
   row.update(nativeRecordPreserved=True,effectiveColor=list(actual[7:]),nativeCameraFade=fade)
  cases.append(row)
 return {'gameSHA256':sha(game),'probeSHA256':sha(probe),'probeSourceSHA256':sha((ROOT/'abi_probe.cpp').read_bytes()),'actualNativeFunction':g.by_name[ADD],
  'recordBytes':lightSize,'nativeCapacity':32,'cases':cases,'checks':len(cases),'passed':True}

def main():
 apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk';assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
 report={'schema':'rrp-headlight-actual-native-abi-probe-v1','nativeCodeLoadedOnHost':False,'hooksInstalled':False,'actualAndroidGameExecuted':False,'syntheticStateOnly':True,'abis':{}}
 with zipfile.ZipFile(apk)as z:
  for abi,target in [('arm64-v8a','aarch64-linux-android26'),('armeabi-v7a','armv7a-linux-androideabi26')]:
   report['abis'][abi]=run_abi(abi,target,z.read('lib/'+abi+'/libGame.so'))
 report['passed']=True
 (ROOT/'actual-native-abi-verification.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))

if __name__=='__main__':main()
