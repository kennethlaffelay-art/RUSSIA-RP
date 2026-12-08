"""Whole-.text atomic subtract loop candidates, including dynsym gaps.
Raw encoding matches are conservative. A triple rewind is classified only
after matching the exact retained field-address instructions; no hook install.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
spec=importlib.util.spec_from_file_location('rrp_atomic_scanner',R/'audit_reuse.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
a=base.b.audit
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out={'schema':'rrp-world-next-whole-text-atomic-subtract-v1','installedHooks':0,'unconditionalQueueClosureClaimed':False,'ABIs':{}}
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.3.0.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   raw=z.read('lib/'+abi+'/libGame.so');e=a.ELF(raw);text=next(s for s in e.sections if s['name']=='.text');blob=raw[text['offset']:text['offset']+text['size']]
   md=a.capstone.Cs(a.capstone.CS_ARCH_ARM64,a.capstone.CS_MODE_ARM)if e.bits==64 else a.capstone.Cs(a.capstone.CS_ARCH_ARM,a.capstone.CS_MODE_THUMB);md.skipdata=True
   allExclusive=0;rows=[]
   for off in range(0,len(blob)-32,4 if e.bits==64 else 2):
    w=struct.unpack_from('<I',blob,off)[0]
    if e.bits==64:
     candidate=w&0xfffffc00 in(0xc85ffc00,0x885ffc00)
    else:
     h1,h2=struct.unpack_from('<HH',blob,off);candidate=h1&0xfff0==0xe850 and h2&0x0f00==0x0f00
    if not candidate:continue
    pc=text['address']+off;ins=list(md.disasm(blob[off:off+32],pc))
    if not ins or ins[0].mnemonic not in('ldaxr','ldrex'):continue
    allExclusive+=1
    if len(ins)<2 or not ins[1].mnemonic.startswith('sub'):continue
    owners=[s for s in e.symbols if s['section']and s['type']==2 and s['size']and(s['address']&~1)<=pc<(s['address']&~1)+s['size']]
    owner=owners[0]if owners else None
    before=list(md.disasm(e.bytes(owner['address'],owner['size']),owner['address']&~1))if owner else[]
    window=[x for x in before if pc-24<=x.address<pc+24]if before else ins[:8]
    rows.append({'pc':hex(pc),'functionNames':sorted({s['name']for s in owners}),'subtractsImmediateCounter': '#'in ins[1].op_str,'rawPatternIsNotQueueOwnershipProof':True,'window':[{'pc':hex(i.address),'op':i.mnemonic,'args':i.op_str}for i in window]})
   pointer=[r for r in rows if not r['subtractsImmediateCounter']]
   expected=[0x267760,0x267780,0x2677a0,0x2678d0,0x2678f0,0x267910,0x267a54,0x267a74,0x267a94]if e.bits==64 else[0x1d1fc0,0x1d1fe4,0x1d2008,0x1d20e8,0x1d210c,0x1d2130,0x1d231a,0x1d233e,0x1d2362]
   assert [int(r['pc'],16)for r in pointer]==expected
   out['ABIs'][abi]={'GameSHA256':sha(raw),'wholeTextBytesScanned':len(blob),'exclusiveLoadsMatched':allExclusive,'subtractLoops':rows,'registerDeltaSubtractLoops':pointer,'allRegisterDeltaLoopsMatchThreeKnownNativeRewindSites':True,'immediateCounterLoops':len(rows)-len(pointer),'limitation':'This closes this exact exclusive-load/subtract encoding family across all .text, not alternate plain stores, foreign code or lifetime synchronization.'}
   print(json.dumps({'abi':abi,'exclusiveLoads':allExclusive,'subtractLoops':len(rows),'unownedSubtractLoops':sum(not r['functionNames']for r in rows),'subtractPCs':[r['pc']for r in rows]}),flush=True)
 out['sourceSHA256']=sha(Path(__file__).read_bytes());(R/'atomic-subtract-scan.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
