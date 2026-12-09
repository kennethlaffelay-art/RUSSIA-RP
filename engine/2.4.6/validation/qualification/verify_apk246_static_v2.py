"""Bounded static APK verification; no ADB/AVD, installation, signing, or APK duplication."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess,zipfile

OUT=Path(__file__).resolve().parent
R=OUT.parents[1];WS=R.parents[1];LOG=R/'validation/apk246-static-v2'
BASE=WS/'outputs/RUSSIA-RP-2.4.5.apk'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
EXPECT={
 'full':('RUSSIA-RP-2.4.6.apk','0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7',375287357),
 'compat':('RUSSIA-RP-2.4.6-compat.apk','526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948',375270973)}
CHUNK=1024*1024
TOOL_LOGS=[]
T=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
READELF=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/llvm-readelf.exe')
SIG=re.compile(r'^META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))$',re.I)
JNI={'Java_com_russiarp_scene_ShadowBridge_'+n for n in ('install','getStatsJSON','disable')}
NEEDED={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}

def stream_hash(f):
    h=hashlib.sha256();n=0
    while True:
        b=f.read(CHUNK)
        if not b:break
        h.update(b);n+=len(b)
    return h.hexdigest(),n
def digest(path):
    with path.open('rb') as f:return stream_hash(f)[0]
def bind(path):return {'path':path.relative_to(WS).as_posix(),'sha256':digest(path),'bytes':path.stat().st_size}
def jread(path):return json.loads(path.read_text('utf8'))
def run(name,args):
    p=subprocess.run([str(x) for x in args],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    text=(p.stdout+p.stderr).decode('utf8','replace')
    (LOG/name).write_text(text,'utf8')
    TOOL_LOGS.append(LOG/name)
    assert p.returncode==0,(name,p.returncode,text[-1000:])
    return text
def audit_zip(path):
    records={}
    with zipfile.ZipFile(path) as z:
        names=z.namelist();assert len(names)==len(set(names)),('duplicate ZIP names',path)
        for info in z.infolist():
            name=info.filename
            assert '\\' not in name and not name.startswith('/') and '..' not in name.split('/'),name
            assert not info.flag_bits&1,name
            with z.open(info) as f:h,n=stream_hash(f)
            assert n==info.file_size
            if not info.is_dir() and not SIG.fullmatch(name):records[name]={'sha256':h,'bytes':n}
    return records
def manifest(profile,path):
    badging=run(profile+'.badging.txt',[T['aapt2'],'dump','badging',path])
    match=re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",badging,re.M)
    assert match,profile
    xml=run(profile+'.manifest.txt',[T['aapt2'],'dump','xmltree',path,'--file','AndroidManifest.xml'])
    clean='\n'.join(line for line in xml.splitlines() if not re.search(r'android:version(?:Code|Name)\(',line))
    return {'package':match[1],'versionCode':int(match[2]),'versionName':match[3]},clean
def official(profile,path):
    signature=run(profile+'.signature.txt',[T['java'],'-Xmx128m','-jar',T['apksigner_jar'],'verify','--verbose','--print-certs',path])
    assert re.search(r'Verified using v2 scheme.*:\s*true',signature)
    certs=re.findall(r'Signer #\d+ certificate SHA-256 digest:\s*([0-9a-f]+)',signature)
    assert certs==[CERT],(profile,certs)
    assert 'Number of signers: 1' in signature
    run(profile+'.alignment.txt',[T['zipalign'],'-c','-P','16','-v','4',path])
    return {'officialApksignerV2':True,'singleSignerSHA256':CERT,'officialZipalign16KiB':True}
def elf(profile,abi,raw):
    assert len(raw)<2*1024*1024 and raw[:4]==b'\x7fELF' and raw[5]==1
    is64=raw[4]==2;machine=struct.unpack_from('<H',raw,18)[0]
    assert machine==({'arm64-v8a':183,'armeabi-v7a':40}[abi])
    if is64:
        po=struct.unpack_from('<Q',raw,32)[0];ps,pn=struct.unpack_from('<HH',raw,54)
        fmt='<IIQQQQQQ'
    else:
        po=struct.unpack_from('<I',raw,28)[0];ps,pn=struct.unpack_from('<HH',raw,42)
        fmt='<IIIIIIII'
    loads=[]
    for n in range(pn):
        values=struct.unpack_from(fmt,raw,po+n*ps)
        if values[0]!=1:continue
        if is64:_,flags,off,va,_,files,mem,align=values
        else:_,off,va,_,files,mem,flags,align=values
        assert align>=16384 and off%align==va%align and files<=mem
        assert not(flags&2 and flags&1),'writable executable load'
        loads.append({'offset':off,'virtualAddress':va,'fileBytes':files,'memoryBytes':mem,'alignment':align,'flags':flags})
    assert loads
    if profile=='full':library=R/'build/scene'/abi/'librrpshadows.so'
    else:
        library=LOG/('compat-'+abi+'.so');assert not library.exists();library.write_bytes(raw) # Bounded exact ELF only, never APK copy.
    h=hashlib.sha256(raw).hexdigest();assert digest(library)==h,('local exact ELF for readelf',library)
    syms=run(profile+'-'+abi+'.dynsyms.txt',[READELF,'--dyn-syms','--wide',library])
    dynamic=run(profile+'-'+abi+'.dynamic.txt',[READELF,'-d','--wide',library])
    exports=set();undefined=set()
    for line in syms.splitlines():
        a=line.split()
        if len(a)<8 or not a[0].endswith(':') or not a[0][:-1].isdigit():continue
        if a[6]=='UND':undefined.add(a[7].split('@')[0])
        elif a[4]=='GLOBAL' and a[5]=='DEFAULT':exports.add(a[7])
    assert exports==JNI,(profile,abi,exports)
    needed=re.findall(r'Shared library: \[([^\]]+)\]',dynamic);assert set(needed)<=NEEDED
    assert not re.search(r'\(TEXTREL\)',dynamic)
    return {'sha256':h,'bytes':len(raw),'elfMachine':machine,'class':64 if is64 else 32,
        'jniExports':sorted(exports),'needed':needed,'loadSegments':loads,
        'undefinedImports':sorted(undefined),'exactReadelfFile':bind(library),'androidLoadVerified':False}

def main():
    target=OUT/'apk246-static-independent-qualification.json';assert not target.exists()
    LOG.mkdir(parents=True,exist_ok=True)
    assert digest(BASE)=='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'
    assert BASE.stat().st_size==375270889
    base=audit_zip(BASE);base_identity,base_manifest=manifest('base245',BASE)
    assert base_identity=={'package':'com.russiarp.client','versionCode':99,'versionName':'2.4.5'}
    scene_path=R/'build/scene-build-report.json';scene=jread(scene_path)
    assert digest(scene_path)=='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'
    for name,pin in scene['sourceSHA256'].items():assert digest(R/name)==pin,name
    results={};artifact={'baselineAPK':bind(BASE),'finalSceneBuild':bind(scene_path)}
    for profile,(leaf,expected,size) in EXPECT.items():
        path=WS/'outputs'/leaf;assert path.stat().st_size==size and digest(path)==expected
        report_path=R/('build/game/246-'+profile+'-build-report.json');builder=jread(report_path)
        assert builder['apkSHA256']==expected and builder['apkBytes']==size and builder['versionCode']==100
        assert builder['builderSHA256']==digest(R/'build_apk.py')
        records=audit_zip(path)
        added=sorted(set(records)-set(base));removed=sorted(set(base)-set(records))
        modified=sorted(n for n in set(base)&set(records) if base[n]!=records[n])
        allowed=['AndroidManifest.xml']+([] if profile=='compat' else ['lib/arm64-v8a/librrpshadows.so','lib/armeabi-v7a/librrpshadows.so'])
        assert added==['assets/render-upgrade-246/feature.json'] and not removed
        assert modified==sorted(allowed),(profile,modified)
        assert {n:records[n]for n in modified}==builder['modifiedEntries']
        assert {n:records[n]for n in added}==builder['addedEntries']
        assert {n:v for n,v in records.items()if n not in modified+added}==builder['preservedEntries']
        identity,normalized=manifest(profile,path)
        assert identity=={'package':base_identity['package'],'versionCode':100,'versionName':'2.4.6'+('-compat'if profile=='compat'else'')}
        assert normalized==base_manifest,'manifest changed beyond versionCode/versionName'
        signature=official(profile,path)
        dex=sorted(n for n in records if re.fullmatch(r'classes(?:\d+)?\.dex',n));assert len(dex)==15
        assert all(records[n]==base[n] for n in dex)
        libraries={};
        with zipfile.ZipFile(path) as z:
            feature=json.loads(z.read('assets/render-upgrade-246/feature.json'))
            assert feature['schema']=='rrp-render-upgrade246-v1'and feature['profile']==profile and feature['versionCode']==100 and feature['cacheGeneration']==23
            assert feature['selectorOptimizationEnabled']is True and feature['selectorOptimizationFullOnly']is False
            assert feature['skinCombinedNormalCorrectionEnabled']is(profile=='full')and feature['skinCombinedNormalCorrectionFullOnly']is True
            assert feature['increasedSkinVertexArithmetic']is(profile=='full')
            assert feature['skinCorrectionScope']=='Combined object and locally-constant bone-blend inverse transpose; conservative legacy fallback'
            assert feature['nativeFallbackTo245']is(profile=='compat')and feature['newPointSpotLights']is False
            assert feature['physicalARMGameVerified'] is False and feature['samplerHookPhysicalGameVerified'] is False
            assert feature['nativeSamplerAdapterPresent'] is True
            assert feature['gradientNumericPatchVersionsAccepted'] is True
            for field in ('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled'):assert feature[field] is True
            assert feature['appInstallationVerified'] is False
            assert not feature['worldBeforeHUDHookEnabled']
            for abi in ('armeabi-v7a','arm64-v8a'):
                entry='lib/'+abi+'/librrpshadows.so';info=z.getinfo(entry);assert info.file_size<2*1024*1024
                raw=z.read(entry);libraries[abi]=elf(profile,abi,raw)
                if profile=='full':
                    assert records[entry]['sha256']==scene['artifacts'][abi]['sha256']
                    assert records[entry]['bytes']==scene['artifacts'][abi]['bytes']
                    assert libraries[abi]['jniExports']==scene['artifacts'][abi]['jniExports']
                    assert libraries[abi]['needed']==scene['artifacts'][abi]['needed']
            if profile=='full':
                assert feature['anisotropyOwnRequestCap']==4 and feature['nativeModuleReports']['scene']['reportSHA256']==digest(scene_path)
                assert feature['sourceSHA256']==scene['sourceSHA256']==builder['sourceSHA256']
            else:assert not feature['sourceSHA256'] and not feature['nativeModuleReports']
        results[profile]={'artifact':bind(path),'identity':identity,'signature':signature,
            'payloadEntriesVerified':len(records),'addedEntries':added,'modifiedEntries':modified,
            'removedEntries':removed,'all15DEXPreserved':True,'allCacheAndUIEntriesPreserved':True,
            'allGameMPAndRendererEntriesPreserved':True,'cacheGeneration':23,'sceneELF':libraries,
            'allFourPriorGraphicsFeaturesInherited':True,'selectorOptimizationInheritedBothProfiles':True,'skinCombinedNormalCorrectionEnabled':profile=='full','increasedSkinVertexArithmetic':profile=='full',
            'appInstallationVerified':False,'androidNativeLoadVerified':False}
        artifact[profile+'APK']=bind(path);artifact[profile+'BuilderReceipt']=bind(report_path)
        print(profile,'static payload/signature/manifest/ELF PASS',flush=True)
    for abi in ('armeabi-v7a','arm64-v8a'):
        new=set(results['full']['sceneELF'][abi]['undefinedImports'])-set(results['compat']['sceneELF'][abi]['undefinedImports'])
        assert not new,('unexpected new imports versus245',abi,new)
        assert results['full']['sceneELF'][abi]['needed']==results['compat']['sceneELF'][abi]['needed']
        results['full']['sceneELF'][abi]['newUndefinedImportsVersus245']=[]
    sources={(R/name).relative_to(WS).as_posix():pin for name,pin in scene['sourceSHA256'].items()}
    sources[(R/'build_apk.py').relative_to(WS).as_posix()]=digest(R/'build_apk.py')
    sources[Path(__file__).resolve().relative_to(WS).as_posix()]=digest(Path(__file__))
    for path in sorted(set(TOOL_LOGS)):artifact['officialToolLog-'+path.name]=bind(path)
    artifact['toolchainConfiguration']=bind(WS/'work/unified-launch-20261206/toolchain/toolchain.json')
    result={'schema':'rrp-246-apk-static-independent-qualification-v1','status':'passed',
        'createdUTC':datetime.now(timezone.utc).isoformat(),
        'scope':'Static-only verification of both signed 2.4.6/code100 APKs against published full2.4.5: bounded streaming SHA/CRC/payload preservation, official Android signature/alignment/manifest tools, exact packaged ARM ELF metadata and current source/build pins.',
        'sourceBinding':sources,'artifactBinding':artifact,'profiles':results,
        'appInstallationVerified':False,'compatInstallationVerified':False,'androidNativeLoadVerified':False,
        'actualGame':False,'physicalPhoneVerified':False,'actualES2Driver':False,
        'harnessActions':{'AVDStarted':False,'ADBUsed':False,'APKInstalled':False,'clientActivityStarted':False,
            'forcedGameStart':False,'productionConnectionsAttempted':False,'APKDiskCopiesCreated':False},
        'bounds':{'fileAndZIPHashChunkBytes':CHUNK,'maximumBufferedELFBytes':2*1024*1024,'officialJavaHeapMaxMiB':128},
        'reviewedImportDelta':{'newUndefinedImportsBothABIs':[],'newDTNeededLibraries':[]},
        'limits':['No Android installation/update chain, UID/preferences, OS native loading, live Game hook activation, game frame or physical phone is tested by this static receipt.',
            'Official v2 certificate and manifest compatibility establish file properties, not successful installation on every Android device.',
            'ELF symbols/dependencies/load alignment and exact source-bound bytes are static properties; they do not prove dynamic driver/linker behavior.',
            'Host GLES3 pixel oracles, Android LAB software GLES2 wrapper and three-ABI loading are separately scoped seals; they do not expand this static check into Gameclient installation or physical-phone proof.',
            'No FPS, universal UI exclusion, sampler-state reset or arbitrary concurrent foreign-module mutation guarantee is claimed.']}
    assert all(digest(WS/path)==pin for path,pin in sources.items())
    assert all(bind(WS/value['path'])==value for value in artifact.values())
    for profile in results:
        for abi in ('armeabi-v7a','arm64-v8a'):
            artifact['readelfELF-'+profile+'-'+abi]=results[profile]['sceneELF'][abi]['exactReadelfFile']
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({'status':'passed','report':bind(target),'profiles':{p:r['artifact']['sha256']for p,r in results.items()}}))

if __name__=='__main__':main()
