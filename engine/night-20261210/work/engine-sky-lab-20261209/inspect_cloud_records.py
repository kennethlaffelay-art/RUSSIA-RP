"""Read only four bounded authored records, never read/copy the whole DAT."""
from pathlib import Path
import hashlib,json,re,struct
R=Path(__file__).resolve().parent;W=R.parents[1]
F=W/'work/unified-launch-20261206/cache/materialized-g20-r2/texdb/txd'
NAMES={'cloud1','cloudmasked','cloudhigh','lunar'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 txt=(F/'txd.txt').read_bytes();toc=(F/'txd.dxt.toc').read_bytes();assert len(txt)<128*1024 and len(toc)<8192 and len(toc)%4==0
 rows=[]
 for line in txt.decode('ascii').splitlines():
  m=re.match(r'^"([^"\x00]+)"\s+(.*)',line)
  if m:rows.append((m.group(1),m.group(2)))
 words=struct.unpack('<'+'I'*(len(toc)//4),toc);dat=F/'txd.dxt.dat';assert words[0]==dat.stat().st_size and len(words)==len(rows)+1
 result=[]
 with dat.open('rb')as f:
  for index,(name,line)in enumerate(rows):
   if name not in NAMES:continue
   off=words[index+1];assert off!=0xffffffff and 0<=off<=dat.stat().st_size-16
   f.seek(off);header=f.read(12);key,fmt,w,hf,size=struct.unpack('<HHHHI',header);assert 4<=size<=1024*1024 and off+12+size<=dat.stat().st_size
   raw=header+f.read(size);assert len(raw)==12+size
   result.append({'name':name,'row':index,'metadata':line,'offset':off,'bytes':len(raw),'sha256':sha(raw),'key':key,'format':hex(fmt),'width':w,'height':hf&0x7fff,'hasMips':bool(hf&0x8000)})
 assert len(result)==4 and {r['name']for r in result}==NAMES
 report={'schema':'rrp-authored-cloud-record-inventory-v1','wholeDATRead':False,'originalCacheChanged':False,'bank':{'path':dat.relative_to(W).as_posix(),'bytes':dat.stat().st_size},'metadataSHA256':sha(txt),'tocSHA256':sha(toc),'rows':result}
 p=R/'cloud-records.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
