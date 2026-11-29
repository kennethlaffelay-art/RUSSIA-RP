"""Give the tested 1.7.38 client an independent install identity and update channel."""
import hashlib
from pathlib import Path
import struct
import sys
from zipfile import ZipFile
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from package import Doc, put, sha

BASE='7ca8df05558982b93b1b63dd122ad1deb47dc93dacbfb3683d79d7fd52a1200a'
OLD='com.russiarp.moshd9'
NEW='com.russiarp.moslt9'
EDITS=((OLD.encode(),NEW.encode()),(b'moshd9-rp-v',b'moslt9-rp-v'),
       (b'moshd9-update.json',b'moslt9-update.json'),(b'RMHD',b'RMLT'))

def manifest(raw):
    doc=Doc(raw)
    for i,value in enumerate(doc.pool.values):
        if value==OLD or value.startswith(OLD+'.'):
            doc.pool.values[i]=NEW+value[len(OLD):]
    app=next(e for e in doc.elements() if e.tag=='application')
    app.set('label',3,doc.pool.add('RUSSIA RP · МОСКВА Lite'))
    old=doc.pool.values.index('com.russiarp.moscow.setup.CacheImportActivity')
    launcher=next(e for e in doc.elements() if e.tag=='activity' and e.get('name')==old)
    launcher.set('name',3,doc.pool.add('com.russiarp.moscow.setup.LiteImportActivity'))
    return doc.encode()

def dex(raw):
    changed=raw
    for old,new in EDITS:
        assert len(old)==len(new)
        changed=changed.replace(old,new)
    if raw==changed:return raw
    count,table=struct.unpack_from('<II',raw,56)
    previous_before=previous_after=b''
    for i in range(count):
        start=struct.unpack_from('<I',raw,table+i*4)[0]
        while raw[start]&128:start+=1
        start+=1;end=raw.index(0,start)
        before,after=raw[start:end],changed[start:end]
        if before!=after or previous_before!=previous_after:
            assert previous_before>=before or previous_after<after,'DEX string order changed'
        previous_before,previous_after=before,after
    out=bytearray(changed)
    out[12:32]=hashlib.sha1(out[32:]).digest()
    struct.pack_into('<I',out,8,zlib.adler32(out[12:])&0xffffffff)
    return out

def build(base,importer,dest):
    assert sha(base)==BASE
    with ZipFile(base) as src,ZipFile(dest,'w') as target:
        for entry in src.infolist():
            name=entry.filename
            data=src.read(entry)
            if name=='AndroidManifest.xml':data=manifest(data)
            elif name=='classes13.dex':data=importer.read_bytes()
            elif name.endswith('.dex'):data=dex(data)
            elif name.startswith('lib/') or name=='assets/russia/inventory.html':
                data=data.replace(b'RMHD',b'RMLT')
            put(target,name,data,entry.compress_type)
    assert dest.stat().st_size+65536<=60000000

if __name__=='__main__':build(*(Path(arg) for arg in sys.argv[1:]))
