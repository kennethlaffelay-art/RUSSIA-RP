"""Repackage the published client into a side-by-side HD edition with an isolated cache."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'branding'))
from android_xml import Doc
from render_scale import apply as apply_render_scale

SOURCE='3cda786e89c1e83c7664bc1dd1bb4f5b7510861998cb45b40230b8904e986453'
PACKAGE='com.russiarp.moshd9'
CACHE='RMHD'
LIBS={'arm64-v8a':('bca8828ee05ffff76ca8d796aebd06bbf520481ed674da01f0827032a469aa92',0x417158),
      'armeabi-v7a':('5b8c10d4a006cfdc03b9a2db92d791ffbcd1be9776d717e5baedc1a917c108fe',0x2fe32c)}

def manifest(data):
    doc=Doc(data)
    for i,s in enumerate(doc.pool.values):
        if s=='com.russiarp.moscow' or (s.startswith('com.russiarp.moscow.') and '.setup.' not in s):
            doc.pool.values[i]=s.replace('com.russiarp.moscow',PACKAGE,1)
    root=doc.elements()[0]
    assert root.get('versionCode')==76
    root.set('versionCode',16,77);root.set('versionName',3,doc.pool.add('1.7.37'))
    next(e for e in doc.elements() if e.tag=='application').set('label',3,doc.pool.add('RUSSIA RP · МОСКВА HD'))
    return doc.encode()

EDITS = (('RRM9',CACHE),('com.russiarp.moscow',PACKAGE),('1.7.36','1.7.37'),
         ('moscow-rp-v','moshd9-rp-v'),('moscow-update.json','moshd9-update.json'))

def dex_strings(data):
    count,table=struct.unpack_from('<II',data,56)
    for number in range(count):
        pos=struct.unpack_from('<I',data,table+4*number)[0]
        while data[pos]&128:pos+=1
        pos+=1
        yield data[pos:data.index(0,pos)]

def strings(data):
    out=data
    for old,new in EDITS:
        assert len(old)==len(new)
        out=out.replace(old.encode(),new.encode())
    if out==data:return data
    # ART requires string_ids in sorted UTF-16 order. For ASCII edits, ensure
    # that every affected pair which was ordered stays ordered.
    previous_old=previous_new=b''
    for old,new in zip(dex_strings(data),dex_strings(out)):
        if (old!=new or previous_old!=previous_new) and previous_old<old and previous_new>=new:
            raise ValueError('DEX edit needs string-pool reassembly')
        previous_old,previous_new=old,new
    out=bytearray(out);out[12:32]=hashlib.sha1(out[32:]).digest()
    struct.pack_into('<I',out,8,zlib.adler32(out[12:])&0xffffffff);return out

def compile_dex(apk,tool,work,name):
    assert hashlib.sha256(tool.read_bytes()).hexdigest()=='56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db'
    with ZipFile(work/'input.apk','w') as seed:
        for n in ['AndroidManifest.xml','resources.arsc']:seed.writestr(n,apk.read(n))
        seed.writestr('classes.dex',apk.read(name))
    args=['java','-Xmx1400m','-jar',str(tool)]
    dec=work/'decoded';subprocess.run([*args,'d','-r','-j','2',str(work/'input.apk'),'-o',str(dec)],check=True)
    if name=='classes3.dex':
        apply_render_scale(dec)
        p=next(dec.rglob('com/wn/blackrussia/BuildConfig.smali'));old=p.read_text()
        assert 'VERSION_CODE:I = 0x4c' in old
        p.write_text(old.replace('VERSION_CODE:I = 0x4c','VERSION_CODE:I = 0x4d'))
    for smali in dec.rglob('*.smali'):
        original=smali.read_text();changed=original
        for old,new in EDITS:changed=changed.replace(old,new)
        if changed!=original:smali.write_text(changed)
    subprocess.run([*args,'b','-j','2',str(dec),'-o',str(work/'config.apk')],check=True)
    with ZipFile(work/'config.apk') as z:return z.read('classes.dex')

def build(source,assets,apktool,dest):
    with source.open('rb') as s:assert hashlib.file_digest(s,'sha256').hexdigest()==SOURCE
    dest.parent.mkdir(exist_ok=True,parents=True)
    with ZipFile(source) as apk,TemporaryDirectory() as td,ZipFile(dest,'w',compression=8,compresslevel=5) as out:
        changed={'AndroidManifest.xml':manifest(apk.read('AndroidManifest.xml'))}
        for dex in ('classes3.dex','classes13.dex'):
            directory=Path(td)/dex;directory.mkdir()
            changed[dex]=compile_dex(apk,apktool,directory,dex)
        for abi,(expected,offset) in LIBS.items():
            name=f'lib/{abi}/libmultiplayer.so';data=apk.read(name);assert hashlib.sha256(data).hexdigest()==expected
            # CMirrors::RenderReflections compares elapsed game milliseconds to this writable setting.
            assert struct.unpack_from('<I',data,offset)[0]==50 and data.count(b'RRM9')==1
            raw=bytearray(data.replace(b'RRM9',CACHE.encode()).replace(b'1.7.36',b'1.7.37'))
            struct.pack_into('<I',raw,offset,16);changed[name]=raw
        def put(name,data,mode):
            entry=ZipInfo(name,(2026,1,1,0,0,0));entry.compress_type=mode
            if mode==0:
                alignment=16384 if name.endswith('.so') else 4
                pad=(-(out.fp.tell()+34+len(name.encode())))%alignment
                entry.extra=struct.pack('<HH',0xbeef,pad)+bytes(pad)
            out.writestr(entry,data,compresslevel=5)
        paths={p.relative_to(assets).as_posix():p for p in (assets/'assets').rglob('*') if p.is_file()}
        for item in apk.infolist():
            n=item.filename
            if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|SF|DSA|EC))',n,re.I):continue
            if n in paths:data=paths.pop(n).read_bytes()
            elif n in changed:data=changed.pop(n)
            elif n.endswith('.dex'):data=strings(apk.read(n))
            else:data=apk.read(n)
            put(n,data,item.compress_type)
        for n in sorted(paths):put(n,paths[n].read_bytes(),8)
        assert not changed

if __name__=='__main__':
    build(*(Path(v) for v in sys.argv[1:]))
