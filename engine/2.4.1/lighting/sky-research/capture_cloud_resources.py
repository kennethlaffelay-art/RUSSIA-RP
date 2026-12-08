"""Capture exact Cloud::Init texture string arguments, substituting all callees."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
s=importlib.util.spec_from_file_location('rrp_cloud_resource_vm',ROOT.parent/'headlights/verify_native_abi.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    proof=json.loads((ROOT/'native-sky-proof.json').read_text());result={'schema':'rrp-native-cloud-texture-arguments-v1','hooksInstalled':0,'actualCloudInitializationPerformed':False,'allCalledFunctionsSubstituted':True,'abis':{}}
    with zipfile.ZipFile(WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk')as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');bits=64 if abi=='arm64-v8a'else 32
            u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);e=base.load(u,data,0)
            if bits==32:
                u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
            function=proof['abis'][abi]['functions']['_ZN7CClouds4InitEv'];calls={int(c['pc'],16):c for c in function['calls']};instructions={int(i['address'],16):i for i in function['disassembly']};ordered=sorted(instructions)
            rows=[];allcalls=[]
            def readstr(ptr):
                if not ptr:return None
                raw=bytes(u.mem_read(ptr,128));zero=raw.find(b'\0');assert 0<=zero<128;return raw[:zero].decode('ascii')
            def hook(uc,pc,size,user):
                if pc not in calls:return
                row=calls[pc];symbol=row['symbol'];allcalls.append(symbol)
                r0=a64.UC_ARM64_REG_X0 if bits==64 else a32.UC_ARM_REG_R0
                r1=a64.UC_ARM64_REG_X1 if bits==64 else a32.UC_ARM_REG_R1
                pcReg=a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC
                if symbol=='_Z13RwTextureReadPKcS0_':
                    rows.append({'callPC':hex(pc),'texture':readstr(uc.reg_read(r0)),'mask':readstr(uc.reg_read(r1))})
                    uc.reg_write(r0,0x3000000+len(rows)*0x100)
                else:
                    assert any(t in symbol for t in ('CTxdStore','CClouds')),symbol
                    uc.reg_write(r0,0)
                nextpc=ordered[ordered.index(pc)+1];uc.reg_write(pcReg,nextpc|(1 if bits==32 else 0))
            u.hook_add(UC_HOOK_CODE,hook)
            if bits==64:u.reg_write(a64.UC_ARM64_REG_SP,0x3800000);u.reg_write(a64.UC_ARM64_REG_X30,0x3f00000)
            else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,0x3800000);u.reg_write(a32.UC_ARM_REG_LR,0x3f00001)
            try:u.emu_start(e.by_name['_ZN7CClouds4InitEv']['address'],0x3f00000,count=10000)
            except Exception as error:raise RuntimeError(f'{abi} PC={u.reg_read(a64.UC_ARM64_REG_PC if bits==64 else a32.UC_ARM_REG_PC):#x}: {error}')from error
            assert len(rows)==4
            result['abis'][abi]={'gameSHA256':sha(data),'textureReads':rows,'substitutedCalls':allcalls,'scope':'Exact native argument-building instructions only; TXD lookup/loading and cloud initializers are controlled substitutes, not executed.'}
    assert [(r['texture'],r['mask'])for r in result['abis']['arm64-v8a']['textureReads']]==[(r['texture'],r['mask'])for r in result['abis']['armeabi-v7a']['textureReads']]
    (ROOT/'cloud-resource-proof.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({a:r['textureReads']for a,r in result['abis'].items()}))
if __name__=='__main__':main()
