"""Resolve selected PLT calls and constant attribute bindings, no execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, re, struct, sys, zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=load('rrp_binding_surface',R/'inspect_surface.py')
X=load('rrp_binding_resolver',R.parents[2]/'cache/sampler-policy/inspect_sampler.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    dest=R/'attribute-bindings-static-v2.json';assert not dest.exists()
    prior=json.loads((R/'array-contract-static-v1.json').read_text('utf8'))
    setter=json.loads((R/'surface-v1.json').read_text('utf8'))
    report={'schema':'rrp-attribute-bindings-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
        'scriptSHA256':sha(Path(__file__).read_bytes()),'inheritedResolverSHA256':sha(Path(X.__file__).read_bytes()),
        'noNativeExecution':True,'actualLinkOrDrawProven':False,
        'supersedesPartialV1':'Adds explicit ARM32 ADR aligned-PC constant handling; old unresolved names retained, not falsely inferred.',
        'ABIs':{}}
    with zipfile.ZipFile(S.W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
        for abi,pin in S.S.PINS.items():
            data=z.read('lib/'+abi+'/libGame.so');assert sha(data)==pin['libGame.so']
            e,fm=S.S.m.ELF(data),S.F.FileMap(data);rel={}
            for section in e.sections:
                if section['type']not in(4,9):continue
                for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
                    slot,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',data,off)
                    index=info>>(32 if e.bits==64 else 8)
                    if index<len(e.symbols):rel[slot]=e.symbols[index]['name']
            funcs=[next(f for f in prior['ABIs'][abi]['bodies']if f['name']=='_ZN9ES2Shader5BuildEPKcS1_'),
                next(f for f in setter['ABIs'][abi]['selectedBodies']if f['name']=='_Z22emu_ArraysVertexAttribjijhi')]
            calls=[];bindings=[]
            for function in funcs:
                regs={}
                for pos,ins in enumerate(function['instructions']):
                    op,args,pc=ins['opcode'],ins['operands'],int(ins['VA'],16)
                    parts=[v.strip()for v in args.split(',')]
                    def reg(n):return re.sub(r'^w','x',n)
                    if op in('mov','movs')and len(parts)==2:
                        if parts[1]in('wzr','xzr'):regs[reg(parts[0])]=0
                        elif parts[1].startswith('#'):regs[reg(parts[0])]=int(parts[1][1:],0)
                        else:regs.pop(reg(parts[0]),None)
                    if op=='adrp'and len(parts)==2:regs[reg(parts[0])]=int(parts[1][1:],0)
                    if e.bits==32 and op=='adr'and len(parts)==2:
                        regs[parts[0]]=((pc+4)&~3)+int(parts[1][1:],0)
                    if op=='add'and len(parts)==3 and parts[2].startswith('#'):
                        if reg(parts[1])in regs:regs[reg(parts[0])]=regs[reg(parts[1])]+int(parts[2][1:],0)
                    if e.bits==32 and op in('ldr','ldr.w'):
                        mat=re.fullmatch(r'(r\d+), \[pc, #(0x[0-9a-f]+|\d+)\]',args)
                        if mat:
                            at=((pc+4)&~3)+int(mat[2],0)
                            regs[mat[1]]=struct.unpack('<I',fm.raw(at,4))[0]
                    if e.bits==32 and op=='add'and len(parts)==2 and parts[1]=='pc':
                        if parts[0]in regs:regs[parts[0]]+=pc+4
                    if op not in('bl','blx')or not args.startswith('#0x'):continue
                    target=int(args[1:],16)
                    resolved=X.chain.base.consumer.imported_target(e,target,rel)
                    if not resolved:continue
                    name=resolved['symbol']
                    calls.append({'caller':function['name'],'callVA':hex(pc),'target':name,
                        'resolver':resolved,'precedingInstructions':function['instructions'][max(0,pos-5):pos]})
                    if name=='glBindAttribLocation':
                        idx=regs.get('x1'if e.bits==64 else'r1')
                        ptr=regs.get('x2'if e.bits==64 else'r2')
                        text=None
                        if ptr is not None:
                            chars=[]
                            for k in range(64):
                                b=fm.raw(ptr+k,1)
                                if b==b'\0':break
                                chars.append(b)
                            text=b''.join(chars).decode('ascii')
                        bindings.append({'callVA':hex(pc),'index':idx,'name':text,'nameVA':hex(ptr)if ptr else None})
                    regs={k:v for k,v in regs.items()if k not in(['x'+str(i)for i in range(19)]if e.bits==64 else['r0','r1','r2','r3','r12'])}
            assert [(b['index'],b['name'])for b in bindings]==list(enumerate(['Position','TexCoord0','Normal','GlobalColor','BoneWeight','BoneIndices','Color2']))
            report['ABIs'][abi]={'GameSHA256':sha(data),'resolvedCalls':calls,'constantBindings':bindings,
                'allSevenNamesAndIndicesResolved':True}
            print(json.dumps({'ABI':abi,'bindings':bindings,'setterCalls':[c['target']for c in calls if c['caller'].startswith('_Z22emu_')]}))
    dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
