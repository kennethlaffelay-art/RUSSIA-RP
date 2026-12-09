"""Locate real per-record format examples in the frozen generation23 ETC-named bank."""
from pathlib import Path
import collections,hashlib,json,re,struct,zipfile
OUT=Path(__file__).resolve().parent;WS=OUT.parents[3]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 stage=WS/'work/engine-upgrade-20261208/assets/candidate-opaque/texdb/loader_skin'
 old=WS/'work/resource-import-20261207/models-audit/candidate-production-overlay/texdb/loader_skin'
 txt=old/'loader_skin.txt';toc=stage/'loader_skin.etc.toc';dat=stage/'loader_skin.etc.dat'
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:target={r['path']:r for r in json.loads(z.read('assets/unified/target-manifest.json'))['files']}
 pins={}
 for p,rel in ((txt,'texdb/loader_skin/loader_skin.txt'),(toc,'texdb/loader_skin/loader_skin.etc.toc'),(dat,'texdb/loader_skin/loader_skin.etc.dat')):
  assert p.stat().st_size==target[rel]['size'] and sha(p)==target[rel]['sha256'];pins[rel]={'local':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':target[rel]['sha256']}
 names=[m[1]for line in txt.read_text('cp1251').splitlines()if(m:=re.match(r'^"([^"\r\n]+)"',line))]
 words=struct.unpack('<'+'I'*(toc.stat().st_size//4),toc.read_bytes());assert len(words)==len(names)+1 and words[0]==dat.stat().st_size
 new={r['name']for r in json.loads((WS/'work/engine-upgrade-20261208/assets/candidate-report.json').read_text())['opaqueRecords']if r['variant']=='etc'}
 counts=collections.Counter();samples={}
 with dat.open('rb')as f:
  for index,(name,offset)in enumerate(zip(names,words[1:])):
   if offset==0xffffffff:continue
   assert offset+12<=words[0];f.seek(offset);header=f.read(12);key,fmt,w,h,size=struct.unpack('<HHHHI',header);assert offset+12+size<=words[0]
   counts[hex(fmt)]+=1;label=('new-'if name in new else'baseline-')+hex(fmt)
   if label not in samples:
    assert size<=16*1024**2;body=f.read(size);assert len(body)==size
    samples[label]={'path':dat.relative_to(WS).as_posix(),'index':index,'name':name,'recordOffset':offset,'recordBytes':12+size,'recordSHA256':hashlib.sha256(header+body).hexdigest(),'header12hex':header.hex(),'GLFormat':hex(fmt),'width':w,'height':h&0x7fff,'hasMips':bool(h&0x8000),'RLEHeaderHex':body[:4].hex()}
 report={'schema':'rrp-cache23-native-format-examples-v1','sourceFiles':pins,'bankSuffix':'etc','formatCounts':dict(counts),'newOpaqueNames':len(new),'samples':samples,'cacheMutated':False,'GLDriverOrGameExecuted':False,'limits':['Header-level format inventory and pinned record locations only; no native format fallback or driver support proof.']}
 dest=OUT/'native-format-samples.json';dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
