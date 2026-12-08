"""Bounded pinned-ELF known writer/caller audit, not an arbitrary-writer proof."""
import sys,pathlib,importlib.util,hashlib,json,zipfile,struct,bisect
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2]
spec=importlib.util.spec_from_file_location('consumer',ROOT/'work/render-upgrade-20261207/shadows/prove_consumer.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);m=c.m
WANTED={'_Z27_rwOpenGLIm2DSetSubmitFuncsv','_Z17_rwOpenGLIm2DOpenP8RwDevice'}
def main():
    result={'schema':'rrp-evening-shadow-draw-writers-v1','executedNativeGame':False,'ABIs':{}}
    with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.1.apk') as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            row={}
            for leaf in ('libGame.so','libmultiplayer.so'):
                data=z.read(f'lib/{abi}/{leaf}');e=m.ELF(data);rel={}
                for sec in e.sections:
                    if sec['type'] not in (4,9):continue
                    for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                        addr,info=struct.unpack_from('<QQ' if e.bits==64 else '<II',data,off);idx=info>>(32 if e.bits==64 else 8)
                        if idx<len(e.symbols):rel[addr]=e.symbols[idx]['name']
                plt=next(s for s in e.sections if s['name']=='.plt')
                targets={s['address']&~1:s['name'] for s in e.symbols if s['name'] in WANTED and s['section']}
                for a in range(plt['address'],plt['address']+plt['size'],16 if e.bits==64 else 4):
                    target=c.imported_target(e,a,rel)
                    if target and target['symbol'] in WANTED:targets[a]=target['symbol']
                text=next(s for s in e.sections if s['name']=='.text')
                funcs=sorted({(s['address']&~1,s['name'],s['size']) for s in e.symbols if s['section'] and s['type']==2 and s['size']})
                addresses=[s[0] for s in funcs];calls=[]
                md=m.capstone.Cs(m.capstone.CS_ARCH_ARM64,m.capstone.CS_MODE_ARM) if e.bits==64 else m.capstone.Cs(m.capstone.CS_ARCH_ARM,m.capstone.CS_MODE_THUMB)
                # skipdata keeps a data island from prematurely ending a scan.
                md.skipdata=True
                for a,n,op,arg in md.disasm_lite(data[text['offset']:text['offset']+text['size']],text['address']):
                    if op not in ('bl','blx','b','b.w') or not arg.startswith('#0x'):continue
                    dest=int(arg[1:],16)
                    if dest not in targets:continue
                    i=bisect.bisect_right(addresses,a)-1;owner=funcs[i] if i>=0 else None
                    calls.append({'pc':hex(a),'target':targets[dest],'ownerSymbol':owner[1] if owner and a<owner[0]+owner[2] else None})
                row[leaf]={'sha256':hashlib.sha256(data).hexdigest(),'knownWriterDirectCallSites':calls,'knownWriterRelocations':[{'slot':hex(a),'symbol':n} for a,n in rel.items() if n in WANTED], 'RwEngineInstanceNamePresent':b'RwEngineInstance\0' in data,'scope':'Named writer native functions and direct branch/PLT callsites only; unknown hardcoded/indirect foreign writers are not inferred absent.'}
            result['ABIs'][abi]=row
    result['sourceSHA256']=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()
    (OUT/'draw-callback-writers.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    print(json.dumps(result))
if __name__=='__main__':main()
