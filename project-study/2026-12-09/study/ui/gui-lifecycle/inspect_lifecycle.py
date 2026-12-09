"""Read exact current GUI ownership/dispatch bytecode without executing it."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
dex=load('lifecycle_dex',W/'work/unified-launch-20261206/client/backend/dex.py')
ops=load('lifecycle_ops',W/'work/full-donor-20261207/interface/audit_factory_flows.py')
norm=load('lifecycle_normalizer',OUT.parent/'verify_gui_registry.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
    raw=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
def wanted(name):
    return name.startswith(('Lcom/wn/blackrussia/game/GUIManager','Lcom/wn/blackrussia/game/ui/NativeGui',
                            'Lcom/wn/blackrussia/game/ui/BrDialogWindow','Lcom/wn/blackrussia/game/ui/util/EntitySnaps','Lcom/russiarp/inventory/'))or name in (
                            'Lcom/wn/blackrussia/game/Multiplayer;','Lcom/wn/blackrussia/game/Game;')
def method_report(d,method):
    at=method['code_offset'];words=d.code(method)
    header=dict(zip(('registers','incoming','outgoing','tries','debugOffset','wordCount'),struct.unpack_from('<HHHHII',d.data,at)))if at else None
    rows=[]
    for pc,op,w in ops.instructions(words):
        row={'word':pc,'opcode':hex(op),'words':w}
        if 0x6e<=op<=0x72 or 0x74<=op<=0x78:row['invoke']=d.methods[w[1]];row['argumentRegisters']=ops.args(op,w)
        elif op in(0x1a,0x1b):row['string']=d.strings[w[1]if op==0x1a else w[1]|w[2]<<16]
        elif 0x52<=op<=0x6d:row['field']=d.fields[w[1]]
        elif op in(0x1c,0x1f,0x20,0x22,0x23):row['type']=d.types[w[1]]
        rows.append(row)
    return {'method':{k:v for k,v in method.items()if k!='code_offset'},'codeOffset':at,'header':header,
            'codeWordsSHA256':sha(struct.pack('<'+'H'*len(words),*words)),'references':d.references(method),'instructions':rows}
def main():
    report={'schema':'rrp-gui-lifecycle-current-bytecode-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
            'artifact':'outputs/RUSSIA-RP-2.4.3.apk','codeExecuted':False,'APKModified':False,'DEX':{},'classes':{}}
    with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
        for filename in (n for n in z.namelist()if re.fullmatch(r'classes\d*\.dex',n)):
            raw=z.read(filename);d=dex.Dex(raw);report['DEX'][filename]={'bytes':len(raw),'sha256':sha(raw)}
            for c in d.classes:
                if not wanted(c['name']):continue
                report['classes'][c['name']]={'DEX':filename,'super':c['super'],'fields':c['fields'],'methods':[method_report(d,m)for m in c['methods']]}
            if filename=='classes3.dex':
                for c in d.classes:
                    if c['name'].startswith('Lcom/wn/blackrussia/game/ui/')and any(t in c['name']for t in ('BrDonate','BrPlayersList','BrHud','BrSpawnLocation','BrRadialMenuForCar','BrTuning','GUIDialogMenu','BrChooseServer')):
                        methods=[]
                        for method in c['methods']:
                            refs=d.references(method)
                            if method['name']in('destroy','<init>','receivePacket','closeWindow','clearStatusForAllMenu','stepDiagnostic$lambda$27','stepDiagnostic$lambda$28')or any(r.get('invoke',{}).get('name','')in('post','postDelayed','removeCallbacks','removeCallbacksAndMessages','runOnUiThread')for r in refs):
                                methods.append(method_report(d,method))
                        if methods:report['classes'][c['name']]={'DEX':filename,'super':c['super'],'fields':c['fields'],'methods':methods}
    report['sourceBinding']={'DEXReader':pin(Path(dex.__file__)),'instructionWidths':pin(Path(ops.__file__)),'script':pin(Path(__file__))}
    report['limits']=['Current method bodies/references; no donor bytecode/Android/UI execution.','Instruction operands are raw where not explicitly decoded.','Definitions outside selected DEX/class families are not exhaustively audited.','No claim that static reference alone proves callback ordering, leak or crash.']
    (OUT/'current-lifecycle-bytecode.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
    small={name:{'DEX':row['DEX'],'super':row['super'],'methodCount':len(row['methods']),'methods':[r['method']['name']+r['method']['prototype']for r in row['methods']]}for name,row in report['classes'].items()}
    (OUT/'class-method-index.json').write_text(json.dumps(small,indent=2)+'\n','utf8')
    print(json.dumps({'classes':len(small),'methods':sum(r['methodCount']for r in small.values()),'inventoryClasses':[n for n in small if '/inventory/'in n]}))
if __name__=='__main__':main()
