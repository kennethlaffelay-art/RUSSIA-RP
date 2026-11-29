"""Build content-addressed graphics changes against both supported Classic cache origins."""
import argparse
import bisect
import ctypes
import subprocess
import tempfile
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

from PIL import Image, ImageDraw
from daylight import colour, sky, timecycle
from materials import dimensions, encode, family, paint, unpack
from navigation import atlas, SIDE

PREFIX='assets/graphics64/'
BANKS=('gta3','loader_car','loader_skin','txd','samp','gta_int')
def digest(data): return hashlib.sha256(data).hexdigest()

class Pack:
    def __init__(self,apk,world,out):
        self.apk,self.world,self.out=apk,world,out
        self.graphics=out/PREFIX
        (self.graphics/'tiles').mkdir(parents=True,exist_ok=True)
        self.native_dir=tempfile.TemporaryDirectory()
        lib=Path(self.native_dir.name)/'tones.so'
        subprocess.run(['cc','-O2','-fPIC','-shared',str(Path(__file__).with_name('legacy_tones.c')),'-o',str(lib)],check=True)
        self.recolor=ctypes.CDLL(str(lib)).recolor
        self.recolor.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint,ctypes.c_uint,ctypes.c_void_p]
        self.tones=apk.read(PREFIX+'tones.bin')
        assert len(self.tones)==131072
        self.original=[l.split('\t') for l in apk.read(PREFIX+'index.tsv').decode().splitlines()]
        self.extra={};self.metrics=Counter();self.seen={};self.examples={}
        self.endpoints={};self.thumbnails=set()
        self.manifests=[json.loads(apk.read(n))['files'] for n in ('assets/classic/weik-stock.json','assets/json/weik-cache.json')]
    def base(self,name,manifest):
        raw=(self.world/name).read_bytes()
        def ranges(data,delta):
            if delta.startswith(b'RRG2'):
                count=struct.unpack_from('>I',delta,4)[0]
                data=bytearray(data)
                storage=(ctypes.c_char*len(data)).from_buffer(data)
                for begin,end,stride,marker in struct.iter_unpack('>IIBB',delta[8:8+10*count]):
                    assert begin<end<=len(data)
                    if not self.recolor(ctypes.byref(storage,begin),end-begin,stride,marker,self.tones):
                        raise ValueError(('invalid RRG2 blocks',name))
                delta=delta[8+10*count:]
            magic,size,count=struct.unpack_from('>4sQI',delta);assert magic==b'WS14' and size==len(data)
            data=bytearray(data);pos=16
            for _ in range(count):
                at,n=struct.unpack_from('>QI',delta,pos);pos+=12
                if at+n>size or pos+n>len(delta): raise ValueError(name)
                data[at:at+n]=delta[pos:pos+n];pos+=n
            assert pos==len(delta)
            return data
        if digest(raw)!=manifest[name][0]:
            p='assets/weik-defaults/'+name
            raw=self.apk.read(p) if p in self.apk.NameToInfo else ranges(raw,self.apk.read(p+'.patch'))
        assert digest(raw)==manifest[name][0],name
        for _ in range(12):
            h=digest(raw)
            row=next((r for r in self.original if r[0]==name and r[1]==h and (len(r)==7 or r[7]==manifest[name[:-3]+'dat'][0])),None)
            if row is None:return raw
            method,payload=row[5:7]
            data=self.apk.read(PREFIX+payload)
            if method=='F':raw=data
            elif method=='P':raw=ranges(raw,data)
            elif method=='B':
                out=BytesIO();start=0
                for off,old,new,sha in struct.iter_unpack('>QII32s',data[16:]):
                    out.write(memoryview(raw)[start:off]);v=self.apk.read(PREFIX+'tiles/'+sha.hex())
                    assert len(v)==new;out.write(v);start=off+old
                out.write(memoryview(raw)[start:]);raw=out.getvalue()
            else:raise ValueError((name,method))
            assert digest(raw)==row[3],name
        raise ValueError('Cyclic source index')
    def transition(self,name,oldhash,oldsize,newhash,newsize,method,body,guard=None):
        if oldhash==newhash:return
        path='winter37-'+digest(body)+'.bin'
        if not (self.graphics/path).exists():(self.graphics/path).write_bytes(body)
        row=[name,oldhash,str(oldsize),newhash,str(newsize),method,path]
        if guard:row.append(guard)
        previous=self.extra.setdefault((name,oldhash,guard),row)
        if previous!=row:raise ValueError('Ambiguous cache path: '+name)
        self.endpoints.setdefault(name,set()).add(newhash)
    def file(self,name,before,after,guard=None):
        self.transition(name,digest(before),len(before),digest(after),len(after),'F',after,guard)
    def build_bank(self,bank,fmt,manifest,map_image):
        path='texdb/'+bank+'/'+bank+'.'
        name=path+fmt+'.dat'
        data=self.base(name,manifest);toc=self.base(path+fmt+'.toc',manifest)
        text=self.base(path+'txt',manifest)
        entries=struct.unpack('<'+'I'*(len(toc)//4),toc)
        assert entries[0]==len(data)
        lines=text.splitlines(keepends=True);catalog=[i for i,l in enumerate(lines) if l.startswith(b'"')]
        assert len(entries)==len(catalog)+1
        limits=sorted(set(x for x in entries if x!=0xffffffff))
        ends=dict(zip(limits,limits[1:]))
        changes={};replacements={};thumb_edits={}
        thumbname=path+fmt+'.tmb'
        thumb=self.base(thumbname,manifest) if thumbname in manifest else None
        # Some stock texture indexes omit thumbs from validation, but the loader still streams them.
        if thumb is None and (self.world/thumbname).is_file():thumb=(self.world/thumbname).read_bytes()
        thumbout=bytearray(thumb) if thumb else None
        cursor=0
        for ix,ln in enumerate(catalog,1):
            line=lines[ln];label=line.split(b'"')[1].decode('latin1').lower()
            if b'affiliate=' in line:continue
            toff=None
            if thumb:
                if cursor+16>len(thumb):raise ValueError(('thumbnail table',bank,label))
                _,tw,th,n,tm=struct.unpack_from('<IHHII',thumb,cursor)
                toff=cursor;cursor+=n+12
            at=entries[ix]
            if at not in ends:continue
            raw=data[at:ends[at]]
            if len(raw)<16:continue
            radar=re.fullmatch(r'radar(\d+)',label) if bank=='gta3' else None
            kind='radar' if radar else family(bank,label)
            if not kind:continue
            tag,w,h,_,_=struct.unpack_from('<IHHII',raw);size=(w&32767,h&32767)
            if not radar and max(size)>1024:continue
            # Prioritize low-resolution skins and accessories. Preserve large source artwork.
            if kind=='skin' and max(size)>128 and not re.search(r'face|bomber|hood|fsbagent|winter|wint|kurtka|jbib|downcoat',label):continue
            if kind=='object' and max(size)>128:continue
            if kind=='vehicle' and max(size)>512:continue
            key=(kind,label,digest(raw))
            if key not in self.seen:
                decoded=unpack(raw)
                if decoded is None:
                    self.metrics['unsupported:'+bank+':'+kind]+=1;continue
                im,mips=decoded
                if radar:
                    tile=int(radar[1]);x=tile%12*SIDE;y=tile//12*SIDE
                    final=map_image.crop((x,y,x+SIDE,y+SIDE)).convert('RGBA')
                else:final=paint(im,kind,label)
                new=encode(final,raw,mips);sha=digest(new)
                tilepath=self.graphics/'tiles'/sha
                if not tilepath.exists():tilepath.write_bytes(new)
                if toff is not None:
                    preview=final.resize((tw,th),Image.Resampling.BOX).convert('RGBA').tobytes()
                else:preview=None
                self.seen[key]=(sha,len(new),final.size,preview)
                self.metrics[kind]+=1
                if final.size!=im.size:self.metrics['enlarged:'+kind]+=1
                if kind not in self.examples and kind!='radar' and max(size)>=96:
                    self.examples[kind]=(im.resize((160,160)).convert('RGB'),final.resize((160,160)).convert('RGB'),label)
            sha,length,size1,preview=self.seen[key]
            if len(raw)==length and digest(raw)==sha:continue
            changes[at]=(len(raw),length,sha)
            if size1!=size:
                if b'width=' not in line or b'height=' not in line:raise ValueError((bank,label,'missing dimensions'))
                replacements[label]=size1
            if thumbout is not None and preview is not None and tm==0 and n-4==tw*th*4 and len(preview)==tw*th*4:
                thumbout[toff+16:toff+n+12]=preview
        if thumb:assert cursor==len(thumb),(bank,cursor,len(thumb))
        for ln in catalog:
            l=lines[ln];key=l.split(b'"')[1].decode('latin1').lower()
            if b'affiliate=' in l:
                match=re.search(rb'affiliate="?([^"\s]+)',l)
                if match:key=match[1].decode('latin1').lower()
            if key in replacements:
                w,h=replacements[key]
                l=re.sub(rb'\bwidth=\d+',b'width='+str(w).encode(),l)
                lines[ln]=re.sub(rb'\bheight=\d+',b'height='+str(h).encode(),l)
        if not changes:return
        md=hashlib.sha256();cursor=0;shift=0;stops=[];shifts=[0]
        desc=bytearray(struct.pack('>4sQI',b'HDR2',len(data),len(changes)))
        for at,(old,new,sha) in sorted(changes.items()):
            md.update(memoryview(data)[cursor:at]);md.update((self.graphics/'tiles'/sha).read_bytes());cursor=at+old
            desc.extend(struct.pack('>QII32s',at,old,new,bytes.fromhex(sha)))
            shift+=new-old;stops.append(cursor);shifts.append(shift)
        md.update(memoryview(data)[cursor:])
        newtoc=b''.join(struct.pack('<I',v if v==0xffffffff else v+shifts[bisect.bisect_right(stops,v)]) for v in entries)
        self.transition(name,digest(data),len(data),md.hexdigest(),len(data)+shift,'B',desc)
        self.file(path+fmt+'.toc',toc,newtoc,manifest[name][0])
        self.file(path+'txt',text,b''.join(lines))
        if thumbout is not None and (thumbname,digest(thumb)) not in self.thumbnails:
            # A shared thumbnail input serves both origins. Keep the canonical artwork
            # from the first variant while each full-resolution bank retains its own UVs.
            self.file(thumbname,thumb,thumbout)
            self.thumbnails.add((thumbname,digest(thumb)))
        print(bank,fmt,len(changes),'records, additional bytes',shift,flush=True)
    def run(self):
        g=self.world/'texdb/gta3'
        map_image=atlas((g/'gta3.txt').read_bytes(),(g/'gta3.dxt.toc').read_bytes(),(g/'gta3.dxt.dat').read_bytes())
        for manifest in self.manifests:
            for bank in BANKS:
                for fmt in (('dxt','etc') if bank=='loader_skin' else ('dxt',)):
                    self.build_bank(bank,fmt,manifest,map_image)
            for phase in ['Rasv','Day','Zakat','Nght']:
                for suffix in ('','_blur'):
                    n=f'loader/BR_Nebo_{phase}{suffix}.png';old=self.base(n,manifest);self.file(n,old,sky(old,phase))
            for n,fn in [('data/timecyc.dat',timecycle),('data/colorcycle.dat',colour)]:
                old=self.base(n,manifest);self.file(n,old,fn(old))
        (self.graphics/'index.tsv').write_text('\n'.join('\t'.join(r) for r in [*self.original,*self.extra.values()])+'\n')
        (self.out/'verified-endpoints.json').write_text(json.dumps({k:sorted(v) for k,v in self.endpoints.items()},indent=2))
        (self.out/'materials.json').write_text(json.dumps(self.metrics,indent=2))
        map_image.thumbnail((1200,1200));map_image.save(self.out/'map.jpg',quality=94)
        sheet=Image.new('RGB',(480,180*len(self.examples)),(27,29,36));pen=ImageDraw.Draw(sheet)
        for i,(kind,(old,new,label)) in enumerate(self.examples.items()):
            y=180*i;sheet.paste(old,(0,y+17));sheet.paste(new,(166,y+17));pen.text((4,y),f'{kind}   {label}   1.7.36 / HD')
        sheet.save(self.out/'materials.jpg',quality=92)
        print(self.metrics,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('apk',type=Path);parser.add_argument('world',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args()
    with ZipFile(a.apk) as z:Pack(z,a.world,a.output).run()
