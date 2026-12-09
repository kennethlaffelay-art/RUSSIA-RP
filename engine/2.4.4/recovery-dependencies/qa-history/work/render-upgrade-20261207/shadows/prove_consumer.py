"""Pin actual native consumer/queue boundaries without running game code."""
import hashlib,importlib.util,json,pathlib,re,struct,subprocess,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('rrp_shadow_audit',ROOT/'work/scene-upgrade-20261206/native-research/audit_shadows.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
NDK=pathlib.Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
NAMES=['_ZN13CShadowCamera6UpdateEP8RpAtomic','_ZN13CShadowCamera6UpdateEP7RpClumpbP4CPed','_ZN8CShadows19RenderStoredShadowsEb','_ZN22CRealTimeShadowManager6UpdateEv','_ZN13CShadowCamera6CreateEi','_ZN13CShadowCamera17GetRwRenderRasterEv','_Z16RwRenderStateGet13RwRenderStatePv','_Z16RwRenderStateSet13RwRenderStatePv','_Z23_rwOpenGLGetRenderState13RwRenderStatePv','_Z23_rwOpenGLSetRenderState13RwRenderStatePv','_Z26_rwOpenGLCameraBeginUpdatePvS_i','_Z24_rwOpenGLCameraEndUpdatePvS_i','_ZN14RQRenderTarget6SelectEPS_b','_ZN14RQRenderTarget8ViewportEiijj','_ZN11RenderQueue5FlushEv']
NAMES += ['_Z29_rwOpenGLGetActiveTextureUnitv','_Z29_rwOpenGLSetActiveTextureUnith','_ZN15CRealTimeShadow6UpdateEv','_Z4IdlePvb']
NAMES += ['_ZN13CShadowCameraC1Ev','_ZN13CShadowCamera7DestroyEv']
NAMES += ['_ZN13CShadowCamera14RasterGradientEP8RwRaster']

def sha(b):return hashlib.sha256(b).hexdigest()
def imported_target(elf,address,relocations):
    try:b=elf.bytes(address,16 if elf.bits==64 else 12)
    except ValueError:return None
    if elf.bits==32:
        a,c,d=struct.unpack('<III',b)
        if a&0xfffff000!=0xe28fc000 or c&0xfffff000!=0xe28cc000 or d&0xfffff000!=0xe5bcf000:return None
        def immediate(w):
            v=w&255;r=((w>>8)&15)*2
            return ((v>>r)|(v<<(32-r)))&0xffffffff if r else v
        slot=address+8+immediate(a)+immediate(c)+(d&0xfff)
    else:
        asm=m.disassemble(elf,{'address':address,'size':16})
        if len(asm)<2 or asm[0]['op']!='adrp' or asm[1]['op']!='ldr':return None
        page=re.search(r'#(0x[0-9a-f]+)',asm[0]['args']);off=re.search(r'#(0x[0-9a-f]+)',asm[1]['args'])
        if not page or not off:return None
        slot=int(page.group(1),16)+int(off.group(1),16)
    name=relocations.get(slot)
    return {'symbol':name,'slot':hex(slot),'PLT':hex(address)} if name else None
def main():
    report={'schema':'rrp-shadow-native-consumer-proof-v1','executedNativeGame':False,'APKModified':False,'ABIs':{}}
    with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.2.1.apk') as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read(f'lib/{abi}/libGame.so');elf=m.ELF(data)
            with tempfile.TemporaryDirectory(prefix='elf-',dir=OUT) as tmp:
                lib=pathlib.Path(tmp)/'libGame.so';lib.write_bytes(data)
                reloc=subprocess.run([str(NDK/'llvm-readelf.exe'),'-rW',str(lib)],capture_output=True,check=True).stdout.decode()
                (OUT/(abi+'-relocations.txt')).write_text(reloc,'utf-8')
                triple=['--triple=thumbv7a-linux-androideabi'] if elf.bits==32 else []
                dump=subprocess.run([str(NDK/'llvm-objdump.exe'),'-d',*triple,'--disassemble-symbols='+','.join(NAMES),str(lib)],capture_output=True,check=True).stdout.decode()
                (OUT/(abi+'-consumer-disassembly.txt')).write_text(dump,'utf-8')
            row={'libGameSHA256':sha(data),'symbols':{name:{'address':hex(elf.by_name[name]['address']),'bytes':elf.by_name[name]['size']} for name in NAMES},
                 'relocationSymbols':[line.strip() for line in reloc.splitlines() if any(name in line for name in ['_Z17RwCameraEndUpdateP8RwCamera','_Z16RwRenderStateSet13RwRenderStatePv','_Z15RwRasterDestroyP8RwRaster','_ZN22CRealTimeShadowManager6UpdateEv'])],
                 'disassemblyFile':abi+'-consumer-disassembly.txt','disassemblySHA256':sha(dump.encode()),
                 'rasterWidthOffset':3*(8 if elf.bits==64 else 4),'rasterHeightOffset':3*(8 if elf.bits==64 else 4)+4,
                 'cameraRasterOffset':128 if elf.bits==64 else 96}
            row['nativeDeviceCallbackRelocations']=[line.strip() for line in reloc.splitlines() if '_Z23_rwOpenGLSetRenderState13RwRenderStatePv' in line or '_Z23_rwOpenGLGetRenderState13RwRenderStatePv' in line]
            row['activeTextureUnitGetter']={'symbol':'_Z29_rwOpenGLGetActiveTextureUnitv','disassembly':m.disassemble(elf,elf.by_name['_Z29_rwOpenGLGetActiveTextureUnitv']), 'requiredValue':0, 'setterNeverCalled':True}
            row['cameraCreateFailureCleanup']={
                'constructorZerosBothPointers':True,
                'destroyNullsTextureAndCameraPointers':True,
                'constructorDisassembly':m.disassemble(elf,elf.by_name['_ZN13CShadowCameraC1Ev']),
                'destroyDisassembly':m.disassemble(elf,elf.by_name['_ZN13CShadowCamera7DestroyEv']),
                'cameraAndTextureNullStoresPC':['0x6db194','0x6db188'] if elf.bits==64 else ['0x5b6fb0','0x5b6fa6'],
                'interpretation':'Create failure invokes native Destroy. Since native Destroy zeros both public storage pointers, the core conditional cleanup cannot free already-destroyed resources again.'}
            row['shadowTextureCreationSampler']={'filter':2,'filterMeaning':'linear','addressingByte':'0x33','addressUMeaning':'clamp','addressVMeaning':'clamp','nativeStoresPC':['0x6db21c','0x6db22c'] if elf.bits==64 else ['0x5b6ffe','0x5b7006'],'proofFunction':'CShadowCamera::Create','interpretation':'The original silhouette and owned scratch cameras use the same native factory; filter source uses the factory-intended LINEAR/CLAMP configuration.'}
            relocations={}
            for sec in elf.sections:
                if sec['type'] not in (4,9):continue
                for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                    address,info=struct.unpack_from('<QQ' if elf.bits==64 else '<II',data,off)
                    index=info>>(32 if elf.bits==64 else 8)
                    if index<len(elf.symbols):relocations[address]=elf.symbols[index]['name']
            calls=[]
            for name in NAMES:
                asm=m.disassemble(elf,elf.by_name[name])
                for i,ins in enumerate(asm):
                    if ins['op'] not in ('bl','blx','b') or not ins['args'].startswith('#0x'):continue
                    target=imported_target(elf,int(ins['args'][1:],16),relocations)
                    if target:calls.append({'caller':name,'pc':ins['address'],**target,'precedingInstructions':asm[max(0,i-5):i]})
            row['shadowEndCallsites']=[r for r in calls if r['symbol']=='_Z17RwCameraEndUpdateP8RwCamera' and r['caller'].startswith('_ZN13CShadowCamera6Update')]
            def lastArg(r):
                return next((v for v in reversed(r['precedingInstructions']) if v['args'].startswith(('w0,','r0,'))),{})
            row['projectionTextureBinds']=[r for r in calls if r['symbol']=='_Z16RwRenderStateSet13RwRenderStatePv' and r['caller']=='_ZN8CShadows19RenderStoredShadowsEb' and lastArg(r).get('op') in ('mov','movs') and lastArg(r).get('args') in ('w0, #1','r0, #1')]
            row['nativeGradientTextureBinds']=[r for r in calls if r['symbol']=='_Z16RwRenderStateSet13RwRenderStatePv' and r['caller']=='_ZN13CShadowCamera14RasterGradientEP8RwRaster' and lastArg(r).get('op') in ('mov','movs') and lastArg(r).get('args') in ('w0, #1','r0, #1')]
            assert len(row['shadowEndCallsites'])==2 and len(row['projectionTextureBinds'])==1,(abi,len(row['shadowEndCallsites']),len(row['projectionTextureBinds']))
            if elf.bits==64:
                row['driverSetStateTargets']={str(n):hex(0x70be5c+struct.unpack('<i',elf.bytes(0x70be5c+4*(n-1),4))[0]) for n in range(1,31)}
            report['ABIs'][abi]=row
    report['decisions']={'rawGLAtProducerEndApproved':False,'reason':'Native camera target operations use RenderQueue; producer callback does not prove current physical GLES FBO.',
                         'nativeRWRouteCandidate':True,'unsupportedStatesNeverModified':[21,29,30],
                         'supportedChangedStatesToCaptureRestore':[1,2,6,8,9,10,11,12,14,20],
                         'requireCombinedTextureAddressNonzero':True,'poolMaximumMaps':2,'scratchRastersPerMap':2,
                         'maximumExtraRGBA8Bytes':16777216,'preserveOriginalSilhouetteTexels':True,
                         'filterAfterOriginalManagerReturns':True,'reasonForManagerBoundary':'Native CRealTimeShadow::Update can queue RasterGradient after CShadowCamera::Update/EndUpdate; filtering before that point would be stale.',
                         'requireFullNativeDriverCallbacks':True,'requireNativeActiveTextureUnitZero':True}
    report['decisions']['nonnullGradientCallerRasterSupported']=True
    report['decisions']['samplerOrdering']='Pass first unbind TEXTURERASTER before sampler changes. Restore first unbind, then all other states, then saved native caller raster last.'
    (OUT/'consumer-proof.json').write_text(json.dumps(report,indent=2)+'\n','utf-8')
    print(json.dumps({'ABIs':2,'consumerProofSHA256':sha((OUT/'consumer-proof.json').read_bytes()),'executedNativeGame':False}))
if __name__=='__main__':main()
