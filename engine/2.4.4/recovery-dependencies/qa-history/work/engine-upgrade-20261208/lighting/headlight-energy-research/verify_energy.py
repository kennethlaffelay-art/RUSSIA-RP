"""Exact Generate/AddExtra/Remove energy instructions with synthetic RW objects.
Only RpLightSetColor, RwMatrixUpdate and RwFrameUpdateObjects are stubs.
No world, LOS, allocator, shader/uniform, GL or actual Game scene is executed.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
s=importlib.util.spec_from_file_location('rrp_light_energy_vm',ROOT.parent/'headlights/verify_native_abi.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
GEN='_ZN12CPointLights29GenerateLightsAffectingObjectEPK7CVectorPfP7CEntity';REMOVE='_ZN12CPointLights27RemoveLightsAffectingObjectEv'
END=0x3f00000;STACK=0x3800000;POINT=0x3000000;OUT=0x3001000;ENTITY=0x12345678
def sha(b):return hashlib.sha256(b).hexdigest()
def near(a,b):return abs(a-b)<max(3e-6,abs(b)*3e-6)
def light(distance=10,kind=0,direction=(0,-1,0),owner=0,rgb=(.9,.6,.3)):
    return {'position':[0,distance,0],'radius':20.,'kind':kind,'direction':list(direction),'owner':owner,'rgb':list(rgb)}
CASES=[('zero',[]),('point-quarter',[light(5)]),('point-half',[light(10)]),('point-threequarters',[light(15)]),
       ('at-radius',[light(20)]),('outside-radius',[light(21)]),('at-origin',[light(0)]),
       ('beam-center',[light(kind=1)]),('beam-cone-boundary',[light(kind=1,direction=(math.sqrt(.75),-.5,0))]),
       ('beam-away',[light(kind=1,direction=(0,1,0))]),('beam-owner-bypass',[light(kind=1,direction=(0,1,0),owner=ENTITY)]),
       ('antilight',[light(kind=2)]),('fog-only3',[light(kind=3)]),('fog-only4',[light(kind=4)]),('smog5',[light(kind=5)]),
       ('outside-capacity2',[light(rgb=(.2,.1,.1)),light(rgb=(.4,.2,.1)),light(rgb=(.9,.6,.3))]),
       ('inside-capacity3',[light(rgb=(.2,.1,.1)),light(rgb=(.4,.2,.1)),light(rgb=(.9,.6,.3))]),
       ('two-antilights',[light(5,kind=2),light(10,kind=2)]),('null-total-pointer',[light(kind=1)])]
def oracle(lights,area):
    total=.125;anti=1.;slots=[];cap=3 if area else 2
    for l in lights:
        if l['kind']in(3,4):continue
        delta=l['position'];dist=math.sqrt(sum(v*v for v in delta));radius=l['radius']
        if any(abs(v)>=radius for v in delta)or dist>=radius:continue
        ratio=dist/radius
        if l['kind']==2:anti*=ratio;continue
        total+=(1-ratio)*sum(l['rgb'])/3
        if dist==0:continue
        direction=[v/dist for v in delta];power=(1-ratio)**2
        if l['kind']==1 and l['owner']!=ENTITY:power*=max(2*(-.5-sum(a*b for a,b in zip(direction,l['direction']))),0)
        if power<=0:continue
        rgb=[power*c for c in l['rgb']];strength=max(rgb)
        if len(slots)<cap:slots.append({'rgb':rgb,'direction':[-v for v in direction],'strength':strength})
        else:
            weakest=min(range(cap),key=lambda n:slots[n]['strength'])
            if slots[weakest]['strength']<strength:slots[weakest]={'rgb':rgb,'direction':[-v for v in direction],'strength':strength}
    return total,anti,slots
def main():
    report={'schema':'rrp-native-point-light-energy-vm-v1','productionModified':False,'hooksInstalled':0,'actualGameScene':False,'actualUniformTransport':False,'externalAPIsStubbed':['RpLightSetColor','RwMatrixUpdate','RwFrameUpdateObjects'],'worldLOSAllocatorCalls':0,'ABIs':{}}
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as z:
        for abi in('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');is64=abi=='arm64-v8a';u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if is64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);e=base.load(u,data,0)
            if not is64:u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000)
            reg0=a64.UC_ARM64_REG_X0 if is64 else a32.UC_ARM_REG_R0;reg1=a64.UC_ARM64_REG_X1 if is64 else a32.UC_ARM_REG_R1;reg2=a64.UC_ARM64_REG_X2 if is64 else a32.UC_ARM_REG_R2
            lr=a64.UC_ARM64_REG_X30 if is64 else a32.UC_ARM_REG_LR;pcReg=a64.UC_ARM64_REG_PC if is64 else a32.UC_ARM_REG_PC;word='<Q'if is64 else'<I';ps=8 if is64 else 4
            light_ptrs=[0x3100000+n*0x100 for n in range(3)];frames=[0x3200000+n*0x200 for n in range(3)];colors={};events=[]
            stubs={e.by_name[n]['address']&~1:n for n in('_Z15RpLightSetColorP7RpLightPK10RwRGBAReal','_Z14RwMatrixUpdateP11RwMatrixTag','_Z20RwFrameUpdateObjectsP7RwFrame')}
            def hook(uc,pc,size,user):
                if pc not in stubs:return
                name=stubs[pc];a=u.reg_read(reg0)
                if name.startswith('_Z15RpLightSetColor'):
                    ptr=u.reg_read(reg1);colors[a]=list(struct.unpack('<3f',bytes(u.mem_read(ptr,12))));events.append({'API':'RpLightSetColor','slot':light_ptrs.index(a),'rgb':colors[a]})
                else:events.append({'API':name,'syntheticObject':hex(a)})
                u.reg_write(pcReg,u.reg_read(lr))
            u.hook_add(UC_HOOK_CODE,hook)
            def call(name,a=0,b=0,c=0):
                if is64:u.reg_write(a64.UC_ARM64_REG_SP,STACK)
                else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_SP,STACK)
                for reg,v in((reg0,a),(reg1,b),(reg2,c)):u.reg_write(reg,v)
                u.reg_write(lr,END|(0 if is64 else 1));u.emu_start(e.by_name[name]['address'],END,count=20000);assert u.reg_read(pcReg)==END
            rows=[]
            for label,lights in CASES:
                area=int(label=='inside-capacity3');colors={};events=[]
                u.mem_write(e.by_name['Scene']['address'],struct.pack(word,0x3300000));u.mem_write(e.by_name['_ZN5CGame8currAreaE']['address'],struct.pack('<I',area))
                u.mem_write(e.by_name['NumExtraDirLightsInWorld']['address'],bytes(4));u.mem_write(e.by_name['LightStrengths']['address'],bytes(12))
                for n,p in enumerate(light_ptrs):
                    u.mem_write(p,bytes(0x80));u.mem_write(frames[n],bytes(0x100));u.mem_write(p+(8 if is64 else 4),struct.pack(word,frames[n]));u.mem_write(e.by_name['pExtraDirectionals']['address']+n*ps,struct.pack(word,p))
                size=56 if is64 else 48;array=e.by_name['_ZN12CPointLights7aLightsE'];assert array['size']==size*32
                u.mem_write(array['address'],bytes(array['size']));u.mem_write(e.by_name['_ZN12CPointLights9NumLightsE']['address'],struct.pack('<I',len(lights)))
                for n,l in enumerate(lights):
                    record=bytearray(size);struct.pack_into('<10f',record,0,*l['position'],*l['direction'],l['radius'],*l['rgb']);struct.pack_into(word,record,40,l['owner']);record[48 if is64 else 44]=l['kind'];u.mem_write(array['address']+size*n,bytes(record))
                u.mem_write(POINT,bytes(12));u.mem_write(OUT,struct.pack('<f',.125));call(GEN,POINT,0 if label=='null-total-pointer'else OUT,ENTITY)
                returned=struct.unpack('<f',struct.pack('<I',u.reg_read(a64.UC_ARM64_REG_S0 if is64 else a32.UC_ARM_REG_R0)))[0]
                total=struct.unpack('<f',bytes(u.mem_read(OUT,4)))[0];count=struct.unpack('<I',bytes(u.mem_read(e.by_name['NumExtraDirLightsInWorld']['address'],4)))[0]
                expected_total,anti,slots=oracle(lights,area);assert near(returned,anti)and near(total,.125 if label=='null-total-pointer'else expected_total)
                assert count==len(slots),(abi,label,count,slots)
                actual=[]
                for n in range(count):
                    rgb=colors[light_ptrs[n]];direction=list(struct.unpack('<3f',bytes(u.mem_read(frames[n]+(0x40 if is64 else 0x30),12))))
                    assert all(near(a,b)for a,b in zip(rgb,slots[n]['rgb']))and all(near(a,b)for a,b in zip(direction,slots[n]['direction']))
                    assert bytes(u.mem_read(light_ptrs[n]+2,1))==b'\1';actual.append({'rgb':rgb,'frameAtDirection':direction})
                call(REMOVE);assert struct.unpack('<I',bytes(u.mem_read(e.by_name['NumExtraDirLightsInWorld']['address'],4)))[0]==0
                assert all(bytes(u.mem_read(p+2,1))==b'\0'for p in light_ptrs)
                rows.append({'name':label,'nativeTotalLighting':total,'nativeAntilightMultiplier':returned,'selectedLights':actual,'selectedCount':count,'RemoveDisabledAllThree':True,'events':events,'passed':True})
            report['ABIs'][abi]={'GameSHA256':sha(data),'cases':rows,'caseCount':len(rows),'passed':True}
            print(json.dumps({'abi':abi,'cases':len(rows),'nativeGenerateAddExtraRemove':True,'passed':True}),flush=True)
    report['passed']=True
    (ROOT/'energy-vm-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
