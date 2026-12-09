"""Sampler policy tables, exact mixed-mode tail boundaries and conservative refs."""
import importlib.util,json,re,struct,zipfile
from pathlib import Path
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('sampler_inputs2',OUT/'inspect_sampler.py');b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
def refs64(data,e,symbol):
 slots=set()
 for sec in e.sections:
  if sec['type']!=4:continue
  for off in range(sec['offset'],sec['offset']+sec['size'],24):
   dest,info,addend=struct.unpack_from('<QQq',data,off)
   if e.symbols[info>>32]['name']==symbol:slots.add(dest)
 rows=[]
 for fn in e.symbols:
  if not(fn['section']and fn['type']==2 and fn['size']):continue
  regs={}
  for ins in b.disasm(data,64,fn['address'],fn['size']):
   op,args=ins['op'],ins['args'];m=re.match(r'(x\d+), #(0x[0-9a-f]+)',args)
   if op=='adrp'and m:regs[m[1]]=int(m[2],16);continue
   m=re.fullmatch(r'(x\d+), \[(x\d+)(?:, #(0x[0-9a-f]+))?\]',args)
   if op=='ldr'and m and isinstance(regs.get(m[2]),int):
    addr=regs[m[2]]+(int(m[3],16)if m[3]else 0)
    if addr in slots:rows.append(dict(function=fn['name'],pc=ins['address'],GOTSlot=hex(addr),register=m[1]))
   first=re.match(r'(x\d+|w\d+),',args)
   if op in('bl','blr'):
    for i in range(19):regs.pop('x'+str(i),None)
   elif first and not op.startswith(('str','stp','cmp','tst')):regs.pop('x'+first[1][1:],None)
 return dict(symbol=symbol,GOTSlots=[hex(x)for x in sorted(slots)],references=rows,scope='Conservative direct ADRP+LDR GOT candidates in defined ARM64 dynamic function ranges; not branch-sensitive whole-program reachability.')
def main():
 report={'schema':'rrp-sampler-policy-static-v2','ABIs':{},'priorExplorationCorrection':'edges-armeabi-v7a.json legacyExecutableTail is exploratory and noncanonical: 65c9a4 mixes Thumb/ARM, and 65d064 was an unqualified range, not a sampler entry. This v2 records exact code modes and actual branch-selected gate. Other evidence in the earlier file remains data inventory, not runtime proof.'}
 with zipfile.ZipFile(b.WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in b.PINS.items():
   d=z.read('lib/'+abi+'/libGame.so');assert b.sha(d)==pin;e=b.chain.base.audit.ELF(d)
   tail=[(0x8114ac,4,False),(0x811478,40,False),(0x811df4,160,False)]if e.bits==64 else[(0x65c9a4,4,True),(0x65c9a8,4,False),(0x65c960,12,True),(0x65c970,12,True),(0x65c980,14,True),(0x65d538,168,False)]
   row=dict(GameSHA256=pin,legacyTail=[dict(address=hex(a),bytes=n,Thumb=t,codeSHA256=b.sha(b.raw(d,a,n)),instructions=b.disasm(d,e.bits,a,n,t))for a,n,t in tail],filterMappingTable={'address':hex(0x70bf84 if e.bits==64 else 0x1af64c),'index0through6':list(struct.unpack('<7I',b.raw(d,0x70bf84 if e.bits==64 else 0x1af64c,28)))},MobileSettingsQualityFieldOffset=hex(0x128 if e.bits==64 else 0xe8))
   if e.bits==64:
    row['trilinearDirectGOTCandidates']=refs64(d,e,'emu_TrilinearEnabled');names=sorted({x['function']for x in row['trilinearDirectGOTCandidates']['references']})
    _,inv=b.chain.base.inventory(d,names)
    for f in inv['functions'].values():
     for c in f['calls']:c.pop('precedingInstructions',None)
    b.save('trilinear-caller-candidates.json',{'GameSHA256':pin,'functions':inv['functions'],'scope':'Direct data-reference candidates, not an exhaustive indirect-alias search.'})
   report['ABIs'][abi]=row
 b.save('policy-static-v2.json',report)
if __name__=='__main__':main()
