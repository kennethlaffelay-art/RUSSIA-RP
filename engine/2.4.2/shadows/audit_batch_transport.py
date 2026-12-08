"""Read-only inventory of exact packaged Im2D producer/consumer instructions."""
import sys, pathlib, importlib.util, hashlib, json, zipfile, struct
sys.dont_write_bytecode = True
OUT = pathlib.Path(__file__).resolve().parent
ROOT = OUT.parents[2]
spec = importlib.util.spec_from_file_location('shadow_audit', ROOT/'work/scene-upgrade-20261206/native-research/audit_shadows.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
spec2=importlib.util.spec_from_file_location('consumer_audit',ROOT/'work/render-upgrade-20261207/shadows/prove_consumer.py')
c=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(c)
report = {'schema':'rrp-evening-shadow-batch-native-inventory-v1','executedNativeGame':False,'ABIs':{}}
with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.1.apk') as z:
    for abi in ('arm64-v8a','armeabi-v7a'):
        data=z.read(f'lib/{abi}/libGame.so'); e=m.ELF(data)
        names=[s['name'] for s in e.symbols if s['size'] and any(n in s['name'] for n in ('Im2DRenderPrimitive','rqDrawNonIndexed','Im2DOpen','Im2DSetSubmit','ArrayState','RQVertexBuffer','ArraysVertex','ArraysDrawCurrent','emu_glEndInternal','RQDrawNonIndexed'))]
        report['ABIs'][abi]={'libGameSHA256':hashlib.sha256(data).hexdigest(),'functions':{name:{'symbol':e.by_name[name],'instructions':m.disassemble(e,e.by_name[name])} for name in names}}
        rel={}
        for sec in e.sections:
            if sec['type'] not in (4,9):continue
            for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                addr,info=struct.unpack_from('<QQ' if e.bits==64 else '<II',data,off)
                idx=info>>(32 if e.bits==64 else 8)
                if idx<len(e.symbols):rel[addr]=e.symbols[idx]['name']
        for row in report['ABIs'][abi]['functions'].values():
            row['calls']=[]
            for ins in row['instructions']:
                if ins['op'] in ('bl','blx','b','b.w') and ins['args'].startswith('#0x'):
                    a=int(ins['args'][1:],16); resolved=c.imported_target(e,a,rel)
                    if not resolved:resolved={'symbol':next((s['name'] for s in e.symbols if (s['address']&~1)==a),None)}
                    row['calls'].append({'pc':ins['address'],**resolved})
        report['ABIs'][abi]['writerExports']={n:report['ABIs'][abi]['functions'][n] for n in ('_Z17_rwOpenGLIm2DOpenP8RwDevice','_Z27_rwOpenGLIm2DSetSubmitFuncsv')}
        mpdata=z.read(f'lib/{abi}/libmultiplayer.so');mp=m.ELF(mpdata)
        report['ABIs'][abi]['MPRelevantSymbols']=[s for s in mp.symbols if any(n in s['name'] for n in ('RwEngineInstance','Im2DSetSubmit','Im2DOpen','RwIm2DRenderPrimitive'))]
        report['ABIs'][abi]['MPSHA256']=hashlib.sha256(mpdata).hexdigest()
(OUT/'native-batch-inventory.json').write_text(json.dumps(report,indent=2)+'\n','utf-8')
for abi,row in report['ABIs'].items():
    print(abi,[(k,v['calls']) for k,v in row['functions'].items() if any(t in k for t in ('SetupVertexState','RQVertexBuffer3SetEPK','ArrayState4Draw'))])
