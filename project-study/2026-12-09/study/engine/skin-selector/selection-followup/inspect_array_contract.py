"""Bounded array-state/attribute bindings; exact current ELF data, no execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
def load(name, path):
    s = importlib.util.spec_from_file_location(name,path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
S = load('rrp_array_surface', R / 'inspect_surface.py')
NAMES = ['_Z16RQSetDescriptionRK25RQVertexBufferDescription',
    '_ZN10ArrayState16SetupVertexStateEPS_b',
    '_ZN9ES2Shader5BuildEPKcS1_', '_ZN9ES2Shader22InitializeAfterCompileEv',
    '_Z14RegisterStream21RQVertexAttributeTypej23RQVertexAttributeFormatbjPvb',
    '_Z20VertexAttrFormatToGL23RQVertexAttributeFormat',
    '_Z22RQVertexAttrFormatToGL23RQVertexAttributeFormat']
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    dest = R / 'array-contract-static-v1.json'; assert not dest.exists()
    report = {'createdUTC':datetime.now(timezone.utc).isoformat(),
        'scriptSHA256':sha(Path(__file__).read_bytes()), 'nativeExecution':False,
        'actualDrawAttributesProven':False, 'ABIs':{}}
    with zipfile.ZipFile(S.W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, expected in S.S.PINS.items():
            data=z.read('lib/'+abi+'/libGame.so'); assert sha(data)==expected['libGame.so']
            e,fm=S.S.m.ELF(data),S.F.FileMap(data); c=S.S.m.capstone
            bodies=[]
            for name in NAMES:
                s=e.by_name.get(name)
                if not s or not s['section']: continue
                assert 0 < s['size'] <= 4096
                va=s['address'] & ~1 if fm.bits==32 else s['address']
                raw=fm.raw(va,s['size'])
                md=c.Cs(c.CS_ARCH_ARM64,c.CS_MODE_ARM) if fm.bits==64 else c.Cs(c.CS_ARCH_ARM,c.CS_MODE_THUMB if s['address']&1 else c.CS_MODE_ARM)
                md.skipdata=True
                bodies.append({**s,'codeSHA256':sha(raw), 'instructions':[
                    {'VA':hex(a),'opcode':op,'operands':args} for a,n,op,args in md.disasm_lite(raw,va)]})
            objects=[]
            for s in e.symbols:
                if s['section'] and any(k in s['name'] for k in ('aBindings','ArrayState','arrayState','curShaderStateFlags')):
                    obj=dict(s)
                    if s['type']==1 and 0<s['size']<=256:
                        try: obj['initialFileBytesHex']=fm.raw(s['address'],s['size']).hex()
                        except ValueError: obj['initialFileBytesHex']=None; obj['fileBacking']='not wholly file-backed; no fabricated bytes'
                    objects.append(obj)
            string_hits=[]
            for needle in (b'BoneWeight\0',b'BoneIndices\0',b'Position\0',b'Normal\0',b'GlobalColor\0'):
                start=0
                while True:
                    at=data.find(needle,start)
                    if at<0:break
                    matches=[]
                    for p in fm.loads:
                        if p['offset']<=at and at+len(needle)<=p['offset']+p['fileBytes']:
                            matches.append(hex(p['address']+at-p['offset']))
                    string_hits.append({'string':needle[:-1].decode(),'fileOffset':at,'VAs':matches})
                    start=at+1
            report['ABIs'][abi]={'GameSHA256':sha(data),'bodies':bodies,
                'objectInventory':objects,'boundedStringLocations':string_hits}
            print(json.dumps({'ABI':abi,'bodies':len(bodies),'objects':objects,'strings':string_hits}))
    dest.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
