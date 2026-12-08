"""Conservative static GOT-reference inventory, not a complete runtime write proof."""
from pathlib import Path
import hashlib,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
import audit_force as base
from audit_shadows import ELF,disassemble

def main():
 doc={'schema':'rrp-mp-mip-force-static-reference-research-v1','scope':'Inventory exact static ADRP/LDR and Thumb literal/add-PC references to the exported MP force flag GOT. No hooks or executable changes.','completeRuntimeWriteClosureProven':False,'limits':['Conservative straight-line address recognizer; aliases, indirect lookup, private trampolines, unusual address construction and runtime patches can evade it.','This inventory does not establish flag value after startup/settings, dynamic interposition order or actual Game mip sampling.'],'ABIs':{}}
 with zipfile.ZipFile(base.W/'outputs/RUSSIA-RP-2.4.0.apk') as z:
  for abi,pin in base.PINS.items():
   data=z.read('lib/'+abi+'/libmultiplayer.so');assert base.sha(data)==pin;e=ELF(data);slots=[]
   for s in e.sections:
    if s['type'] not in (4,9):continue
    for pos in range(s['offset'],s['offset']+s['size'],s['entsize']):
     addr,info=struct.unpack_from('<QQ' if e.bits==64 else '<II',data,pos);index=info>>(32 if e.bits==64 else 8)
     if index<len(e.symbols) and e.symbols[index]['name']==base.FLAG:slots.append(addr)
   assert slots,'Exported force flag relocation absent'
   functions={}
   for s in e.symbols:
    if s['section'] and s['type']==2 and s['size']:functions.setdefault((s['address'],s['size']),[]).append(s['name'])
   refs=[]
   for (addr,count),names in functions.items():
    try:ins=disassemble(e,{'address':addr,'size':count})
    except ValueError:continue
    for i,x in enumerate(ins):
     if e.bits==64 and x['op']=='adrp':
      match=re.fullmatch(r'(x\d+), #0x([0-9a-f]+)',x['args'])
      if not match:continue
      reg,page=match[1],int(match[2],16)
      for j in range(i+1,min(i+5,len(ins))):
       y=ins[j];load=re.fullmatch(r'(x\d+), \['+reg+r'(?:, #0x([0-9a-f]+))?\]',y['args'])
       if y['op']=='ldr' and load and page+int(load[2]or'0',16) in slots:
        refs.append({'symbols':names,'addressOrigin':x['address'],'GOTload':y['address'],'slot':hex(page+int(load[2]or'0',16)),'instructions':ins[max(0,i-2):min(len(ins),j+10)]})
     elif e.bits==32 and x['op'] in ('ldr','ldr.w'):
      match=re.fullmatch(r'(r\d+|ip|lr), \[pc, #0x([0-9a-f]+)\]',x['args'])
      if not match:continue
      reg=match[1];pc=int(x['address'],16);literal=((pc+4)&~3)+int(match[2],16)
      try:value=struct.unpack('<I',e.bytes(literal,4))[0]
      except ValueError:continue
      for j in range(i+1,min(i+5,len(ins))):
       y=ins[j]
       if y['op'] in ('add','add.w') and y['args']==reg+', pc':
        slot=(value+int(y['address'],16)+4)&0xffffffff
        if slot in slots:refs.append({'symbols':names,'addressOrigin':x['address'],'literalAddress':hex(literal),'GOTaddress':y['address'],'slot':hex(slot),'instructions':ins[max(0,i-2):min(len(ins),j+10)]})
   doc['ABIs'][abi]={'multiplayerSHA256':pin,'flagAddress':hex(e.by_name[base.FLAG]['address']),'GOTslots':list(map(hex,slots)),'recognizedReferences':refs,'candidateCount':len(refs)}
 doc['sourceSHA256']=base.sha(Path(__file__).read_bytes())
 out=Path(__file__).with_name('mip-force-static-refs.json');out.write_text(json.dumps(doc,indent=2)+'\n')
 print(json.dumps({'file':str(out),'sha256':base.sha(out.read_bytes()),'referenceCounts':{abi:a['candidateCount']for abi,a in doc['ABIs'].items()},'completeRuntimeWriteClosureProven':False}),flush=True)
if __name__=='__main__':main()
