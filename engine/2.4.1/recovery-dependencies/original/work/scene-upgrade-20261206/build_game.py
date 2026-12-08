"""Build the reviewed scene upgrade over immutable 2.1.0; artifact gates fail closed.

The2.1 UI and renderer remain intact. Reviewed cache metadata/default payloads and
the separately verified ARM scene module are allowed changes. Donor signatures
remain compile-only. Missing module artifacts or an unfrozen snapshot stop the build.
"""
import copy
import hashlib
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[1]
BUILD = ROOT/'build/game'
BASE = WORKSPACE/'outputs/RUSSIA-RP-2.1.0.apk'
BASE_SHA256 = '7b9419c1f52aa09d715da0048789c5e8ec6c05f83592f15e9583ae795555a91c'
VERSION, VERSION_CODE = '2.2.0', 89
PACKAGE, LABEL = 'com.russiarp.client', 'RUSSIA RP 2'
CERTIFICATE_SHA256 = '464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
PRODUCTION_ABIS = ('armeabi-v7a', 'arm64-v8a')
ALL_BUILD_ABIS = (*PRODUCTION_ABIS, 'x86_64')
JNI_CLASS = 'Lcom/russiarp/render/NativeRenderer;'
JNI_CONTRACT = {'processFrame':'(J)Z', 'onContextCreated':'(J)V',
                'requestShutdown':'(J)V', 'getStatsJSON':'(J)Ljava/lang/String;'}
