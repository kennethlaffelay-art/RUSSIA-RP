"""Bounded pure MP block-size and Game decoded-allocation predicates, real headers."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1];WS=ENGINE.parents[1]
sys.path.insert(0,str(ENGINE/'assets'))
import capture_native_mips as native
from unicorn.arm64_const import UC_ARM64_REG_X0,UC_ARM64_REG_X30,UC_ARM64_REG_W0
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_LR
def sha(b):return hashlib.sha256(b).hexdigest()
def block_call(u,e,fmt):
    reg=UC_ARM64_REG_X0 if e.bits==64 else UC_ARM_REG_R0;lr=UC_ARM64_REG_X30 if e.bits==64 else UC_ARM_REG_LR
    u.reg_write(reg,fmt);u.reg_write(lr,0x7000000);u.emu_start(e.by_name['_ZN14TextureListing10GetSegSizeEj']['address'],0x7000000,count=1000)
    return u.reg_read(UC_ARM64_REG_W0 if e.bits==64 else UC_ARM_REG_R0)
def main():
    candidate=json.loads((ENGINE/'assets/candidate-report.json').read_text());baseline=json.loads((ENGINE/'assets/native-mip-consumer-report.json').read_text())
    records=[]
    for row in candidate['opaqueRecords']:
        if row['variant']!='dxt':continue
        raw=(WS/row['file']['path']).read_bytes();assert sha(raw)==row['afterRecordSHA256'];records.append((row,raw,native.m.parse_record(raw)))
    result={'schema':'rrp-mp-game-native-allocation-pure-research-v1','productionChanged':False,'actualGameExecuted':False,'boundedInstructionEmulation':True,'ABIs':{}}
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.0.apk')as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            gd=z.read('lib/'+abi+'/libGame.so');md=z.read('lib/'+abi+'/libmultiplayer.so');gu,ge=native.machine(gd);mu,me=native.machine(md)
            original=next(a for a in baseline['ABIs']if a['abi']==abi);captures={a['name']:a for a in original['actualCreateRasterCaptures']}
            checked=[]
            for row,raw,p in records:
                block=block_call(mu,me,p['format']);rleblock=native.pure(mu,me,'_ZNK14TextureListing13GetRLESegSizeEv',raw[:8])
                assert block==rleblock,(abi,row['name'],'block-format mismatch',block,rleblock)
                total=native.pure(gu,ge,'_ZNK14TextureListing12GetTotalSizeEv',raw[:8])
                levels=[]
                for level,n in enumerate(p['sizes']):
                    native_size=native.pure(gu,ge,'_ZNK14TextureListing10GetMipSizeEj',raw[:8],level)
                    w=max(1,p['width']>>level);h=max(1,p['height']>>level)
                    expected=((w+3)//4)*((h+3)//4)*block if p['format']in(0x83f0,0x83f3)else w*h*2
                    assert native_size==n==expected,(abi,row['name'],level,native_size,n,block)
                    levels.append(native_size)
                uploads=[c for c in captures[row['name']]['calls']if c['api']=='SetMip'];span=max(c['payloadOffset']+c['bytes']for c in uploads)
                checked.append({'texture':row['name'],'recordSHA256':sha(raw),'MPFormatBlockBytes':block,'MPRLEBlockBytes':rleblock,'GameMipBytes':levels,
                                'logicalDecodedRecordBytes':len(p['raw']),'GameTotalSize':total,'GameConsumerReadSpan':span,'allocationCoversUploadReads':total>=span,'totalEqualsLogicalPayload':total==len(p['raw'])})
            result['ABIs'][abi]={'GameSHA256':sha(gd),'MPSHA256':sha(md),'records':checked,'recordCount':len(checked),'mipSizeComparisons':sum(len(r['GameMipBytes'])for r in checked),'allAllocationsCoverGameReadSpan':all(r['allocationCoversUploadReads']for r in checked),'allTotalSizesEqualLogicalPayload':all(r['totalEqualsLogicalPayload']for r in checked)}
            print(json.dumps({'abi':abi,'records':len(checked),'mipComparisons':result['ABIs'][abi]['mipSizeComparisons'],'allocationsCoverReads':result['ABIs'][abi]['allAllocationsCoverGameReadSpan'],'totalSizesEqualLogical':result['ABIs'][abi]['allTotalSizesEqualLogicalPayload'],'mismatchExamples':[r for r in checked if not r['totalEqualsLogicalPayload']][:2]}),flush=True)
    result['inputPins']={str(p.relative_to(WS)).replace('\\','/'):sha(p.read_bytes())for p in (ENGINE/'assets/candidate-report.json',ENGINE/'assets/native-mip-consumer-report.json',Path(__file__))}
    (ROOT/'size-compatibility-proof.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
