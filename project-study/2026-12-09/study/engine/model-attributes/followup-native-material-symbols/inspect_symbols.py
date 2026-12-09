"""Passive ELF dynsym metadata from pinned current APK members, never dlopen.
Only selected material/MatFX symbol names and metadata are saved; no .so export.
"""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,re,struct,zipfile
OUT=Path(__file__).resolve().parent
AUDIT=OUT.parent
WS=AUDIT.parents[4]
PATTERN=re.compile(r'EnvMap|Envmap|Specular|specular|MatFX|MatFx|CustomCar|CarFX|CarFx|MaterialEffects|MaterialPlugin|ReflectionMaterial|SpecularMaterial')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):
 b=p.read_bytes();return {'path':p.relative_to(WS).as_posix(),'bytes':len(b),'sha256':sha(b)}
def symbols(data):
 assert data[:4]==b'\x7fELF'and data[5]==1
 bits=32 if data[4]==1 else 64 if data[4]==2 else 0;assert bits
 header=struct.unpack_from('<HHIIIIIHHHHHH'if bits==32 else'<HHIQQQIHHHHHH',data,16)
 machine=header[1];shoff=header[5];shent=header[10];nsh=header[11]
 fmt='<IIIIIIIIII'if bits==32 else'<IIQQQQIIQQ';need=struct.calcsize(fmt)
 assert shent>=need and nsh<10000 and shoff+shent*nsh<=len(data)
 sections=[struct.unpack_from(fmt,data,shoff+i*shent)for i in range(nsh)]
 out=[];dynsym_count=0
 for section in sections:
  if section[1]!=11:continue
  off,size,link,entry=section[4],section[5],section[6],section[9]
  assert 0<entry<=64 and off+size<=len(data)and link<nsh and size%entry==0
  st=sections[link];assert st[4]+st[5]<=len(data);strings=data[st[4]:st[4]+st[5]]
  for i in range(size//entry):
   pos=off+i*entry
   if bits==32:name,value,span,info,other,shndx=struct.unpack_from('<IIIBBH',data,pos)
   else:name,info,other,shndx,value,span=struct.unpack_from('<IBBHQQ',data,pos)
   assert name<len(strings);end=strings.find(b'\0',name);assert end>=name
   text=strings[name:end].decode('utf8');dynsym_count+=1
   if PATTERN.search(text):
    out.append({'name':text,'defined':shndx!=0,'symbolType':info&15,'binding':info>>4,
                'visibility':other&3,'declaredBytes':span})
 return {'ELFbits':bits,'machine':machine,'dynsymEntries':dynsym_count,'matches':out}
def main():
 cachefile=WS/'work/project-study-20261209/study/cache/evidence.json'
 cache=json.loads(cachefile.read_text('utf8'));apk=WS/cache['APK']['path'];rows=[]
 with zipfile.ZipFile(apk)as z:
  for abi,libs in cache['nativeLibraries'].items():
   for library,pin in libs.items():
    member=f'lib/{abi}/{library}';assert z.getinfo(member).file_size<16*1024**2
    data=z.read(member);assert len(data)==pin['bytes']and sha(data)==pin['sha256']
    result=symbols(data)
    rows.append({'APKMember':member,'bytes':len(data),'sha256':sha(data),'freshMemberHashMatchedCurrentCacheEvidence':True,**result})
 summary=[{'APKMember':r['APKMember'],'ELFbits':r['ELFbits'],'machine':r['machine'],
           'matchingMaterialSymbols':len(r['matches']),'matchingDefinedFunctions':sum(x['defined']and x['symbolType']==2 for x in r['matches'])}for r in rows]
 result={'schema':'rrp-current-apk-passive-material-symbol-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'status':'passive_symbols_only','APK':dict(cache['APK'],wholeAPKHashInherited=True),'sourceCacheEvidence':bind(cachefile),
  'libraries':rows,'summary':summary,
  'limits':['ELF bytes read only as ZIP member data; no dlopen, entrypoint, project native plugin, Game, VM, emulator or GPU execution.',
    'Symbol existence does not establish registration, invocation, current model pass selection, parameter meaning, shader ABI or rendered result.',
    'This inventory itself reads only ELF headers/dynsym; separate bounded consumer-call witness is kept in its own report. No address/offset inventory or binary export.',
    'Only current pinned Game/MP members inspected; reVC singleplayer renderer not assumed equivalent.']}
 (OUT/'symbols-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(summary))
if __name__=='__main__':main()
