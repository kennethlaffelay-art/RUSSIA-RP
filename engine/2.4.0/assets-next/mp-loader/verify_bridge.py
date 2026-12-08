"""Bounded combined MP->explicit Game-handle allocation and raster instruction test.
All RwRaster/RQTexture/virtual GPU APIs are finite stubs. No Android/GL/Game startup.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1];WS=ENGINE.parents[1]
sys.path.insert(0,str(ENGINE/'assets'))
import capture_native_mips as native
s=importlib.util.spec_from_file_location('rrp_combined_mip_elf_loader',ENGINE/'lighting/headlights/verify_native_abi.py')
loader=importlib.util.module_from_spec(s);s.loader.exec_module(loader)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *
GB=0x2000000;HEADER=0x6000000;ENTRY=0x6100000;RASTER=0x6200000;TEXTURE=0x6300000;VTABLE=0x6310000;PAYLOAD=0x6400000;STACK=0x7000000;END=0x7800000
COUNT='_ZNK14TextureListing11GetMipCountEv';TOTAL='_ZNK14TextureListing12GetTotalSizeEv';CREATE='_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry';MP_CREATE='_ZN23TextureListingContainer12CreateRasterEPK20TextureDatabaseEntry'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    candidate=json.loads((ENGINE/'assets/candidate-report.json').read_text());selected=[];seen=set()
    for row in candidate['opaqueRecords']:
        if row['variant']!='dxt':continue
        raw=(WS/row['file']['path']).read_bytes();assert sha(raw)==row['afterRecordSHA256'];p=native.m.parse_record(raw)
        key=(p['format'],p['width'],p['height'])
        if key not in seen:seen.add(key);selected.append((row,raw,p))
        if len(selected)==12:break
    result={'schema':'rrp-combined-mp-game-mip-bridge-v1','productionModified':False,'actualAndroidGameExecuted':False,'nativeGLDriverExecuted':False,
            'scope':'Exact MP methods and Game consumer/allocation instruction bodies. Explicit synthetic CHook::lib resolves only the pinned Game. RwRaster/RQTexture/virtual GPU calls are finite controlled stubs.',
            'dynamicSymbolScopeAfterRealStartupProven':False,'ABIs':{}}
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            md=z.read('lib/'+abi+'/libmultiplayer.so');gd=z.read('lib/'+abi+'/libGame.so');u,me=native.machine(md);ge=loader.load(u,gd,GB);is64=ge.bits==64
            regs=(UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2,UC_ARM64_REG_X3)if is64 else(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
            pcReg,lr=(UC_ARM64_REG_PC,UC_ARM64_REG_X30)if is64 else(UC_ARM_REG_PC,UC_ARM_REG_LR);outreg=UC_ARM64_REG_W0 if is64 else UC_ARM_REG_R0
            word='<Q'if is64 else'<I';u.mem_write(me.by_name['g_libGTASA']['address'],struct.pack(word,GB))
            game_handle=0x75a0000;u.mem_write(me.by_name['_ZN5CHook3libE']['address'],struct.pack(word,game_handle))
            dlsym_indices=[i for i,sym in enumerate(me.symbols)if sym['name']=='dlsym'and not sym['section']];assert len(dlsym_indices)==1
            dlsym_pc=0x1000000+16*dlsym_indices[0]
            # Explicitly model the only relevant GOT preemption alternative, too.
            count_slots=[]
            for sec in ge.sections:
                if sec['type']not in(4,9):continue
                for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                    address,info=struct.unpack_from('<QQ'if is64 else'<II',gd,off);index=info>>(32 if is64 else 8)
                    if index<len(ge.symbols)and ge.symbols[index]['name']==COUNT:count_slots.append(GB+address)
            assert count_slots
            original_slots={p:bytes(u.mem_read(p,ge.bits//8))for p in count_slots}
            events=[];active=None
            def ret(value=None):
                if value is not None:u.reg_write(regs[0],value)
                u.reg_write(pcReg,u.reg_read(lr))
            wrap,mode,upload=0x7600000,0x7600010,0x7600020
            originals={GB+ge.by_name[n]['address']&~1:n for n in ('_Z14RwRasterCreateiiii','_ZN9RQTexture6CreateE15RQTextureFormatjjb')}
            def hook(uc,pc,size,user):
                nonlocal active
                if pc==dlsym_pc:
                    handle=u.reg_read(regs[0]);ptr=u.reg_read(regs[1]);name=bytes(u.mem_read(ptr,256)).split(b'\0')[0].decode('ascii')
                    assert handle==game_handle and name==TOTAL,(handle,name)
                    events.append({'api':'dlsym','symbol':name,'explicitSyntheticGameHandle':True,'target':hex(GB+ge.by_name[name]['address'])})
                    ret(GB+ge.by_name[name]['address'])
                elif pc==((GB+ge.by_name[COUNT]['address'])&~1):events.append({'api':'GameGetMipCountExecuted'})
                elif pc==(me.by_name[COUNT]['address']&~1):events.append({'api':'MPGetMipCountExecuted'})
                elif pc in originals:
                    if originals[pc]=='_Z14RwRasterCreateiiii':ret(RASTER)
                    else:
                        events.append({'api':'RQTexture::Create','format':u.reg_read(regs[0]),'width':u.reg_read(regs[1]),'height':u.reg_read(regs[2]),'hasMips':bool(u.reg_read(regs[3]))});ret(TEXTURE)
                elif pc==upload:
                    level,pointer=u.reg_read(regs[1]),u.reg_read(regs[2]);p=active['parsed'];assert level<len(p['sizes'])
                    n=p['sizes'][level];offset=pointer-PAYLOAD;assert 0<=offset and offset+n<=active['allocated']
                    native_size=u.reg_read(UC_ARM64_REG_W26 if is64 else UC_ARM_REG_R8)
                    assert native_size==n,(abi,level,native_size,n)
                    expected=native.m.sha(p['raw'][offset:offset+n]);actual=native.m.sha(bytes(u.mem_read(pointer,n)));assert actual==expected
                    events.append({'api':'SetMip','level':level,'offset':offset,'bytes':n,'nativeComputedSize':native_size,'sha256':actual,'withinGameAllocatedBytes':True});ret()
                elif pc==mode:events.append({'api':'SetMipMode','mode':u.reg_read(regs[1])});ret()
                elif pc==wrap:ret()
            h=u.hook_add(UC_HOOK_CODE,hook)
            def call(address,a,b=0):
                if is64:u.reg_write(UC_ARM64_REG_SP,STACK)
                else:u.reg_write(UC_ARM_REG_CPSR,0x30);u.reg_write(UC_ARM_REG_SP,STACK)
                u.reg_write(regs[0],a);u.reg_write(regs[1],b);u.reg_write(lr,END|(0 if is64 else 1));u.emu_start(address,END,count=100000)
                assert u.reg_read(pcReg)==END,'Native bridge did not return before instruction budget'
                return u.reg_read(outreg)
            cases=[]
            for binding in ('Game-local-count','Game-count-GOT-explicitly-preempted-by-MP'):
                for slot in count_slots:u.mem_write(slot,original_slots[slot]if binding=='Game-local-count'else struct.pack(word,me.by_name[COUNT]['address']))
                for row,raw,p in selected:
                    for forced in(0,1):
                        u.mem_write(me.by_name['_ZN14TextureListing20disableMipChainForceE']['address'],bytes([forced]));u.mem_write(HEADER,raw[:8])
                        events=[];allocation=call(me.by_name[TOTAL]['address'],HEADER)
                        assert allocation==len(p['raw'])
                        total_events=list(events);events=[];active={'parsed':p,'allocated':allocation}
                        u.mem_write(HEADER,raw[:8]+struct.pack(word,PAYLOAD));u.mem_write(PAYLOAD,p['raw']+bytes([0xa5])*64)
                        u.mem_write(ENTRY,bytes(64));u.mem_write(ENTRY+(0xc if is64 else 8),struct.pack('<H',2));u.mem_write(ENTRY+(0x13 if is64 else 0xf),struct.pack('<HH',p['width'],p['height']))
                        u.mem_write(GB+ge.by_name['RasterExtOffset']['address'],struct.pack('<I',0x100));u.mem_write(RASTER,bytes(0x200));u.mem_write(TEXTURE,struct.pack(word,VTABLE))
                        for offset,target in((0x18 if is64 else 0xc,wrap),(0x20 if is64 else 0x10,mode),(0x28 if is64 else 0x14,upload)):u.mem_write(VTABLE+offset,struct.pack(word,target|(0 if is64 else 1)))
                        assert call(me.by_name[MP_CREATE]['address'],HEADER,ENTRY)==RASTER
                        uploads=[e for e in events if e['api']=='SetMip'];expected_count=1 if binding!='Game-local-count'and forced else len(p['sizes'])
                        assert len(uploads)==expected_count,(abi,binding,forced,len(uploads),expected_count)
                        assert bytes(u.mem_read(PAYLOAD+allocation,64))==bytes([0xa5])*64
                        cases.append({'texture':row['name'],'recordSHA256':sha(raw),'bindingModel':binding,'MPForceBool':forced,'GameAllocatedBytes':allocation,'decodedBytes':len(p['raw']),
                                      'uploadLevels':len(uploads),'declaredLevels':len(p['sizes']),'allUploadsWithinAllocatedAndMatchDecodedBytes':True,'allocationEvents':total_events,'rasterEvents':list(events)})
            u.hook_del(h)
            result['ABIs'][abi]={'GameSHA256':sha(gd),'MPSHA256':sha(md),'MPCreateRaster':me.by_name[MP_CREATE],'actualGameCreateRaster':ge.by_name[CREATE],
                'GameLoadBiasSynthetic':hex(GB),'explicitCountGOTSlots':list(map(hex,count_slots)),'cases':cases,'passed':True}
            print(json.dumps({'abi':abi,'cases':len(cases),'allAllocationsMatchDecodedPayload':True,'allUploadReadRangesSafe':True,'bindingModes':2}),flush=True)
    result['passed']=True
    result['limits']=['GameHandle, Game load bias and optional GOT preemption are explicit controlled models; real Android loader/startup/interposition closure is not established.',
        'GPU object creation and virtual uploads are stubs; no compressed driver fallback or physical Game mip sampling claim.',
        'The full MP file/RLE stream loader is not executed by this bridge test; its output-size call site is separately preserved in static proof.']
    (ROOT/'combined-bridge-proof.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
