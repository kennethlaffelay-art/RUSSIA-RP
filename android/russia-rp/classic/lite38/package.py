"""Keep executable code in a universal APK. Publish large, verified assets as data packs."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
from tempfile import TemporaryDirectory
import hashlib
import re
import struct
import subprocess
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'branding'))
from android_xml import Doc

BASE_SIGNED='837d7f8c35842e2169b5b2ac28d8b0e8ec342180ebe50330fa3ab7fdafb2d692'
BASE_UNSIGNED='b1ae0af77885f0b17dadd5ff112df300942c3771a49d33a3b05adcb15f082fda'
PREFIX='assets/graphics64/'
INDEX='assets/classic38/packs.tsv'
DATE=(2026,1,1,0,0,0)

def sha(path):
    with path.open('rb') as source: return hashlib.file_digest(source,'sha256').hexdigest()

def external(entry):
    name=entry.filename
    if name.startswith(PREFIX) and name[len(PREFIX):] not in ('index.tsv','tones.bin'):
        return 'graphics'
    if name.startswith('assets/weik-defaults/') and entry.file_size>65536:
        return 'defaults'
    return None

def put(archive,name,data,compression):
    info=ZipInfo(name,DATE);info.compress_type=compression
    if compression==ZIP_STORED:
        padding=(-(archive.fp.tell()+34+len(name.encode())))%4
        info.extra=struct.pack('<HH',0xbeef,padding)+bytes(padding)
    archive.writestr(info,data,compresslevel=9)

def packs(source,out):
    groups={k:[] for k in ('graphics','defaults')}
    for entry in source.infolist():
        group=external(entry)
        if group: groups[group].append(entry)
    header=[];members=[]
    for group,entries in groups.items():
        path=out/(group+'.zip')
        with ZipFile(path,'w') as archive:
            for entry in sorted(entries,key=lambda e:e.filename):
                put(archive,entry.filename,source.read(entry),ZIP_DEFLATED)
                members.append(f'F\t{group}\t{entry.file_size}\t{entry.filename}')
        checksum=sha(path)
        header.append(f'P\t{group}\t{checksum}\t{path.stat().st_size}')
        path.rename(out/f'{group}-{checksum}.zip')
    return ('\n'.join(header+members)+'\n').encode()

def compile_dex(source,name,jar,folder):
    folder.mkdir()
    with ZipFile(folder/'input.apk','w') as seed:
        for n in ('AndroidManifest.xml','resources.arsc'):seed.writestr(n,source.read(n))
        seed.writestr('classes.dex',source.read(name))
    args=['java','-Xmx1300m','-jar',str(jar)]
    decoded=folder/'decoded'
    subprocess.run([*args,'d','-r','-j','2',str(folder/'input.apk'),'-o',str(decoded)],check=True)
    if name=='classes10.dex':
        directory=decoded/'smali/blackrussia/online'
        for target,count in [('LocalWorld',1),('LocalWorld$Catalog',1),('GraphicsPack',2)]:
            path=directory/(target+'.smali')
            s=path.read_text()
            s,n=re.subn(r'(new-instance \w+, |invoke-direct \{[^}]+\}, )Ljava/util/zip/ZipFile;(?=(?:-><init>\(Ljava/io/File;\)V)?\s*$)',r'\1Lblackrussia/online/ResourceZip;',s,flags=re.M)
            assert n==count*2,(path,n)
            if target=='LocalWorld':
                scan=s.index('.method static declared-synchronized scan(')
                start=s.index('    :try_start_0\n',scan)+len('    :try_start_0\n')
                s=s[:start]+'    invoke-static {p0, p1}, Lblackrussia/online/ResourceZip;->bind(Landroid/content/Context;Lblackrussia/online/LocalWorld$Progress;)V\n\n'+s[start:]
            path.write_text(s)
    elif name=='classes3.dex':
        p=next(decoded.rglob('com/wn/blackrussia/BuildConfig.smali'))
        old=p.read_text();assert 'VERSION_CODE:I = 0x4d' in old
        p.write_text(old.replace('VERSION_CODE:I = 0x4d','VERSION_CODE:I = 0x4e'))
    subprocess.run([*args,'b','-j','2',str(decoded),'-o',str(folder/'patched.apk')],check=True)
    with ZipFile(folder/'patched.apk') as apk:return apk.read('classes.dex')

def bump(data):
    if b'1.7.37' not in data:return data
    data=bytearray(data.replace(b'1.7.37',b'1.7.38'))
    data[12:32]=hashlib.sha1(data[32:]).digest()
    struct.pack_into('<I',data,8,zlib.adler32(data[12:])&0xffffffff)
    return data

def build(base,tool,runtime,out):
    assert sha(base) in (BASE_SIGNED,BASE_UNSIGNED)
    assert sha(tool)=='56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db'
    out.mkdir(parents=True,exist_ok=True)
    with ZipFile(base) as src,TemporaryDirectory() as tmp:
        index=packs(src,out)
        doc=Doc(src.read('AndroidManifest.xml'));root=doc.elements()[0]
        assert root.get('versionCode')==77
        root.set('versionCode',16,78);root.set('versionName',3,doc.pool.add('1.7.38'))
        app=next(e for e in doc.elements() if e.tag=='application')
        assert app.get('extractNativeLibs')==0
        app.set('extractNativeLibs',18,0xffffffff)
        changed={'AndroidManifest.xml':doc.encode()}
        for name in ('classes3.dex','classes10.dex'):
            changed[name]=compile_dex(src,name,tool,Path(tmp)/name)
        assert 'classes14.dex' not in src.namelist()
        with ZipFile(out/'hd-unsigned.apk','w') as dest:
            for entry in src.infolist():
                n=entry.filename
                if external(entry) or re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:RSA|SF|DSA|EC))',n,re.I):continue
                data=changed[n] if n in changed else src.read(entry)
                if n.endswith('.dex'):data=bump(data)
                if n.endswith('/libmultiplayer.so'):data=data.replace(b'1.7.37',b'1.7.38')
                compression=ZIP_DEFLATED if n.startswith('lib/') else entry.compress_type
                put(dest,n,data,compression)
            put(dest,'classes14.dex',runtime.read_bytes(),ZIP_DEFLATED)
            put(dest,INDEX,index,ZIP_DEFLATED)
    size=(out/'hd-unsigned.apk').stat().st_size
    assert size+65536<=60000000,size
    print('Universal APK bytes',size,'Cache packs',index.decode().splitlines()[:2])

if __name__=='__main__': build(*(Path(p) for p in sys.argv[1:]))