JNI_EXPORTS = {'Java_com_russiarp_render_NativeRenderer_'+name for name in JNI_CONTRACT}
SHADOW_JNI_CLASS = 'Lcom/russiarp/scene/ShadowBridge;'
SHADOW_JNI_CONTRACT = {'install':'()Z','getStatsJSON':'()Ljava/lang/String;','disable':'()V'}
SHADOW_JNI_EXPORTS = {'Java_com_russiarp_scene_ShadowBridge_'+name for name in SHADOW_JNI_CONTRACT}
CACHE_METADATA = {'assets/unified/'+name for name in ('source-plan.json','target-manifest.json')}
NEW_CACHE_METADATA = {'assets/unified/legacy-hd-target-manifest.json'}
WINTER_APK_SHA256='d7a7a490794fbfe440a20ea1f63835752b54bd52fdb7a934cf781efe7e652fa9'
WINTER_CHANGED_UI={'assets/unified/ui/original/scenes/'+name+'.json' for name in ('download','graphics','home','prepare','servers','settings','sound','topup')}
WINTER_ADDED_UI={'assets/unified/ui/original/raw/dece8c819f066c9d925e26a37b329f290413019b.png'}
SDK = json.loads((WORKSPACE/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
PRIVATE = pathlib.Path(os.environ['USERPROFILE'])/'.codex/private/russia-rp-unified'
sys.path.insert(0,str(WORKSPACE/'work/unified-launch-20261206/client/backend'))
from axml import Manifest, NO
from dex import Dex


def sha(path):
    digest=hashlib.sha256()
    with pathlib.Path(path).open('rb') as source:
        for block in iter(lambda:source.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def bytes_sha(data):return hashlib.sha256(data).hexdigest()


def encode(value):return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf8')


def run(log_dir,name,*arguments):
    result=subprocess.run(list(map(str,arguments)),capture_output=True,text=True,encoding='utf8',errors='replace')
    output=result.stdout+result.stderr
    (log_dir/name).write_text(output,encoding='utf8')
    if result.returncode:raise RuntimeError(f'{pathlib.Path(str(arguments[0])).name} failed: {output}')
    return output


def elf_contract(raw):
    if raw[:4]!=b'\x7fELF' or raw[5]!=1:raise ValueError('Expected little-endian ELF')
    is64=raw[4]==2
    if raw[4] not in (1,2):raise ValueError('Unknown ELF class')
    header=struct.unpack_from('<16sHHIQQQIHHHHHH' if is64 else '<16sHHIIIIIHHHHHH',raw)
    sections=[struct.unpack_from('<IIQQQQIIQQ' if is64 else '<IIIIIIIIII',raw,header[6]+n*header[11]) for n in range(header[12])]
    exports=[]
    for section in sections:
        if section[1]!=11:continue
        names_section=sections[section[6]]
        names=raw[names_section[4]:names_section[4]+names_section[5]]
        for at in range(section[4],section[4]+section[5],section[9]):
            if is64:name,info,other,index,value,size=struct.unpack_from('<IBBHQQ',raw,at)
            else:name,value,size,info,other,index=struct.unpack_from('<IIIBBH',raw,at)
            end=names.find(b'\0',name)
            if end<name:raise ValueError('Invalid ELF symbol name')
            text=names[name:end].decode('ascii','strict')
            if index!=0 and text.startswith('Java_'):exports.append(text)
    alignments=[]
    for n in range(header[10]):
        ph=struct.unpack_from('<IIQQQQQQ' if is64 else '<IIIIIIII',raw,header[5]+n*header[9])
        if ph[0]==1:alignments.append(ph[7])
    return {'elfMachine':header[2], 'elfClass':64 if is64 else 32,
            'jniExports':sorted(exports), 'loadAlignment':alignments}


def validate_native():
    report_file=ROOT/'build/native-build-report.json'
    report=json.loads(report_file.read_text('utf8'))
    if report['productionABIs']!=list(PRODUCTION_ABIS) or report.get('x86_64LabOnly') is not True:
        raise ValueError('Native production ABI contract changed')
    if set(report['sourceSHA256'])!={'CMakeLists.txt','render_core.cpp','render_core.h','shaders.h'}:
        raise ValueError('Unexpected native source lock')
    sources={name:sha(ROOT/'native'/name) for name in report['sourceSHA256']}
    if sources!=report['sourceSHA256']:raise ValueError('Native sources changed; rebuild and verify native libraries first')
    artifacts={}
    for abi in ALL_BUILD_ABIS:
        item=report['artifacts'][abi]
        path=ROOT/'build/native'/abi/'librrprender.so'
        if (ROOT/pathlib.Path(item['file'].replace('\\','/'))).resolve()!=path.resolve():
            raise ValueError('Native artifact path does not match its ABI')
        raw=path.read_bytes()
        if len(raw)!=item['bytes'] or bytes_sha(raw)!=item['sha256']:raise ValueError('Native artifact hash changed: '+abi)
        parsed=elf_contract(raw)
        expected_machine={'armeabi-v7a':40,'arm64-v8a':183,'x86_64':62}[abi]
        if parsed['elfMachine']!=expected_machine or set(parsed['jniExports'])!=JNI_EXPORTS:
            raise ValueError('Native architecture/JNI mismatch: '+abi)
        if not parsed['loadAlignment'] or min(parsed['loadAlignment'])<16384:
            raise ValueError('Renderer ELF lacks 16 KiB LOAD alignment')
        artifacts[abi]={'bytes':len(raw),'sha256':bytes_sha(raw),**parsed}
    return {'reportSHA256':sha(report_file), 'ndkRevision':report['ndkRevision'],
            'sources':sources, 'artifacts':artifacts}


def validate_shadows():
    report_file=ROOT/'native-research/build/shadows-native-build-report.json'
    if not report_file.is_file():raise ValueError('Scene module artifact pending; no APK may be built yet')
    report=json.loads(report_file.read_text('utf8'))
    if report.get('library')!='rrpshadows' or report.get('productionABIs')!=list(PRODUCTION_ABIS) or report.get('testVariant',False):
        raise ValueError('Unexpected scene module production contract')
    if report.get('jniContract')!=SHADOW_JNI_CONTRACT or set(report['artifacts'])!=set(PRODUCTION_ABIS):
        raise ValueError('Scene JNI/ABI artifact contract differs')
    sources={}
    for name,value in report['sourceSHA256'].items():
        relative=pathlib.PurePosixPath(name.replace('\\','/'))
        path=(ROOT/'native-research/prototype').joinpath(*relative.parts)
        if relative.is_absolute() or '..' in relative.parts or ':' in str(relative) or path.is_symlink() or not path.resolve().is_relative_to(ROOT.resolve()) or sha(path)!=value:
            raise ValueError('Scene native source changed: '+name)
        sources[path.relative_to(ROOT).as_posix()]=value
    if not sources:raise ValueError('Scene native source lock is empty')
    artifacts={}
    for abi in PRODUCTION_ABIS:
        item=report['artifacts'][abi];path=WORKSPACE/pathlib.Path(item['file'].replace('\\','/'))
        expected=ROOT/'native-research/build'/abi/'librrpshadows.so'
        if path.is_symlink() or path.resolve()!=expected.resolve() or item.get('testAPIExported') is not False or item.get('staticCxxRuntime') is not True:raise ValueError('Unsafe scene production artifact')
        raw=path.read_bytes();parsed=elf_contract(raw)
        if len(raw)!=item['bytes'] or bytes_sha(raw)!=item['sha256']:raise ValueError('Scene artifact changed: '+abi)
        if parsed['elfMachine']!={'armeabi-v7a':40,'arm64-v8a':183}[abi] or set(parsed['jniExports'])!=SHADOW_JNI_EXPORTS:
            raise ValueError('Scene artifact architecture/JNI mismatch')
        if not parsed['loadAlignment'] or min(parsed['loadAlignment'])<16384:raise ValueError('Scene ELF lacks16KiB alignment')
        artifacts[abi]={'file':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':bytes_sha(raw),**parsed}
    return {'reportSHA256':sha(report_file),'sources':sources,'artifacts':artifacts,'JNI':SHADOW_JNI_CONTRACT}


def source_files():
    primary=sorted((ROOT/'client/src/main/java').rglob('*.java'))
    renderer=sorted((ROOT/'integration/Java/src/main/java').rglob('*.java'))
    expected={'BackendBridge.java','CacheGate.java','ExactFigmaView.java','GraphicsAssets.java','GraphicsSettings.java','LauncherActivity.java'}
    if len(primary)!=6 or {p.name for p in primary}!=expected or len(renderer)!=3 or {p.name for p in renderer}!={'NativeRenderer.java','RenderGameActivity.java','ShadowBridge.java'}:
        raise ValueError('Unexpected game overlay source set')
    return primary+renderer


def validate_winter_ui():
    report=ROOT/'build/frontend/winter207-delta.json'
    data=json.loads(report.read_text('utf8'))
    apk=WORKSPACE/'outputs/RUSSIA-RP-2.0.7.apk'
    if data['winterAPK_SHA256']!=WINTER_APK_SHA256 or sha(apk)!=WINTER_APK_SHA256 or data['winterUIEntries']!=191:
        raise ValueError('Pinned winter UI proof differs')
    if set(data['changedUIEntries'])!=WINTER_CHANGED_UI or set(data['addedUIEntries'])!=WINTER_ADDED_UI:
        raise ValueError('Unreviewed winter UI change set')
    with zipfile.ZipFile(apk) as source:
        names={n for n in source.namelist() if n.startswith('assets/unified/ui/')}
        if names!=set(data['uiSourceLock']) or len(names)!=191:raise ValueError('Winter UI inventory differs')
        for name,row in data['uiSourceLock'].items():
            raw=source.read(name);path=ROOT/'client/src/main'/name
            if len(raw)!=row['bytes'] or bytes_sha(raw)!=row['sha256'] or path.read_bytes()!=raw:
                raise ValueError('Winter UI source bytes differ: '+name)
    return {'reportSHA256':sha(report),'APK_SHA256':WINTER_APK_SHA256,'uiSourceLock':data['uiSourceLock']}


def input_lock(stub_jar):
    baseline=json.loads((ROOT/'source-baseline.json').read_text('utf8'))
    for name,value in baseline['snapshotFiles'].items():
        protected=(name.startswith('client/src/main/java/') and not name.endswith('/CacheGate.java')) or name.endswith('/NativeRenderer.java')
        if protected and sha(ROOT/name)!=value:raise ValueError('Unreviewed2.1 UI/renderer source change: '+name)
    audit_path=ROOT/'source-snapshot.json'
    audit=json.loads(audit_path.read_text('utf8'))
    snapshot={p.relative_to(ROOT/'client/src').as_posix():sha(p) for p in (ROOT/'client/src').rglob('*') if p.is_file()}
    if audit['baseAPK_SHA256']!=BASE_SHA256 or audit['baseVersion']!='2.1.0' or audit['versionCode']!=VERSION_CODE or audit['snapshotSourceLock']!=snapshot:
        raise ValueError('Scene source snapshot differs from the reviewed 2.1.0 merge')
    result={str(path.relative_to(ROOT)).replace('\\','/'):sha(path) for path in source_files()}
    result['source-snapshot.json']=sha(audit_path)
    for path in sorted((ROOT/'client/src/main/assets').rglob('*')):
        if path.is_file():
            if path.is_symlink():raise ValueError('A source asset is a symlink')
            result[path.relative_to(ROOT).as_posix()]=sha(path)
    for path in (ROOT/'NOTICE.runtime.txt', ROOT/'NOTICE.scene.txt', ROOT/'source-baseline.json', ROOT/'build/frontend/winter207-delta.json', ROOT/'build_game.py'):
        result[path.relative_to(ROOT).as_posix()]=sha(path)
    result['compileOnlyDonorJarSHA256']=sha(stub_jar)
    return result


def patch_manifest(raw):
    xml=Manifest(raw)
    roots=[(i,e) for i,e in xml.events() if e['tag']=='manifest']
    if len(roots)!=1:raise ValueError('Ambiguous manifest root')
    index,event=roots[0]
    attrs={a['name']:a['value'] for a in event['attributes']}
    if attrs.get('package')!=PACKAGE or attrs.get('versionName')!='2.1.0' or attrs.get('versionCode')!=88:
        raise ValueError('Base APK installation identity changed')
    app=[e for _,e in xml.events() if e['tag']=='application']
    if len(app)!=1 or next(a['value'] for a in app[0]['attributes'] if a['name']=='label')!=LABEL:
        raise ValueError('Base application label changed')
    part=xml.parts[index];chunk=bytearray(part[3])
    for name,value,typ in (('versionName',VERSION,3),('versionCode',VERSION_CODE,16)):
        matches=[a for a in event['attributes'] if a['name']==name]
        if len(matches)!=1:raise ValueError('Ambiguous version attribute')
        encoded=xml.add_string(value) if typ==3 else value
        offset=matches[0]['offset']
        struct.pack_into('<I',chunk,offset+8,encoded if typ==3 else NO)
        struct.pack_into('<HBBI',chunk,offset+12,8,0,typ,encoded)
    xml.parts[index]=(part[0],part[1],part[2],bytes(chunk))
    wrappers=[e for _,e in xml.events() if e['tag']=='activity' and any(a['name']=='name' and a['value']=='com.russiarp.render.RenderGameActivity' for a in e['attributes'])]
    if len(wrappers)!=1:raise ValueError('Pinned base must already register exactly one renderer adapter')
    return xml.serialize()


def signature_file(name):
    return bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',name,re.I))


def raw_copy(source,dest,entry):
    if entry.flag_bits&8:raise ValueError('Streaming base ZIP entry is unsupported')
    info=copy.copy(entry)
    source.fp.seek(entry.header_offset)
    header=source.fp.read(30)
    name,extra=struct.unpack_from('<HH',header,26)
    info.header_offset=dest.fp.tell();dest.fp.write(header)
    remaining=name+extra+entry.compress_size
    while remaining:
        block=source.fp.read(min(remaining,1024*1024))
        if not block:raise EOFError(entry.filename)
        dest.fp.write(block);remaining-=len(block)
    dest.start_dir=dest.fp.tell();dest.filelist.append(info);dest.NameToInfo[info.filename]=info;dest._didModify=True


def fixed_info(name):
    info=zipfile.ZipInfo(name,(2026,12,6,0,0,0));info.create_system=0
    info.external_attr=0o600<<16;info.compress_type=zipfile.ZIP_STORED
    return info


def manifest_semantics(raw):
    return [{'tag':event['tag'],'attributes':[(a['namespace'],a['name'],a['type'],a['value']) for a in event['attributes']]}
            for _,event in Manifest(raw).events()]


def main():
    if sha(BASE)!=BASE_SHA256:raise ValueError('Pinned 2.1.0 base changed')
    native=validate_native();shadows=validate_shadows();winter=validate_winter_ui()
    BUILD.mkdir(parents=True,exist_ok=True)
    fresh=pathlib.Path(tempfile.mkdtemp(prefix='compile-',dir=BUILD))
    classes,dex=fresh/'classes',fresh/'dex'
    classes.mkdir();dex.mkdir()
    integration=json.loads((ROOT/'integration/Java/build/compile-report.json').read_text('utf8'))
    stub_jar=pathlib.Path(integration['compileOnlyDonorJar'])
    with zipfile.ZipFile(stub_jar) as archive:
        if archive.namelist()!=['com/wn/blackrussia/game/Multiplayer.class']:
            raise ValueError('Unexpected compile-only donor jar contents')
    source_lock=input_lock(stub_jar)
    sources=source_files()
    arguments=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',
               SDK['android_jar']+os.pathsep+SDK['core_lambda_stubs'],'-classpath',str(stub_jar),'-d',str(classes),*map(str,sources)]
    argfile=fresh/'javac.args';argfile.write_text('\n'.join('"'+a.replace('\\','/')+'"' for a in arguments),encoding='utf8')
    run(fresh,'javac.log',SDK['javac'],'@'+str(argfile))
    emitted=sorted(classes.rglob('*.class'))
    if not emitted or any(not p.relative_to(classes).as_posix().startswith(('com/russiarp/unified/','com/russiarp/render/','com/russiarp/scene/')) for p in emitted):
        raise ValueError('Compile-only donor classes leaked into production output')
    run(fresh,'d8.log',SDK['java'],'-cp',SDK['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26',
        '--lib',SDK['android_jar'],'--classpath',stub_jar,'--output',dex,*emitted)
    overlay=(dex/'classes.dex').read_bytes();parsed=Dex(overlay)
    definitions=[c['name'] for c in parsed.classes]
    if any(not name.startswith(('Lcom/russiarp/unified/','Lcom/russiarp/render/','Lcom/russiarp/scene/')) for name in definitions):
        raise ValueError('Donor/foreign class definition leaked into overlay DEX')
    renderer=next(c for c in parsed.classes if c['name']==JNI_CLASS)
    actual_jni={m['name']:m['prototype'] for m in renderer['methods'] if m['access']&0x100}
    if actual_jni!=JNI_CONTRACT or any(m['access']&0x100 and not m['access']&8 for m in renderer['methods']):
        raise ValueError('Renderer JNI descriptors changed')
    wrapper=next(c for c in parsed.classes if c['name']=='Lcom/russiarp/render/RenderGameActivity;')
    if wrapper['super']!='Lcom/wn/blackrussia/game/Multiplayer;':raise ValueError('Wrong donor game superclass')
    shadow_class=next(c for c in parsed.classes if c['name']==SHADOW_JNI_CLASS)
    shadow_jni={m['name']:m['prototype'] for m in shadow_class['methods'] if m['access']&0x100}
    if shadow_jni!=SHADOW_JNI_CONTRACT or any(m['access']&0x100 and not m['access']&8 for m in shadow_class['methods']):raise ValueError('Scene JNI descriptors changed')
    feature={'schema':'rrp-scene-upgrade-feature-v1','experimental':True,'version':VERSION,'versionCode':VERSION_CODE,
             'baseVersion':'2.1.0','uiBaseVersion':'2.0.7','nativeLibrary':'rrpshadows','activity':'com.russiarp.render.RenderGameActivity',
             'installTiming':'before donor onCreate; unsupported/late install skips','oldRendererBinaryPreserved':True,'newPostprocessingAdded':False,
             'nativeSourceSHA256':shadows['sources'],'libraryHashes':{abi:shadows['artifacts'][abi]['sha256'] for abi in PRODUCTION_ABIS},
             'JNI':{'class':'com.russiarp.scene.ShadowBridge','staticMethods':SHADOW_JNI_CONTRACT},
             'x86_64Packaged':False,'phoneGameplayVerified':False,'actualGameFrameVerified':False}
    (fresh/'scene-upgrade.json').write_bytes(encode(feature))
    additions={'assets/scene-upgrade/feature.json':encode(feature),
               'assets/scene-upgrade/NOTICE.txt':(ROOT/'NOTICE.scene.txt').read_bytes()}
    for abi in PRODUCTION_ABIS:additions[f'lib/{abi}/librrpshadows.so']=(ROOT/pathlib.Path(shadows['artifacts'][abi]['file'].replace('\\','/'))).read_bytes()
    unsigned,aligned,signed=fresh/'unsigned.apk',fresh/'aligned.apk',fresh/'signed.apk'
    with zipfile.ZipFile(BASE) as old,zipfile.ZipFile(unsigned,'w',allowZip64=False) as out:
        if 'lib/x86_64/librrprender.so' in old.namelist():raise ValueError('Base unexpectedly has lab renderer')
        replacements={'AndroidManifest.xml':patch_manifest(old.read('AndroidManifest.xml')),'classes15.dex':overlay}
        for path in (ROOT/'client/src/main/assets').rglob('*'):
            if path.is_file():
                member='assets/'+path.relative_to(ROOT/'client/src/main/assets').as_posix()
                data=path.read_bytes()
                if member in old.namelist():
                    if old.read(member)!=data:
                        if member not in CACHE_METADATA|WINTER_CHANGED_UI:raise ValueError('Unreviewed base asset change: '+member)
                        replacements[member]=data
                else:
                    if member not in NEW_CACHE_METADATA|WINTER_ADDED_UI and not member.startswith('assets/unified/defaults/scene-player/'):raise ValueError('Unreviewed new cache payload: '+member)
                    additions[member]=data
        for abi in PRODUCTION_ABIS:
            if bytes_sha(old.read(f'lib/{abi}/librrprender.so'))!=native['artifacts'][abi]['sha256']:raise ValueError('Old renderer binary differs from pinned2.1')
        if set(additions)&set(old.namelist()):raise ValueError('Renderer additions collide with base entries')
        for entry in old.infolist():
            if signature_file(entry.filename):continue
            if entry.filename in replacements:
                info=copy.copy(entry);info.compress_type=zipfile.ZIP_STORED
                out.writestr(info,replacements[entry.filename])
            else:raw_copy(old,out,entry)
        for name,data in additions.items():out.writestr(fixed_info(name),data)
    run(fresh,'zipalign.log',SDK['zipalign'],'-f','-P','16','4',unsigned,aligned)
    if not (PRIVATE/'russia-rp-unified.p12').is_file() or not (PRIVATE/'keystore.pass').is_file():
        raise ValueError('Existing private signing material is missing; will not generate or replace a key')
    run(fresh,'sign.log',SDK['java'],'-jar',SDK['apksigner_jar'],'sign','--ks',PRIVATE/'russia-rp-unified.p12',
        '--ks-pass','file:'+str(PRIVATE/'keystore.pass'),'--v4-signing-enabled','false','--out',signed,aligned)
    verification=run(fresh,'signature-verification.txt',SDK['java'],'-jar',SDK['apksigner_jar'],'verify','--verbose','--print-certs',signed)
    certificate=re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)',verification)
    if not certificate or certificate.group(1)!=CERTIFICATE_SHA256 or 'Verified using v2 scheme (APK Signature Scheme v2): true' not in verification:
        raise ValueError('APK v2/certificate verification failed')
    run(fresh,'alignment-verification.txt',SDK['zipalign'],'-c','-P','16','4',signed)
    preserved=[]
    with zipfile.ZipFile(BASE) as old,zipfile.ZipFile(signed) as result:
        if len(set(result.namelist()))!=len(result.namelist()) or result.testzip():raise ValueError('APK ZIP integrity failed')
        old_names={n for n in old.namelist() if not signature_file(n)}
        new_names={n for n in result.namelist() if not signature_file(n)}
        if new_names!=old_names|set(additions):raise ValueError('Unexpected APK member change')
        ui_names={name for name in old_names if name.startswith('assets/unified/ui/')}
        if len(ui_names)!=190:raise ValueError('Pinned2.1 UI entry count differs from reviewed190')
        for name in old_names-set(replacements):
            data=old.read(name)
            if data!=result.read(name):raise ValueError('Preserved entry changed: '+name)
            preserved.append({'path':name,'sha256':bytes_sha(data)})
        for name,data in additions.items():
            if result.read(name)!=data:raise ValueError('Renderer payload changed: '+name)
        final_ui={name for name in new_names if name.startswith('assets/unified/ui/')}
        if final_ui!=set(winter['uiSourceLock']):raise ValueError('Winter UI final inventory differs')
        for name,row in winter['uiSourceLock'].items():
            if bytes_sha(result.read(name))!=row['sha256']:raise ValueError('Winter UI final bytes differ')
        if any(n.startswith('lib/x86') for n in new_names-old_names):raise ValueError('Lab native ABI leaked into production APK')
        old_events=manifest_semantics(old.read('AndroidManifest.xml'));events=manifest_semantics(result.read('AndroidManifest.xml'))
        expected=copy.deepcopy(old_events)
        for event in expected:
            if event['tag']=='manifest':event['attributes']=[(ns,name,typ,VERSION if name=='versionName' else VERSION_CODE if name=='versionCode' else value) for ns,name,typ,value in event['attributes']]
        if events!=expected:raise ValueError('A donor manifest component changed unexpectedly')
    if validate_native()!=native or validate_shadows()!=shadows or validate_winter_ui()!=winter or input_lock(stub_jar)!=source_lock or sha(BASE)!=BASE_SHA256:
        raise ValueError('Sources/native artifacts/base changed during game build; discard and rebuild consistently')
    output=WORKSPACE/'outputs/RUSSIA-RP-2.2.0.apk'
    previous=BUILD/'build-report.json'
    if output.exists() and sha(output)!=sha(signed):
        if not previous.is_file() or json.loads(previous.read_text('utf8')).get('apkSHA256')!=sha(output):
            raise ValueError('Refusing to overwrite an unrelated existing 2.2.0 artifact')
    os.replace(signed,output)
    report={'version':VERSION,'versionCode':VERSION_CODE,'package':PACKAGE,'label':LABEL,'baseVersion':'2.1.0','baseSHA256':BASE_SHA256,
            'apk':str(output),'apkSHA256':sha(output),'apkBytes':output.stat().st_size,'certificateSHA256':CERTIFICATE_SHA256,
            'signatureV2Verified':True,'zipAlignment16KiBVerified':True,'buildDirectory':str(fresh),'sourceLock':source_lock,
            'nativeBuildLock':native,'shadowBuildLock':shadows,'newLibHashes':{abi:shadows['artifacts'][abi]['sha256'] for abi in PRODUCTION_ABIS},
            'preservedRendererLibHashes':{abi:native['artifacts'][abi]['sha256'] for abi in PRODUCTION_ABIS},
            'modifiedEntries':list(replacements),'addedEntries':{name:{'bytes':len(data),'sha256':bytes_sha(data)} for name,data in additions.items()},
            'strictAllPreserved':True,'preservedEntries':sorted(preserved,key=lambda x:x['path']),'sourceRaceCheckPassed':True,
            'JNIContract':JNI_CONTRACT,'shadowJNIContract':SHADOW_JNI_CONTRACT,'overlayClassDefinitions':definitions,'donorCompilationStubsPackaged':False,
            'donorGameAndMultiplayerUnchanged':True,'x86_64Packaged':False,'cacheWorldAndMetadataUnchanged':False,
            'experimentalLDRPostprocess':True,'phoneGameplayVerified':False,'actualGameFrameVerified':False,
            'winterUIBuildLock':winter,
            'uiPreservation':{'baseVersion':'2.1.0','uiBaseVersion':'2.0.7','all191WinterUIAssetsPreserved':len(final_ui)==191,'uiEntryCount':len(final_ui),'allOldRendererBinariesPreserved':True,
                              'sourceAssetFiles':sum(name.startswith('client/src/main/assets/') for name in source_lock),'canonicalJavaFiles':6,
                              'sourceSnapshotSHA256':source_lock['source-snapshot.json'],'allowedUIJavaChange':'CacheGate reviewed cache pins/recovery only'},
            'sceneModuleIncluded':True,'nativeSceneRuntimeVerified':False}
    (BUILD/'build-report.json').write_bytes(encode(report))
    print(json.dumps({key:report[key] for key in ('version','versionCode','package','apkSHA256','apkBytes','strictAllPreserved','x86_64Packaged','sourceRaceCheckPassed')},ensure_ascii=False))


if __name__=='__main__':main()
