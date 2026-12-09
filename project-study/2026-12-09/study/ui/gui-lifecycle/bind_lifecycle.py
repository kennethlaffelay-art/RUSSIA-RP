"""Bind selected lifecycle logic/exception handlers to current frozen DEX lineage."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('lifecycle_reader',OUT/'inspect_lifecycle.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
W=a.W
def sha(b):return hashlib.sha256(b).hexdigest()
def sleb(data,at):
    value=shift=0
    while True:
        byte=data[at];at+=1;value|=(byte&127)<<shift;shift+=7
        if not byte&128:
            if byte&64:value-=1<<shift
            return value,at
        assert shift<=35
def exceptions(d,m):
    at=m['code_offset']
    if not at:return []
    _,_,_,tries,_,count=struct.unpack_from('<HHHHII',d.data,at)
    if not tries:return []
    start=(at+16+count*2+3)&~3;handlerStart=start+tries*8
    handlerCount,cursor=a.dex.uleb(d.data,handlerStart);handlers={}
    for _ in range(handlerCount):
        key=cursor-handlerStart;size,cursor=sleb(d.data,cursor);values=[]
        for _ in range(abs(size)):
            typ,cursor=a.dex.uleb(d.data,cursor);address,cursor=a.dex.uleb(d.data,cursor);values.append({'type':d.types[typ],'word':address})
        if size<=0:
            address,cursor=a.dex.uleb(d.data,cursor);values.append({'type':'catch-all','word':address})
        handlers[key]=values
    result=[]
    for i in range(tries):
        begin,length,handler=struct.unpack_from('<IHH',d.data,start+i*8)
        result.append({'startWord':begin,'wordCount':length,'handlers':handlers[handler]})
    return result
def main():
    current=json.loads((OUT/'current-lifecycle-bytecode.json').read_text('utf8'));comparisons=[];bulk=[];qualifiedDifferences=[]
    for filename in ('classes3.dex','classes8.dex'):
        objects=[]
        for version in ('2.2.0','2.4.3'):
            with zipfile.ZipFile(W/('outputs/RUSSIA-RP-'+version+'.apk'))as z:raw=z.read(filename)
            objects.append((sha(raw),a.dex.Dex(raw)))
        old,new=objects
        assert new[0]==current['DEX'][filename]['sha256']
        if filename=='classes8.dex':
            assert old[0]==new[0];bulk.append({'DEX':filename,'oldSHA256':old[0],'currentSHA256':new[0],'wholeDEXByteIdentity':True});continue
        tables=[{c['name']:c for c in obj[1].classes}for obj in objects]
        for name,row in current['classes'].items():
            if row['DEX']!=filename:continue
            clsOld,clsNew=(table[name]for table in tables)
            assert (clsOld['super'],clsOld['access'],clsOld['fields'])==(clsNew['super'],clsNew['access'],clsNew['fields'])
            mm=[{(m['name'],m['prototype']):m for m in c['methods']}for c in (clsOld,clsNew)]
            for record in row['methods']:
                key=(record['method']['name'],record['method']['prototype']);mo,mn=(t[key]for t in mm)
                if name=='Lcom/wn/blackrussia/game/ui/util/EntitySnaps;'and key[0]=='load':
                    qualifiedDifferences.append({'class':name,'method':key[0],'prototype':key[1],
                                                 'qualification':'Inherited frozen single-method CatalogImages prefix proof; freshly read current body retained in current-lifecycle-bytecode.json.',
                                                 'proof':json.loads((OUT.parent/'source-provenance.json').read_text('utf8'))['classes3NarrowPatchProof']})
                    continue
                no=a.norm.normalized(old[1],mo);nn=a.norm.normalized(new[1],mn);assert no==nn,(name,key)
                eo,en=exceptions(old[1],mo),exceptions(new[1],mn);assert eo==en,(name,key,'exceptions')
                assert mo['access']==mn['access']
                comparisons.append({'class':name,'method':key[0],'prototype':key[1],'normalizedCodeAndExceptionHandlersEqual':True,
                                    'normalizedSHA256':sha(json.dumps({'code':nn,'exceptions':en},sort_keys=True).encode()),
                                    'codeHeaderRegistersIncomingOutgoing':(list(struct.unpack_from('<HHH',new[1].data,mn['code_offset']))if mn['code_offset']else None)})
    source=json.loads((OUT.parent/'source-provenance.json').read_text('utf8'));sources=[]
    selected=('DialogModel.java','RussiaDialogController.java','RenderGameActivity.java','CatalogImages.java','LauncherActivity.java')
    for row in source['editableSources']:
        if not row['path'].endswith(selected):continue
        raw=(W/row['path']).read_bytes();assert sha(raw)==row['sha256'];sources.append({'path':row['path'],'bytes':len(raw),'sha256':sha(raw),'compiledReceiptBindingInherited':True})
    report={'schema':'rrp-gui-lifecycle-lineage-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed',
            'referenceAPK':'outputs/RUSSIA-RP-2.2.0.apk','currentAPK':'outputs/RUSSIA-RP-2.4.3.apk',
            'comparisons':comparisons,'qualifiedDifferences':qualifiedDifferences,'bulkByteIdentity':bulk,'editableSourcePins':sources,
            'limits':['Code/exception ranges/handler types are compared after constant-pool normalization. Debug line data excluded.',
                      'Historical readable smali aids interpretation; actual current DEX is the direct authority.',
                      'No class/Android/GUI/native code executed; no observed callback race, UI leak or functional proof.']}
    (OUT/'lifecycle-lineage.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps({'status':'passed','normalizedMethods':len(comparisons),'wholeIdenticalDEX':[r['DEX']for r in bulk],'editableSources':len(sources),'sha256':sha((OUT/'lifecycle-lineage.json').read_bytes())}))
if __name__=='__main__':main()
