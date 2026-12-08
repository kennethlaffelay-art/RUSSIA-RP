"""Describe exact Windows-produced ELF section bytes without changing binaries."""
from pathlib import Path
import hashlib,json,struct
OUT=Path(__file__).resolve().parent;R=OUT.parents[1]
EXPECTED={'armeabi-v7a':'0cd592661468b0830176f404b3b37b00dc7fdae4d7a08f323db0977d25bd48fc','arm64-v8a':'164efab5dceac513c5220213ee0e67dc899eb82c4b8b3a4f5eeb9aef23f86c40'}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 result={'schema':'rrp-native243-section-baseline-v1','ABIs':{}}
 for abi,pin in EXPECTED.items():
  raw=(R/'build/scene'/abi/'librrpshadows.so').read_bytes();assert sha(raw)==pin and raw[:4]==b'\x7fELF' and raw[5]==1
  is64=raw[4]==2;fmt='<16sHHIQQQIHHHHHH'if is64 else'<16sHHIIIIIHHHHHH';h=struct.unpack_from(fmt,raw)
  off,entry,count,strings=h[6],h[11],h[12],h[13];sfmt='<IIQQQQIIQQ'if is64 else'<IIIIIIIIII'
  assert entry==struct.calcsize(sfmt) and count<1024 and off+entry*count<=len(raw)
  rows=[struct.unpack_from(sfmt,raw,off+i*entry)for i in range(count)];s=rows[strings];table=raw[s[4]:s[4]+s[5]];sections=[];comment=''
  for i,s in enumerate(rows):
   assert s[0]<len(table);end=table.index(0,s[0]);name=table[s[0]:end].decode('ascii');data=raw[s[4]:s[4]+s[5]]if s[1]!=8 else None
   if data is not None:assert len(data)==s[5]
   sections.append({'index':i,'name':name,'type':s[1],'flags':s[2],'address':s[3],'offset':s[4],'size':s[5],'sha256':sha(data)if data is not None else None})
   if name=='.comment':comment=data.decode('utf8')
  result['ABIs'][abi]={'sha256':pin,'bytes':len(raw),'sections':sections,'comment':comment}
 (OUT/'windows-sections.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'ABIs':list(result['ABIs']),'profileSHA256':sha((OUT/'windows-sections.json').read_bytes())}))
if __name__=='__main__':main()
