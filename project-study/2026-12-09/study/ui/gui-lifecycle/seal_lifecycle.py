"""Verify own read-only lifecycle evidence and seal a small handoff manifest.

No APK/DEX/native/Android execution. Fresh ZIP hashing uses a bounded1MiB buffer.
Earlier sealed UI/bootstrap files are read and verified, never rewritten.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]

def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(path):
    h=hashlib.sha256()
    with path.open('rb')as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def read(name):return json.loads((OUT/name).read_text('utf8'))
def pin(path):return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'sha256':digest(path)}
def verify(p):
    path=W/p['path'];assert path.stat().st_size==p['bytes'],p['path'];assert digest(path)==p['sha256'],p['path']
def main():
    parsed={p.name:json.loads(p.read_text('utf8'))for p in OUT.glob('*.json')if p.name!='HANDOFF.json'}
    data=parsed['current-lifecycle-bytecode.json'];contract=parsed['gui-lifecycle-contract.json']
    lineage=parsed['lifecycle-lineage.json'];fixture=parsed['dispatch-fixtures.json']
    assert len(data['classes'])==144
    assert sum(len(c['methods'])for c in data['classes'].values())==443
    assert lineage['status']=='passed'and len(lineage['comparisons'])==391
    assert all(r['normalizedCodeAndExceptionHandlersEqual']for r in lineage['comparisons'])
    assert len(lineage['editableSourcePins'])==5
    for row in lineage['editableSourcePins']:verify(row)
    for row in lineage['qualifiedDifferences']:verify(row['proof'])
    assert len(lineage['bulkByteIdentity'])==1 and lineage['bulkByteIdentity'][0]['wholeDEXByteIdentity']
    assert fixture['passed']and fixture['fixtures']==23 and len(fixture['cases'])==23
    assert all(c['passed']for c in fixture['cases'])
    assert fixture['inputSHA256']==digest(OUT/'current-lifecycle-bytecode.json')
    actualMethods={(m['method']['class'],m['method']['name'],m['method']['prototype']):m for c in data['classes'].values()for m in c['methods']}
    for row in fixture['executedMethodCodePins']:
        assert actualMethods[(row['class'],row['method'],row['prototype'])]['codeWordsSHA256']==row['codeWordsSHA256']
    assert len(contract['methodPins'])==47 and contract['counts']['finiteInterpreterFixtures']==23
    for group in ('sources','evidence'):
        for row in contract[group].values():verify(row)
    verify(contract['artifactIdentity']['inheritedIdentitySource'])
    # Streaming hashes freshly bind every inventoried DEX and the small asset/manifest.
    with zipfile.ZipFile(W/data['artifact'])as z:
        for name,row in data['DEX'].items():
            h=hashlib.sha256();size=0
            with z.open(name)as f:
                for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
            assert size==row['bytes']and h.hexdigest()==row['sha256'],name
        assert sha(z.read('AndroidManifest.xml'))==contract['artifactIdentity']['inheritedManifestSHA256']
        web=parsed['inventory-web-contract.json'];asset=z.read('assets/russia/inventory.html')
        assert len(asset)==371499 and sha(asset)=='9eb48cb24f36bb47597898248f8d0eec114d2c4b7149e0ffed2aae736385ed5a'
    earlier=[]
    for path in(OUT.parent/'HANDOFF.json',OUT.parent/'bootstrap/HANDOFF.json'):
        old=json.loads(path.read_text('utf8'))
        for row in old['files']:verify(row)
        earlier.append({**pin(path),'pinnedFilesVerified':len(old['files']),'rewritten':False})
    files=[]
    for path in sorted(OUT.iterdir()):
        if not path.is_file()or path.name=='HANDOFF.json':continue
        row=pin(path);row['publicPolicy']='archive-only-large-raw'if row['bytes']>600000 else'curated-or-small-evidence';files.append(row)
    report={'schema':'rrp-gui-lifecycle-readonly-sealed-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
            'status':'sealed-research-complete','scope':OUT.relative_to(W).as_posix(),
            'entrypoints':['GUIDE.ru.txt','gui-lifecycle-contract.json'],
            'counts':{'currentDEX':len(data['DEX']),'selectedClasses':144,'selectedMethods':443,
                      'normalizedCurrentVsReferenceMethods':391,'curatedMethodPins':47,
                      'freshEditableSourcePins':5,'finiteInterpreterFixtures':23},
            'checks':{'allJSONParsed':len(parsed),'allOwnedPinsVerified':True,'freshStreamingDEXHashes':True,
                      'freshManifestAndInventoryAssetHashes':True,'class8WholeByteIdentity':True,
                      'priorScopesVerifiedUnchanged':earlier},
            'findings':['runOnUiThread inline-on-UI behavior is part of nested destroy/create order; always-post rewrite changes bounded instance-map result.',
                        'Eight factory IDs; constructor default mask8 places all current routes in ui_layout; ownUiId preserves0.',
                        'HIDE/DESTROY, forcedHidden, HUD/chat counters and directional action-5 are separate contracts.',
                        'Owned classic controller has generation/AtomicBoolean protection; original dialogs and inventory have distinct ownership paths.',
                        'Inventory uses finished/volatile closed and repeated worker/main guards, plus release and WebView teardown.',
                        'Native EntitySnaps tag recheck and source CatalogImages token must not be conflated; cold detached proxy delivery remains untested.',
                        'Runtime resource-name lookup and Activity/session recreation are targeted verification gates, not observed defects.'],
            'runtimeClaims':{'AndroidOrGameExecuted':False,'UIShown':False,'JNIInvoked':False,'deployed':False,'productModified':False},
            'limits':['The23 fixtures interpret actual selected DEX methods with Android/factory/View/Companion/JNI stubs; no real visual outcome, native timing or lifecycle certification.',
                      'Modern dispatch Activity epoch/cancellation is not established in the inspected methods; absence here is not a complete-process bug claim.',
                      'EGL/bootstrap/native process lifetime and detailed JNI encoding belong to separate root scopes.',
                      'No billing/API/server action or schema redesign, and no APK/DEX/native/cache mutation.',
                      'Whole APK digest is inherited expected identity, not freshly rehashed here; all15 DEX entries, manifest and inventory asset are freshly bound.',
                      'Source compile lineage is inherited and explicitly qualified; no new Android compilation was performed.'],
            'rawArchivePolicy':'Keep the complete large raw file in the encrypted full research archive. Public snapshot may include only this hash/size and curated evidence for files>600000bytes.',
            'largeRawFiles':[r for r in files if r['publicPolicy']=='archive-only-large-raw'],'files':files}
    target=OUT/'HANDOFF.json';target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({'handoff':pin(target),'files':len(files),'largeRawFiles':len(report['largeRawFiles']),
                      'priorScopes':[r['pinnedFilesVerified']for r in earlier],'fixtures':23,'sealed':True}))
if __name__=='__main__':main()
