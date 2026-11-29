"""Rebuild Classic 9 from its verified release while retaining Android resource IDs and APK alignment."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo
from ui import Doc, HERE, replacements

RELEASE = '6cac594be81881ed54bb7c9bd808385a6b5e0ad6f4c5ce3a4ab1ad51c0836068'
APKTOOL = '56d59c524fc764263ba8d345754d8daf55b1887818b15cd3b594f555d249e2db'
VERSION = '1.7.32-Classic.9'
CODE = 72


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def once(s,before,after):
    if s.count(before)!=1:
        raise ValueError('Unexpected source for '+before[:65])
    return s.replace(before,after)


def edit_smali(root):
    cfg = root/'smali_classes3/com/wn/blackrussia/BuildConfig.smali'
    cfg.write_text(once(once(cfg.read_text(),'VERSION_CODE:I = 0x47','VERSION_CODE:I = 0x48'),
                        '"1.7.31-Classic.9"', '"'+VERSION+'"'))
    game=root/'smali_classes3/com/wn/blackrussia/game/Multiplayer.smali'
    s=game.read_text()
    begin=s.index('.method public onCreate(Landroid/os/Bundle;)V')
    end=s.index('.end method',begin)
    method=s[begin:end]
    anchor='    return-void\n\n    :catch_0'
    method=once(method,anchor,'    invoke-static {p0}, Lcom/russiarp/map/ClassicOverlay;->attach(Landroid/app/Activity;)V\n\n'+anchor)
    s=s[:begin]+method+s[end:]
    begin=s.index('.method private hideLoadingScreen()V')
    end=s.index('.end method',begin)
    method=once(s[begin:end],'    return-void','    invoke-static {p0}, Lcom/russiarp/map/ClassicOverlay;->worldReady(Landroid/app/Activity;)V\n\n    return-void')
    s=s[:begin]+method+s[end:]
    game.write_text(s)
    path=root/'smali_classes11/com/russiarp/ui/ServerMark.smali'
    s=once(path.read_text(),'const v2, 0x7f070197','const v2, 0x7f0701a7')
    start=s.index('.method protected onDraw(Landroid/graphics/Canvas;)V')
    end=s.index('.end method',start)
    s=s[:start]+'''.method protected onDraw(Landroid/graphics/Canvas;)V
    .locals 5
    iget-boolean v0, p0, Lcom/russiarp/ui/ServerMark;->server:Z
    if-eqz v0, :fallback
    iget-object v0, p0, Lcom/russiarp/ui/ServerMark;->crest:Landroid/graphics/Bitmap;
    if-eqz v0, :fallback
    invoke-virtual {p0}, Landroid/view/View;->getWidth()I
    move-result v1
    int-to-float v1, v1
    invoke-virtual {p0}, Landroid/view/View;->getHeight()I
    move-result v2
    int-to-float v2, v2
    iget-object v3, p0, Lcom/russiarp/ui/ServerMark;->crestBox:Landroid/graphics/RectF;
    const/4 v4, 0x0
    invoke-virtual {v3, v4, v4, v1, v2}, Landroid/graphics/RectF;->set(FFFF)V
    iget-object v1, p0, Lcom/russiarp/ui/ServerMark;->crestPaint:Landroid/graphics/Paint;
    invoke-virtual {p1, v0, v4, v3, v1}, Landroid/graphics/Canvas;->drawBitmap(Landroid/graphics/Bitmap;Landroid/graphics/Rect;Landroid/graphics/RectF;Landroid/graphics/Paint;)V
    return-void
    :fallback
    invoke-super {p0, p1}, Landroid/widget/ImageView;->onDraw(Landroid/graphics/Canvas;)V
    return-void
'''+s[end:]
    path.write_text(s)


def pack(base, cache, tools, output):
    if sha(base)!=RELEASE or sha(tools/'apktool.jar')!=APKTOOL: raise ValueError('Incorrect Classic 9 or Apktool input')
    with ZipFile(base) as apk, TemporaryDirectory(dir=output.parent) as td:
        temp=Path(td).resolve()
        seed=temp/'mini.apk'
        with ZipFile(seed,'w') as z:
            for n in ['AndroidManifest.xml','resources.arsc','classes3.dex','classes11.dex']:
                z.writestr(n,apk.read(n))
            z.writestr('classes.dex',apk.read('classes2.dex'))
        cmd=['java','-Xmx1500m','-jar',str((tools/'apktool.jar').resolve())]
        decoded=temp/'decoded'
        subprocess.run([*cmd,'d','-r','-j','2',str(seed),'-o',str(decoded)],check=True)
        edit_smali(decoded)
        subprocess.run([*cmd,'b','-j','2',str(decoded),'-o',str(temp/'dex.apk')],check=True)
        files=replacements(apk)
        for parent in (HERE/'assets',cache/'assets'):
            for p in sorted(parent.rglob('*')):
                if p.is_file(): files['assets/'+p.relative_to(parent).as_posix()]=p.read_bytes()
        with ZipFile(temp/'dex.apk') as compiled:
            for n in ('classes3.dex','classes11.dex'): files[n]=compiled.read(n)
        files['classes12.dex']=(tools/'dex/classes.dex').read_bytes()
        for abi in ('arm64-v8a','armeabi-v7a'):
            n='lib/'+abi+'/librrpclassicmap.so'
            files[n]=(tools/n).read_bytes()
        doc=Doc(apk.read('AndroidManifest.xml'))
        manifest=doc.elements()[0]
        if manifest.get('versionCode')!=71:raise ValueError('Unexpected versionCode')
        manifest.set('versionCode',16,CODE)
        manifest.set('versionName',3,doc.pool.add(VERSION))
        files['AndroidManifest.xml']=doc.encode()
        with ZipFile(temp/'output.apk','w') as out:
            def put(n,b,compression):
                entry=ZipInfo(n,(2026,1,1,0,0,0))
                entry.compress_type=compression
                if compression==0:
                    align=16384 if n.endswith('.so') else 4
                    pad=(-(out.fp.tell()+30+len(n.encode())+4))%align
                    entry.extra=struct.pack('<HH',0xbeef,pad)+bytes(pad)
                out.writestr(entry,b)
            for entry in apk.infolist():
                n=entry.filename
                if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(SF|RSA|EC|DSA))',n,re.I):continue
                raw=files.pop(n) if n in files else apk.read(n)
                if n.endswith('/libmultiplayer.so'):
                    message='{FFFFFF}Клиент {D68B60}RUSSIA RP{FFFFFF} запущен'.encode('cp1251')
                    new=('{D68B60}Клиент RUSSIA RP '+VERSION).encode('cp1251')
                    assert len(new)<=len(message)
                    raw=once(raw,message+b'\0',new.ljust(len(message),b'\0')+b'\0')
                    raw=once(raw,b'RUSSIA RP 1.7.31%.0s',b'RUSSIA RP 1.7.32%.0s')
                put(n,raw,entry.compress_type)
            for n,raw in sorted(files.items()):put(n,raw,0 if n.endswith('.so') else 8)
        with ZipFile(temp/'output.apk') as check:
            if check.testzip() is not None: raise ValueError('Damaged output')
        (temp/'output.apk').replace(output)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    for n in ('base','cache','tools','output'):a.add_argument(n,type=Path)
    args=a.parse_args()
    pack(args.base,args.cache,args.tools,args.output)
