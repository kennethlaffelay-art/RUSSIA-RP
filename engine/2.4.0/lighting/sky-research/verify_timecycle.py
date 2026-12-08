"""Actual CColourSet constructor verifies exported byte-table to sky/sun fields."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
spec=importlib.util.spec_from_file_location('rrp_timecycle_vm',ROOT.parent/'headlights/verify_native_abi.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
END=0x3f00000;STACK=0x3800000;OUT=0x3000000
FIELDS=[('m_nSkyTopRed',0x24),('m_nSkyTopGreen',0x26),('m_nSkyTopBlue',0x28),
        ('m_nSkyBottomRed',0x2a),('m_nSkyBottomGreen',0x2c),('m_nSkyBottomBlue',0x2e),
        ('m_nSunCoreRed',0x30),('m_nSunCoreGreen',0x32),('m_nSunCoreBlue',0x34),
        ('m_nSunCoronaRed',0x36),('m_nSunCoronaGreen',0x38),('m_nSunCoronaBlue',0x3a)]
CTOR='_ZN10CColourSetC1Eii'

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
    assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
    report={'schema':'rrp-native-timecycle-colour-fields-v1','baseAPK_SHA256':sha(apk.read_bytes()),'hooksInstalled':0,'actualAndroidGameExecuted':False,'syntheticTablesOnly':True,'abis':{}}
    with zipfile.ZipFile(apk)as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');bits=64 if abi=='arm64-v8a'else 32
            u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
            u.mem_map(0,0x4000000);g=base.load(u,data,0)
            if bits==32:
                u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
            source={};symbol_fields=[]
            for n,(name,offset)in enumerate(FIELDS):
                sym='_ZN10CTimeCycle'+str(len(name))+name+'E';s=g.by_name[sym];assert s['size']==184
                raw=bytes((17+n*13+i*3)%256 for i in range(184));u.mem_write(s['address'],raw);source[sym]=raw
                symbol_fields.append({'symbol':sym,'address':hex(s['address']),'arrayBytes':184,'fieldOffset':hex(offset),'fieldType':'uint16','sourceType':'uint8'})
            cases=[]
            for hour,weather in ((0,0),(0,22),(1,2),(4,7),(7,0),(7,22)):
                u.mem_write(OUT,bytes([0xa5])*256)
                if bits==64:
                    u.reg_write(a64.UC_ARM64_REG_SP,STACK);u.reg_write(a64.UC_ARM64_REG_X30,END)
                    for reg,value in ((a64.UC_ARM64_REG_X0,OUT),(a64.UC_ARM64_REG_X1,hour),(a64.UC_ARM64_REG_X2,weather)):u.reg_write(reg,value)
                else:
                    u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK);u.reg_write(a32.UC_ARM_REG_LR,END|1)
                    for reg,value in ((a32.UC_ARM_REG_R0,OUT),(a32.UC_ARM_REG_R1,hour),(a32.UC_ARM_REG_R2,weather)):u.reg_write(reg,value)
                u.emu_start(g.by_name[CTOR]['address'],END,count=20000)
                result=bytes(u.mem_read(OUT,256));values=[]
                for row in symbol_fields:
                    expected=source[row['symbol']][hour*23+weather];actual=struct.unpack_from('<H',result,int(row['fieldOffset'],16))[0]
                    assert actual==expected,(abi,hour,weather,row,actual,expected);values.append(actual)
                    assert bytes(u.mem_read(int(row['address'],16),184))==source[row['symbol']]
                assert result[220:]==bytes([0xa5])*36
                cases.append({'hourIndex':hour,'weatherIndex':weather,'flatTableIndex':hour*23+weather,'fieldValues':values,'sourceTablesUnchanged':True,'after220ByteObjectCanaryPreserved':True,'passed':True})
            report['abis'][abi]={'passed':True,'gameSHA256':sha(data),'constructor':g.by_name[CTOR],
                'exportedCurrentColourObject':g.by_name['_ZN10CTimeCycle16m_CurrentColoursE'],
                'fields':symbol_fields,'cases':cases,'flatIndexFormula':'23 * hourIndex + weatherIndex; verified at first/last and interior elements'}
    report['passed']=True
    (ROOT/'timecycle-field-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':True,'actualNativeABIs':2,'casesPerABI':6,'fieldsPerCase':12,'fieldComparisons':144}))
if __name__=='__main__':main()
