"""Read-only bounded execution of the packaged multiplayer mip-count predicate."""
from pathlib import Path
import hashlib,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];W=R.parents[1]
sys.path.insert(0,str(R/'assets'))
import capture_native_mips as native
from audit_shadows import disassemble
FLAG='_ZN14TextureListing20disableMipChainForceE'
COUNT='_ZNK14TextureListing11GetMipCountEv'
PINS={'arm64-v8a':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd','armeabi-v7a':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 apk=W/'outputs/RUSSIA-RP-2.4.0.apk';assert sha(apk.read_bytes())=='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
 candidate=json.loads((R/'assets/candidate-report.json').read_text('utf8'))
 rows=[r for r in candidate['opaqueRecords'] if r['variant']=='dxt']
 selected=[];seen=set()
 for row in rows:
  raw=(W/row['file']['path']).read_bytes();assert sha(raw)==row['afterRecordSHA256']
  parsed=native.m.parse_record(raw);key=(row['format'],len(parsed['sizes']),parsed['width'],parsed['height'])
  if key not in seen:seen.add(key);selected.append((row,raw,len(parsed['sizes'])))
  if len(selected)>=12:break
 doc={'schema':'rrp-packaged-multiplayer-mip-force-research-v1','productionChanged':False,'nativeCodeLoadedInOS':False,'boundedInstructionEmulation':True,'scope':'Execute exact packaged MP GetMipCount with legitimate false/true force flags and real sealed opaque texture headers; compare false branch to separately verified Game mip counts.','ABIs':{},'limits':['ELF BSS initialization is not a proof of the flag after multiplayer startup or settings writes.','No Android Game scene, dynamic-symbol interposition order, driver fallback or runtime mip use proof.','Only the documented boolean states0/1 and selected real headers are exercised.']}
 with zipfile.ZipFile(apk) as z:
  for abi,pin in PINS.items():
   data=z.read('lib/'+abi+'/libmultiplayer.so');assert sha(data)==pin
   u,e=native.machine(data);symbol=e.by_name[FLAG];section=e.sections[symbol['section']]
   assert symbol['size']==1 and section['type']==8,'Expected zero-initialized ELF BSS bool'
   assert bytes(u.mem_read(symbol['address'],1))==b'\0'
   cases=[]
   for row,raw,count in selected:
    for forced in (0,1):
     u.mem_write(symbol['address'],bytes([forced]));actual=native.pure(u,e,COUNT,raw[:8])
     assert actual==(1 if forced else count),'Packaged MP count disagrees with Game/force contract'
     cases.append({'texture':row['name'],'recordSHA256':sha(raw),'forceBool':forced,'expected':1 if forced else count,'actual':actual})
   doc['ABIs'][abi]={'multiplayerSHA256':pin,'flag':symbol,'flagSection':section['name'],'ELFInitialValue':0,'predicate':{'symbol':e.by_name[COUNT],'disassembly':disassemble(e,e.by_name[COUNT])},'cases':cases,'passed':True}
 doc['sourceSHA256']=sha(Path(__file__).read_bytes());doc['passed']=True
 target=Path(__file__).with_name('mip-force-proof.json');target.write_text(json.dumps(doc,indent=2)+'\n')
 print(json.dumps({'report':str(target),'sha256':sha(target.read_bytes()),'ABIs':{abi:len(a['cases']) for abi,a in doc['ABIs'].items()},'runtimeFlagAfterStartupProven':False}),flush=True)
if __name__=='__main__':main()
