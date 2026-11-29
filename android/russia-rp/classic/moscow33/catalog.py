import struct, subprocess, re
from zipfile import ZipFile
from pathlib import Path
p=Path('catalog')
with ZipFile('stock.zip') as z, ZipFile('old.apk') as apk:
    (p/'world-files.txt').write_text('\n'.join(z.namelist()))
    for name in z.namelist():
        n=name.lower()
        if n.endswith('.ide') or n.endswith('paths.img') or n.endswith('nodes0.dat') or n.endswith('txd/txd.txt'):
            data=z.read(name)
            (p/name.replace('/','_')).write_bytes(data)
        if n.endswith('paths.img'):
            with z.open(name) as stream:
                h=stream.read(8)
                if h[:4]==b'VER2':
                    rows=[(a,b,c.rstrip(b'\0').decode('ascii',errors='replace')) for a,b,c in struct.iter_unpack('<II24s',stream.read(int.from_bytes(h[4:],'little')*32))]
                    print('Path entries',rows[:6])
    prefs=apk.read('assets/graphics64/index.tsv').decode().splitlines()
    (p/'graphics-files.txt').write_text('\n'.join(sorted({r.split('\t')[0] for r in prefs})))
    print('Relevant APK defaults', [n for n in apk.namelist() if 'assets/weik-defaults/' in n and any(k in n.lower() for k in ('path','handling','particle','lamp','light'))])
    (p/'badge.webp').write_bytes(apk.read('res/SJ.webp'))
    for lib in ('libGame.so','libmultiplayer.so'):
        Path(lib).write_bytes(apk.read('lib/arm64-v8a/'+lib))
        s=subprocess.check_output(['nm','-DC',lib]).decode()
        (p/(lib+'.txt')).write_text('\n'.join(x for x in s.splitlines() if any(t in x.lower() for t in ('headlight','headlamp','car light','lighton','pointlight','ground','vehiclelights','vehicleshadow','bikelight','motorbike','radarblip','textlabel','pickup'))))

with ZipFile('stock.zip') as world:
    for name in world.namelist():
        if name.lower().endswith('.ipl'):
            raw = world.read(name)
            (p/Path(name).name).write_bytes(raw)
            print('placements',name,len(raw),repr(raw[:95]))
    for name in ('gta3','txd'):
        for ext in ('txt','dxt.toc'):
            path=f'Weik/texdb/{name}/{name}.{ext}'
            (p/(name+'.'+ext)).write_bytes(world.read(path))
    prefix='Weik/texdb/gta3/gta3.'
    table=world.read(prefix+'dxt.toc')
    rows=[v for v in world.read(prefix+'txt').decode('latin1').splitlines() if v.startswith('"')]
    with world.open(prefix+'dxt.dat') as bank:
        for i,row in enumerate(rows,1):
            label=row.split('"')[1].lower()
            if re.fullmatch('radar[0-9]+',label):
                a,b=struct.unpack_from('<II',table,i*4)
                bank.seek(a)
                (p/(label+'.rec')).write_bytes(bank.read(b-a))
print('IPL catalogs and original cartography extracted')
