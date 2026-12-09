"""Append-only caller/vtable data and file-backed executable-tail evidence."""
import importlib.util,json,struct,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_inventory',OUT/'inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def main():
 with zipfile.ZipFile(b.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in b.PINS.items():
   data=z.read('lib/'+abi+'/libGame.so');assert b.sha(data)==pin;e=b.chain.base.audit.ELF(data)
   names=[x['name']for x in e.symbols if x['section']and x['type']==2 and any(t in x['name']for t in ('TexturingSet','TextureSetFilter','TextureSetAddress','TextureSetAniso','TextureSetMip'))]
   _,inv=b.chain.base.inventory(data,names)
   for f in inv['functions'].values():
    for c in f['calls']:c.pop('precedingInstructions',None)
   tail=[(0x8114ac,4,False),(0x811478,40,False),(0x811df4,160,False)]if e.bits==64 else[(0x65c9a4,20,True),(0x65d064,320,False)]
   rows=[]
   for addr,n,thumb in tail:
    rows.append({'address':hex(addr),'bytes':n,'Thumb':thumb,'sha256':b.sha(b.raw(data,addr,n)),'instructions':b.disasm(data,e.bits,addr,n,thumb)})
   u,_=b.chain.capture.machine(data);b.chain.finish_absolute_relocations(u,e,data)
   vtables={}
   for n in('_ZTV9RQTexture','_ZTV10ES2Texture'):
    if n in e.by_name:
     vs=e.by_name[n];ps=e.bits//8;vals=[struct.unpack('<Q'if ps==8 else'<I',bytes(u.mem_read(vs['address']+i*ps,ps)))[0]for i in range(vs['size']//ps)];vtables[n]=dict(address=hex(vs['address']),entries=[dict(index=i,offset=hex(i*ps),value=hex(v),symbol=next((x['name']for x in e.symbols if x['section']and x['address']==v),None))for i,v in enumerate(vals)])
   b.save('edges-'+abi+'.json',{'schema':'rrp-sampler-edge-addendum-v1','GameSHA256':pin,'functions':inv['functions'],'virtualTablesAfterELFRelocations':vtables,'legacyExecutableTail':rows,'directDynamicSymbolXrefs':b.xrefs(data,e,names),'samplerRelatedDataSymbols':[x for x in e.symbols if x['section']and x['type']==1 and any(t in x['name'].lower()for t in('aniso','filter','renderstate','mipmode','settings'))]})
if __name__=='__main__':main()
