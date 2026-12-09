"""Bind bootstrap findings to exact APK payloads, VM limits, source anchors."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,needles=()):
    raw=p.read_bytes();lines=raw.decode('utf8').splitlines();anchors=[]
    for term in needles:
        hits=[i+1 for i,line in enumerate(lines)if term in line];assert hits,(p,term)
        anchors.append({'literal':term,'lines':hits})
    return {'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'anchors':anchors}
def read(name):return json.loads((OUT/name).read_text('utf8'))
def main():
    inv=read('bootstrap-inventory.json');vm=read('nvfopen-finite-vm.json');model=read('model-slot-finite-vm.json');arm32=read('bootstrap-arm32.json');rootVM=read('storage-root-finite-vm.json')
    assert vm['passed'] and vm['testCount']==22 and model['passed'] and rootVM['passed']
    symbolQueries=read('bootstrap-symbol-queries.json')
    rootSymbol=next(r for r in symbolQueries['libGame.so']['symbols']if r['name']=='StorageRootBuffer')
    assert rootSymbol['address']==0x8b46a8
    cache=W/'work/project-study-20261209/study/cache/registry-profiles.json';registry=json.loads(cache.read_text('utf8'))
    with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as apk:
        traw=apk.read('assets/unified/target-manifest.json');praw=apk.read('assets/unified/source-plan.json')
        assert sha(traw)==registry['targetManifestSHA256'];assert sha(praw)==registry['sourcePlanSHA256']
        target={r['path']:r for r in json.loads(traw)['files']};plan={r['path']:r for r in json.loads(praw)['files']}
        row=plan['data/default.dat'];recipe=row['recipe'];assert recipe['source']=='stock'
        source=W/'work/unified-launch-20261206/cache/downloads/Weik-090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b.zip'
        entry='Weik/'+recipe['member']
        with zipfile.ZipFile(source)as archive:
            assert archive.getinfo(entry).file_size<2048
            default=archive.read(entry)
        assert len(default)==target['data/default.dat']['size'] and sha(default)==target['data/default.dat']['sha256']
        defaultLines=[]
        for lineNo,line in enumerate(default.decode('latin1').splitlines(),1):
            clean=line.split('#',1)[0].strip()
            if clean:defaultLines.append({'line':lineNo,'text':clean})
        gta=apk.read('assets/weik-defaults/SAMP/gta.dat')
        assert sha(gta)==target['SAMP/gta.dat']['sha256']
    core=['data/default.ide','SAMP/vehicles.ide','SAMP/peds.ide']
    explicit=registry['profiles']['SAMP/gta.dat']['IDEPaths'];active=core+explicit
    selected=[]
    for row in registry['selected94AcrossAll45IDE']:
        hits=[r for r in row['declarations']if r['path']in active and r['modelName'].casefold()==row['expectedReplacedDFFBase'].casefold()]
        selected.append({'modelID':row['modelID'],'expected':row['expectedReplacedDFFBase'],'candidateDeclarations':hits})
    missing=[r['modelID']for r in selected if not r['candidateDeclarations']];assert not missing
    nativeAnchors=('0x4d9404','0x4d9408','0x4d5a90','0x4d5a98','0x551d40','0x551de8','0x551fc0','0x5525e4','0x31ba14','0x31ba30','0x218ec8','0x1deda4','0x1dee88','0x1deea0','0x1def50','0x1def68','0x1dc9f4','0x1dc9fc','0x1dcc0c','0x1dcc44','0x1dcc7c','0x1dcc1c','0x1dcc54','0x1dcc8c','0x1dcf9c','0x1dcfd0','0x1dd014','0x1c7f70','0x1c7f88','0x1c7fa8','0x1c7fc0','0x1b6980','0x1b6ab4','0x1b6ac0','0x1dc534','0x1dc570','0x5521ac','0x1dcbe4','0x1dcba8')
    report={'schema':'rrp-bootstrap-contract-study-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
            'artifact':'outputs/RUSSIA-RP-2.4.3.apk','APKWholeBodyRehashed':False,
            'nativePayloadSHA256FreshFromActualAPK':{n:r['actualAPKPayloadSHA256']for n,r in inv['libraries'].items()},
            'staticAnalysisABIs':['arm64-v8a','armeabi-v7a'],'finiteVM_ABI':'arm64-v8a',
            'ARM32NativePayloadSHA256FreshFromActualAPK':{n:r['actualAPKPayloadSHA256']for n,r in arm32['libraries'].items()},
            'GameExecuted':False,'hooksInstalled':False,'productModified':False,
            'defaultDat':{'logicalPath':'data/default.dat','recipeSourceArchive':source.relative_to(W).as_posix(),'member':entry,'bytes':len(default),'sha256':sha(default),'directives':defaultLines},
            'coreIDEPayloadPins':[r for r in registry['payloads']if r['path']in core],
            'SAMPgtaDAT':{'bytes':len(gta),'sha256':sha(gta)},
            'candidateSequence':[
                {'stage':1,'call':'InitialiseGame → CGame::Initialise("DATA\\GTA.DAT")','authority':'exact-Game-static-call/literal'},
                {'stage':2,'call':'CGame::Initialise → LoadLevel("DATA\\DEFAULT.DAT") before LoadLevel(argument)','authority':'exact-Game-static-ordered-call'},
                {'stage':3,'call':'default.dat line IDE DATA\\DEFAULT.IDE stays core; DATA\\VEHICLES.IDE / DATA\\PEDS.IDE redirect to SAMP counterparts','authority':'actual-target-payload + exact-MP-static + finite-VM with stubs'},
                {'stage':4,'call':'DATA\\GTA.DAT redirects to SAMP/gta.dat after default.dat returns','authority':'exact-Game-static-order + exact-MP-static + finite-VM with stubs'}],
            'installEdges':['MP JNI_OnLoad0x218ec8→InstallSpecialHooks','InstallSpecialHooks0x1deda4→InjectHooks','dlsym NvFOpen0x1def50 + shadowhook0x1def68','OS_FileOpen dlsym0x1dee88 + shadowhook0x1deea0'],
            'storageRoot':{'authority':'exact NvUtilInit_hook static write after original NvUtilInit','literal':'/storage/emulated/0/RMLT/',
                           'GameStorageRootBufferOffset':'0x8b46a8','writesMP_g_pszStorage':True,
                           'GameStorageRootBufferSymbol':rootSymbol,
                           'finiteVMSyntheticOriginalRootOverwritten':rootVM['originalRootFixture'],
                           'limit':'A Java GAME_PATH move alone does not move the native hardcoded root; runtime hook success remains untested.'},
            'scriptAliases':{'GameLoadLevel':'DATA\\SCRIPT\\SCRIPT.IMG→DATA\\SCRIPT\\SCRIPTV1.IMG',
                             'MP_NvFOpen':'normalized path suffix from offset12: SCRIPTV1.IMG→SAMP/script.img, mainV1.scm→SAMP/main.scm',
                             'payloads':json.loads((OUT/'archive-header-witnesses.json').read_text('utf8'))['smallAliasPayloadsVerifiedAgainstCurrentTarget'],
                             'limits':'APK assets are different consumer namespace; DATA/MAPS/paths.IMG remains no-alias fixture/unknown optional streaming dependency.'},
            'candidate37IDEProfile':{'condition':'Replacement hook installed successfully, this Game bootstrap reached, root/permissions/required files valid, no competing redirects.',
                                     'orderedCoreIDE':core,'explicitSAMPIDE':explicit,'uniqueIDECount':len(set(active)),
                                     'selected94ExpectedNamesMissing':missing,'selected94':selected},
            'pathContract':{'separatorNormalization':'backslash to slash','knownRedirectComparison':'strncasecmp prefix lengths13/17/12 for PEDS/VEHICLES/GTA; not whole-string equality',
                            'unknownPathCase':'preserved in first fopen attempt','failureFallback':'FindGameFile(root, relative), then second fopen when resolver returns nonempty',
                            'resolverStaticEvidence':'opendir/readdir/strcasecmp/closedir per-component scan','resolverRealVMExecuted':False,
                            'SAMPToDataGtaFallbackEstablished':False},
            'duplicateAtomicID':{'authority':'exact AddAtomicModel static store + nominal finite VM with ctor/init stubs','numericLookupSlot':'later successful AddAtomicModel(ID) overwrites ms_modelInfoPtrs[ID]',
                                 'firstObjectFreedInMethod':False,'notProved':['all name/TXD/LOD/streaming state','failure/capacity paths','actual duplicate IDEs loaded on device']},
            'evidence':{
                'registry':pin(cache),'nativeAnnotations':pin(OUT/'bootstrap-annotated.txt',nativeAnchors),
                'scriptAliasArchiveWitnesses':pin(OUT/'archive-header-witnesses.json'),
                'ARM32Annotations':pin(OUT/'bootstrap-arm32.txt',('0x3f37b6','0x3f37b8','0x3f37be','0x3f6ef4','0x17593e','0x1480b8','0x1480ca','0x1480cc','0x1480ce','0x146524','0x146548','0x14656c','0x1467be','0x135a8a','0x135a9e','0x135acc')),
                'NvFOpenVM':pin(OUT/'nvfopen-finite-vm.json'),'modelSlotVM':pin(OUT/'model-slot-finite-vm.json'),
                'storageRootVM':pin(OUT/'storage-root-finite-vm.json'),
                'namedSymbols':pin(OUT/'bootstrap-symbol-queries.json'),
                'inventory':pin(OUT/'bootstrap-inventory.json'),
                'sourceScripts':[pin(p)for p in sorted(OUT.glob('*.py'))]},
            'limits':['Static edges and finite VM are conditional contract evidence, not successful Android/Game initialization.',
                      'Finite VM tested ARM64 only; ARM32 has separately hashed static Thumb CFG/call/literal evidence and no VM execution.',
                      'VM maps≤151552bytes for NvFOpen,45056bytes for AddAtomicModel,57344bytes for NvUtilInit_hook; no whole Game or host guest filesystem.',
                      'Case-insensitive directory resolver is disassembled but its opendir/readdir behavior not run in this pass.',
                      'No DFF geometry, COL, IMG existence, renderer, phone Wake or live streaming visibility proof.',
                      'paths.IMG is absent from target/stock/APK header witnesses and remains a separate optionality/resolver/streaming question, not an asserted bug. SCRIPT.IMG has a proved static alias to present SAMP/script.img.',
                      'No product code/cache binaries changed; first-pass UI RULES/reports remain sealed.']}
    (OUT/'bootstrap-contract.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({'candidateIDE':len(set(active)),'selected94Missing':missing,'NvFOpenTests':vm['testCount'],'contractSHA256':sha((OUT/'bootstrap-contract.json').read_bytes())}))
if __name__=='__main__':main()
