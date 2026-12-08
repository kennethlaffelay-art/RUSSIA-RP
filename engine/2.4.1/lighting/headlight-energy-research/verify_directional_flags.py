"""Exact existing EmuLight classification and shader flags, synthetic lights only."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
s=importlib.util.spec_from_file_location('rrp_energy_flags_vm',ROOT.parent/'headlights/verify_native_abi.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
END=0x3f00000;STACK=0x3800000
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    report={'schema':'rrp-native-existing-directional-flag-classification-v1','productionModified':False,'hooksInstalled':0,'actualWorldLightsToEmuStateSnapshotExecuted':False,'qualitySettingControlled':True,'ABIs':{}}
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as z:
        for abi in('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');is64=abi=='arm64-v8a';u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if is64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);e=base.load(u,data,0)
            if not is64:u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
            r0=a64.UC_ARM64_REG_X0 if is64 else a32.UC_ARM_REG_R0;r1=a64.UC_ARM64_REG_X1 if is64 else a32.UC_ARM_REG_R1
            lr=a64.UC_ARM64_REG_X30 if is64 else a32.UC_ARM_REG_LR;pcReg=a64.UC_ARM64_REG_PC if is64 else a32.UC_ARM_REG_PC
            quality=0
            def hook(uc,pc,size,user):
                if pc==(e.by_name['_Z22GetMobileEffectSettingv']['address']&~1):uc.reg_write(r0,quality);uc.reg_write(pcReg,uc.reg_read(lr))
            u.hook_add(UC_HOOK_CODE,hook)
            def call(name,a=0,b=0):
                if is64:u.reg_write(a64.UC_ARM64_REG_SP,STACK)
                else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK)
                u.reg_write(r0,a);u.reg_write(r1,b);u.reg_write(lr,END|(0 if is64 else 1));u.emu_start(e.by_name[name]['address'],END,count=20000);assert u.reg_read(pcReg)==END;return u.reg_read(r0)
            lights=[call('_Z8GetLightj',n)for n in range(8)];assert all(lights[n+1]-lights[n]==108 for n in range(7))
            rows=[]
            for count in range(5):
                for quality in(0,1,3):
                    for n,p in enumerate(lights):u.mem_write(p,bytes(108));u.mem_write(p,bytes([int(n<count)]))
                    u.mem_write(e.by_name['curShaderStateFlags']['address'],struct.pack('<I',0x62));call('_ZN9EmuShader23ReevaluateLightingFlagsEb',1)
                    flags=struct.unpack('<I',bytes(u.mem_read(e.by_name['curShaderStateFlags']['address'],4)))[0]
                    selected=min(count,3 if quality>=1 else 2);expected=(0x2000 if selected>=1 else 0)|(0x4000 if selected>=2 else 0)|(0x8000 if selected>=3 else 0)
                    assert flags&0xe000==expected,(abi,count,quality,hex(flags),hex(expected))
                    selected_ptrs=[call('_Z14GetLightByType12EmuLightTypej',0,n)for n in range(selected)];assert selected_ptrs==lights[:selected]
                    rows.append({'activeSyntheticDirectionalLights':count,'controlledMobileSetting':quality,'finalFlags':hex(flags),'directionalMask':hex(expected),'selectedDirectionalCount':selected,'selectedPointersMatchNativeTypeIndex':True,'passed':True})
            report['ABIs'][abi]={'GameSHA256':sha(data),'cases':rows,'passed':True,'actualNativeHelpers':['GetLight','SetLightToTypeIndex','GetLightByType','EmuShader::ReevaluateLightingFlags'],'controlledStub':'GetMobileEffectSetting returns0/1/3'}
            print(json.dumps({'abi':abi,'cases':len(rows),'passed':True}))
    report['passed']=True
    (ROOT/'directional-flags-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
