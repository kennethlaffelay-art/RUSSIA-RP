"""Bounded read-only source/APK contract review; never loads AMX, DEX or native code.

Writes only this script's directory. No network, SQL, Game or production operations.
Grammar checks fail closed: these are narrow literal-table parsers, not Pawn/Java compilers.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, sys, zipfile
from collections import Counter
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
W = OUT.parents[4]
SERVER = W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
LOCK = W/'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json'
UI = W/'work/resource-import-20261207/client/src/main/java/com/russiarp'

def sha(b): return hashlib.sha256(b).hexdigest()
def bind(p):
    b=p.read_bytes()
    return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def literal_mask(text, comments_only=False):
    """Preserve offsets/newlines. Pawn caret and Java backslash string escapes accepted."""
    chars=list(text);i=0
    while i<len(text):
        if text.startswith('//',i):
            end=text.find('\n',i)
            if end<0:end=len(text)
            for n in range(i,end):chars[n]=' '
            i=end
        elif text.startswith('/*',i):
            end=text.find('*/',i+2);assert end>=0
            end+=2
            for n in range(i,end):
                if chars[n]!='\n':chars[n]=' '
            i=end
        elif text[i]in ('"',"'"):
            start=i;quote=text[i];i+=1
            while i<len(text):
                if text[i] in ('^','\\'):i+=2;continue
                if text[i]==quote:i+=1;break
                i+=1
            else:raise AssertionError('Unterminated literal at line '+str(text.count('\n',0,start)+1))
            if not comments_only:
                for n in range(start,i):
                    if chars[n]!='\n':chars[n]=' '
        else:i+=1
    return ''.join(chars)
def body(text,marker):
    mask=literal_mask(text);at=mask.index(marker);start=mask.index('{',at);depth=1;i=start+1
    while depth:
        if mask[i]=='{':depth+=1
        elif mask[i]=='}':depth-=1
        i+=1
    return text[start+1:i-1],start+1
def numeric_rows(text,marker,numbers):
    b,off=body(text,marker);rows=[]
    pattern=re.compile(r'\{\s*((?:-?\d+\s*,\s*){'+str(numbers)+r'})"((?:\^.|[^"\n])*)"\s*\}\s*,?')
    pos=0
    for m in pattern.finditer(b):
        assert not b[pos:m.start()].strip(), ('Unparsed row',marker)
        vals=[int(x.strip())for x in m[1].strip().rstrip(',').split(',')]
        assert len(vals)==numbers
        rows.append((vals,m[2],text.count('\n',0,off+m.start())+1));pos=m.end()
    assert rows and not b[pos:].strip(),('Unparsed suffix',marker)
    return rows
def scalar_array(text,marker):
    b,_=body(text,marker);b=literal_mask(b,True)
    assert re.fullmatch(r'[\s,\d-]+',b)
    return [int(x)for x in b.split(',')if x.strip()]
def plain_enum(text,marker):
    c=literal_mask(text,True);at=c.index(marker);start=c.rfind('{',0,at);end=c.index('}',at)
    labels=[x.strip()for x in c[start+1:end].split(',')if x.strip()]
    assert all(re.fullmatch(r'\w+',x)for x in labels)
    return {name:i for i,name in enumerate(labels)}
def main():
    assert bind(LOCK)['sha256']=='2ff573802e6bc9c16ef33b70fb241a9c55fbc1c1de5a243a6d7031a158925f01'
    lock=json.loads(LOCK.read_text('utf8'));pins=lock['sourcePins']
    verified=[]
    for pin in pins:
        b=bind(SERVER/pin['path']);assert b['sha256']==pin['sha256'];verified.append(b)
    mainfile=SERVER/'gamemodes/reBR.pwn';main=mainfile.read_text('cp1251')
    assert sha(mainfile.read_bytes())=='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
    ui_prov=W/'work/project-study-20261209/study/ui/source-provenance.json'
    assert bind(ui_prov)['sha256']=='d1847b345803f4cee53ed6b97579e26e737a1bd8a7ef90ec7b9c63d7b47f957d'
    provenance=json.loads(ui_prov.read_text('utf8'))
    expected={r['path']:r['sha256']for r in provenance['editableSources']}
    java=[]
    for rel in ['catalog/CatalogImageMap.java','catalog/CatalogImages.java','interfacebridge/DialogModel.java']:
        p=UI/rel;b=bind(p);assert b['sha256']==expected[b['path']];java.append(b)
    result={'schema':'rrp-readonly-server-ui-contract-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
        'serverFileIdentity':{'configuredPWN_SHA256':bind(mainfile)['sha256'],'configuredAMX_SHA256':lock['AMX']['sha256'],
            'claim':'Matches parent FTP file witness 2026-12-09T01:02:55Z; process memory NOT observed.'},
        'inputs':{'sourceLock':bind(LOCK),'sourcePinsVerified':len(verified),'UIProvenance':bind(ui_prov),'Java':java,'script':bind(Path(__file__))},'checks':[]}
    apk=W/'outputs/RUSSIA-RP-2.4.3.apk'
    result['APK']={'path':apk.relative_to(W).as_posix(),'bytes':apk.stat().st_size,'fullBodyRehashed':False,
        'expectedFullSHA256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'}
    entries={}
    with zipfile.ZipFile(apk)as z:
        dex_pins={r['entry']:r['actualSHA256']for r in provenance['historicalDEXComparison']if r['entry']=='classes3.dex'}
        dex_pins['classes15.dex']=provenance['currentClasses15SHA256']
        result['APKSelectedDEXRehashed']=[]
        for name,expected_hash in dex_pins.items():
            h=hashlib.sha256();size=0
            with z.open(name)as payload:
                while block:=payload.read(1024**2):h.update(block);size+=len(block)
            assert h.hexdigest()==expected_hash
            result['APKSelectedDEXRehashed'].append({'entry':name,'bytes':size,'sha256':h.hexdigest()})
        def read(name):
            info=z.getinfo(name);assert info.file_size<=1024**2
            b=z.read(name);entries[name]={'bytes':len(b),'sha256':sha(b)};return b
        offers=json.loads(read('assets/json/donate-items.json'))['array']
        testoffers=json.loads(read('assets/json/donate-items-test.json'))['array']
        bp=json.loads(read('assets/json/black-pass.json'));testbp=json.loads(read('assets/json/black-pass-test.json'))
        admins=json.loads(read('assets/json/admins-list.json'))
        result['shippedAdminList']={'empty':admins==[],'meaning':'Only bundled asset is empty. This neither describes live administrators nor changes server-side authentication/rank/package permissions.'}
        tablefile=SERVER/'pawno/include/brdonatedata.inc';tabletext=tablefile.read_text('cp1251')
        table=numeric_rows(tabletext,'new const g_donate_item',14)
        contains=scalar_array(tabletext,'new const g_donate_contains');values=scalar_array(tabletext,'new const g_donate_values')
        assert len(table)==len(offers)==371 and len(contains)==340 and len(values)==239
        server_id_counts=Counter(r[0][0]for r in table);client_id_counts=Counter(r['internalId']for r in offers)
        duplicate_ids=sorted(k for k,v in server_id_counts.items()if v>1)
        duplicate_records=[{'sourceIndex':i,'internalId':r[0],'type':r[2],'basePrice':r[3],
            'name':name,'line':line}for i,(r,name,line)in enumerate(table)if r[0]in duplicate_ids]
        def offer_diff(dataset):
            # Compare positions as well as IDs. A dictionary would silently discard duplicate ID174.
            diff=[]
            for position,(row,_,line) in enumerate(table):
                r=dataset[position]if position<len(dataset)else None;item={'sourceIndex':position,'internalId':row[0],'line':line,'fields':[]}
                for key,index in [('internalId',0),('gameId',1),('type',2),('basePrice',3),('count',4),('modelId',5),('money',6),('rubles',7)]:
                    if r is None or r.get(key,0)!=row[index]:item['fields'].append(key)
                if r is None or r.get('contains',[])!=contains[row[8]:row[8]+row[9]]:item['fields'].append('contains')
                if r is None or r.get('values',[])!=values[row[10]:row[10]+row[11]]:item['fields'].append('values')
                if r is None or r.get('colors',[0,0])!=row[12:14]:item['fields'].append('colors')
                if item['fields']:diff.append(item)
            return diff
        normal_diff=offer_diff(offers);test_diff=offer_diff(testoffers)
        result['donateCatalog']={'source':bind(tablefile),'rows':371,'containsValues':len(contains),'values':len(values),
            'uniqueServerIDs':len(server_id_counts),'uniqueClientIDs':len(client_id_counts),
            'serverClientIDMultiplicityEqual':server_id_counts==client_id_counts,
            'duplicateRecords':duplicate_records,
            'duplicateRecordMeaning':'Both current ID174 rows are non-purchasable informational type=-1/basePrice=0. Do not infer a payment bug. Do not collapse all UI records into a unique internalId dictionary.',
            'normalStaticFieldMismatches':normal_diff,'testRows':len(testoffers),'testStaticPositionalMismatchCount':len(test_diff),
            'testDatasetActivation':'Not established here. An APK file existing does not prove which loader/runtime selection uses it.',
            'scope':'Literal base fields/contains/values/colors only. Dynamic price, discount, expiry, stock, ownership, permissions and transaction correctness not established.'}
        result['checks'].append({'name':'371 normal catalog base records match server700','passed':not normal_diff})
        bpfile=SERVER/'pawno/include/brblackpassdata.inc';bptext=bpfile.read_text('cp1251');bpdiff=[];bptestdiff=[];bpcounts={}
        for marker,key in [('g_bp_standard','StandartLevel'),('g_bp_premium','PremiumLevel'),('g_bp_marathon','MarathonLevel')]:
            rows=numeric_rows(bptext,'new const '+marker,4);bpcounts[key]=len(rows)
            for dataset,diffs in [(bp,bpdiff),(testbp,bptestdiff)]:
                assert len(rows)==len(dataset[key])
                for (nums,_,line),r in zip(rows,dataset[key]):
                    if nums!=[r[k]for k in ('id','typeId','awardId','count')]:diffs.append({'table':key,'id':nums[0],'line':line})
        tasks=numeric_rows(bptext,'new const g_bp_task',6);bpcounts['Tasks']=len(tasks)
        for dataset,diffs in [(bp,bpdiff),(testbp,bptestdiff)]:
            assert len(tasks)==len(dataset['Tasks'])
            for (nums,_,line),r in zip(tasks,dataset['Tasks']):
                if nums!=[r[k]for k in ('id','count','award','complexity','typeint','subtype')]:diffs.append({'table':'Tasks','id':nums[0],'line':line})
        price=int(re.search(r'^#define BP_LEVEL_PRICE\s+(\d+)',bptext,re.M)[1]);assert price==bp['LevelPrices']
        result['blackPassCatalog']={'source':bind(bpfile),'counts':bpcounts,'normalStaticFieldMismatches':bpdiff,
            'testStaticFieldMismatchCount':len(bptestdiff),'levelPrice':price,'limits':'Reward/task numeric table equality only; activation, task progress hooks and runtime UI rendering not established.'}
        result['checks'].append({'name':'normal BlackPass numeric reward/task tables match server700','passed':not bpdiff})
        selection_path=W/'work/resource-import-20261207/models-audit/production-selection.json'
        assert bind(selection_path)['sha256']=='49a0b2a417f25aa7310423ffcbdd61e56cb5692e05b5d5d705cbff59be91e5ae'
        selected=json.loads(selection_path.read_text('utf8'))['models'];selected_by_id={r['targetID']:r for r in selected};assert len(selected_by_id)==94
        approved_path=W/'work/resource-import-20261207/shop-restore/approved-art-map.json'
        approved=json.loads(approved_path.read_text('utf8'))
        assert approved['productionSelectionSHA256']==bind(selection_path)['sha256']
        assert approved['generatedJavaSHA256']==bind(UI/'catalog/CatalogImageMap.java')['sha256']
        artpins={(r['snapshotType'],r['modelId']):r for r in approved['entries']};assert len(artpins)==43
        art=(UI/'catalog/CatalogImageMap.java').read_text('utf8');thumb=[]
        for t in (1,2):
            block=re.search(r'case '+str(t)+r': switch\(modelId\)\{(.*?)default:return null;',art,re.S)[1]
            for model,path in re.findall(r'case (\d+): return "([^"]+)";',block):
                model=int(model);assert model in selected_by_id
                assert (path.startswith('catalog/media/skins/'))==(t==1)
                asset='assets/'+path;image=read(asset)
                assert image[:4]==b'RIFF'and image[8:12]==b'WEBP'
                assert artpins[(t,model)]['asset']==path and artpins[(t,model)]['sha256']==sha(image)
                thumb.append({'snapshotType':t,'modelID':model,'asset':asset,'sha256':sha(image),'selectedTarget':selected_by_id[model]['target']})
        assert len(thumb)==43 and len({(r['snapshotType'],r['modelID'])for r in thumb})==43
        result['catalogArt']={'selection':bind(selection_path),'approvedMap':bind(approved_path),'approvedImageIdentityVerified':True,'count':43,'skinCount':sum(r['snapshotType']==1 for r in thumb),
            'carCount':sum(r['snapshotType']==2 for r in thumb),'entries':thumb,
            'notAuthority':'SnapshotType1=skin/2=car is a separate namespace from DONATE_TYPE_SKIN=2/CAR=7. Artwork grants no rights and changes no model geometry.'}
        result['checks'].append({'name':'43 thumbnail assets exist and model IDs are within selected94','passed':True})
    result['APKSelectedEntries']=entries
    # Resolve exact literal main enum; commented-out members must not shift IDs.
    enum=plain_enum(main,'INVALID_DIALOG_ID,');defs={}
    for rel in ['gamemodes/rrp_donor_jobs.inc','gamemodes/rrp_donor_social.inc','gamemodes/rrp_readonly_v2.inc']:
        for m in re.finditer(r'^#define\s+(\w*DIALOG\w*)\s+(\d+)\s*$',(SERVER/rel).read_text('cp1251'),re.M):defs[m[1]]=int(m[2])
    safile=SERVER/'gamemodes/supreme_admin_data.inc';satext=literal_mask(safile.read_text('cp1251'),True)
    sabody=re.search(r'enum\s*\{\s*(SA_DIALOG_HELP=30400,.*?)\}',satext,re.S)[1]
    sa=[x.strip()for x in sabody.split(',')];assert sa[0]=='SA_DIALOG_HELP=30400'and all(re.fullmatch(r'\w+',x)for x in sa[1:])
    defs.update({(x.split('=')[0]):30400+i for i,x in enumerate(sa)})
    enum.update(defs);reverse={n:k for k,n in enum.items()}
    dialog=(UI/'interfacebridge/DialogModel.java').read_text('utf8');expr=re.search(r'boolean usesRussiarpUI\(int id\)\s*\{\s*return (.*?);',dialog,re.S)
    assert expr is not None
    terms=expr[1].strip().split('||');ids=set()
    for term in terms:
        if m:=re.fullmatch(r'id==(\d+)',term):ids.add(int(m[1]))
        else:
            m=re.fullmatch(r'\(id>=(\d+)&&id<=(\d+)\)',term);assert m,term
            ids.update(range(int(m[1]),int(m[2])+1))
    unknown=sorted(ids-set(reverse));assert not unknown
    readonly=[int(x)for x in re.findall(r'id==(\d+)',re.search(r'boolean readOnlyAcknowledgement\(int id\)\{return (.*?);\}',dialog)[1])]
    result['dialogs']={'count':len(ids),'resolved':[{'id':i,'symbol':reverse[i]}for i in sorted(ids)],
        'readOnlyAcknowledgement':[{'id':i,'symbol':reverse[i]}for i in readonly],
        'unknownIDs':unknown,'limits':'Declarations resolved from main literal enum and four known module declarations. Name/ID equality alone does not establish exact callback route, style, text, permissions or line/item semantics.'}
    result['checks'].append({'name':'all custom DialogModel IDs resolve to current server declarations','passed':not unknown})
    guifile=SERVER/'pawno/include/brgui.inc';guitext=guifile.read_text('cp1251')
    uiids={m[1]:int(m[2])for m in re.finditer(r'^#define\s+(UI_ID_\w+)\s+(\d+)',guitext,re.M)}
    registry_path=W/'work/project-study-20261209/study/ui/gui-registry-provenance.json';registry=json.loads(registry_path.read_text('utf8'))
    assert bind(registry_path)['sha256']=='61828afa5ad5618e996b57fdcd8125178767950ef8564d7e34c052ebea73f76c'
    registered={r['id']for r in registry['inheritedRegistry']};calls=[]
    for rel in ['gamemodes/reBR.pwn']+['pawno/include/'+x+'.inc'for x in ['brspawn','brplayerslist','brdonate','brblackpass','brradialcar','brtuning']]:
        text=(SERVER/rel).read_text('cp1251');clean=literal_mask(text)
        for m in re.finditer(r'\b(BR_SendGui|BR_CreateGui|BR_DestroyGui)\s*\(\s*\w+\s*,\s*(UI_ID_\w+)',clean):
            assert m[2]in uiids
            calls.append({'path':rel,'line':text.count('\n',0,m.start())+1,'function':m[1],'symbol':m[2],'id':uiids[m[2]]})
    unsupported=[r for r in calls if r['id']not in registered]
    result['GUIRegistry']={'server':bind(guifile),'clientRegistry':bind(registry_path),'registeredIDs':sorted(registered),
        'serverDefines':uiids,'narrowDirectCallSites':calls,'unsupportedDirectCallSites':unsupported,
        'unusedDefinedIDs':sorted(set(uiids.values())-registered),
        'limits':'Only direct constant call sites in main and six explicitly included mobile GUI modules. Dynamic wrappers/indirect calls and full payload schemas not established. UI35 definition alone is not evidence that current BlackPass requests UI35.'}
    result['checks'].append({'name':'narrow current GUI direct call sites have registered factories','passed':not unsupported})
    result['status']='passed_bounded_static_contracts'if all(r['passed']for r in result['checks'])else'contract_mismatch_found'
    result['limits']=['No full compiler preprocessor/include closure proof; 195 frozen source hashes verified only.',
        'No network, FTP, SQL, live purchases, Game, Android, native or AMX execution.',
        'No complete RPC schema validation and no enforcement/permission proof from static data equality.',
        'No files outside this review directory modified. Selected APK entries rehashed; full APK body hash inherited.']
    target=OUT/'contracts.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({'status':result['status'],'checks':result['checks'],'report':bind(target)},ensure_ascii=True))
    return 0 if all(r['passed']for r in result['checks'])else 1
if __name__=='__main__':raise SystemExit(main())
