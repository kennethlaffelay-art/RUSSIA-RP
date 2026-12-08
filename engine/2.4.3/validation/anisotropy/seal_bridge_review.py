"""Seal completed read-only source review; validate existing receipts, run no VM/GL/OS installs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
WS = OUT.parents[3]
BRIDGE = WS / 'work/engine-late-20261208/sampler-bridge'
CORE = WS / 'work/engine-late-20261208/sampler'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text('utf8'))

def artifact(path):
    return {'path':path.relative_to(WS).as_posix(), 'sha256':sha(path), 'bytes':path.stat().st_size}

def main():
    assert len(sys.argv) == 2, 'Require independently approved frozen sampler_bridge.cpp SHA256'
    approved = sys.argv[1]
    assert len(approved) == 64 and sha(BRIDGE/'sampler_bridge.cpp') == approved
    handoff = read(BRIDGE/'handoff.json')
    for name, binding in handoff['files'].items():
        path=BRIDGE/name
        assert sha(path)==binding['sha256'] and path.stat().st_size==binding['bytes'], name
    for name, pin in handoff['coreSource'].items():
        assert sha(CORE/name)==pin, name
    compile_report = read(BRIDGE/'compile-check.json')
    adapter = read(BRIDGE/'adapter-vm.json')
    transport = read(BRIDGE/'transport-vm.json')
    calls = read(BRIDGE/'sampler-direct-calls.json')
    assert compile_report['passed'] and adapter['passed'] and transport['passed'] and calls['passed']
    for report in (compile_report,adapter):
        for name,pin in report['sourceSHA256'].items():
            assert sha(BRIDGE/name)==pin,(name,'stale source')
    assert sha(BRIDGE/'probe_transport.py')==transport['sourceSHA256']
    assert sha(BRIDGE/'scan_sampler_calls.py')==calls['sourceSHA256']
    assert adapter['installedProductionHooks']==0 and adapter['actualEGLGLOrOSExecuted'] is False
    assert transport['installedHooks']==0 and transport['actualGLDriverExecuted'] is False
    assert not compile_report['linkOrLiveInstallationClaimed']
    objects=[]
    for row in compile_report['objects']:
        path=BRIDGE/(row['abi']+'-sampler_bridge.o')
        assert row['passed'] and sha(path)==row['objectSHA256'] and path.stat().st_size==row['bytes']
        assert '-ffast-math' not in row['command'] and '-Ofast' not in row['command']
        objects.append(artifact(path))
    abi_counts={}
    for abi,row in adapter['ABIs'].items():
        fixture=BRIDGE/(abi+'-probe_adapter.so')
        assert row['passed'] and sha(fixture)==row['fixtureSHA256']
        assert len(row['cases'])==13 and len(row['publicationFaultCases'])==9
        assert all(c['passed'] for c in row['cases']+row['publicationFaultCases'])
        publication=[c for c in row['cases'] if 'publication-window' in c['name']]
        assert len(publication)==1 and publication[0]['observations']['originalCalls']==1
        assert publication[0]['observations']['extraQueries']==0
        assert publication[0]['observations']['writes']==0
        abi_counts[abi]={'actualCompiledHookCases':len(row['cases']),
            'injectedPublicationFaultCases':len(row['publicationFaultCases'])}
        objects.append(artifact(fixture))
    assert len(abi_counts)==2
    source=(BRIDGE/'sampler_bridge.cpp').read_text('utf8')
    assert 'const bool exact=enabled&&caller==minimumReturn;' in source
    source_names=('sampler_bridge.cpp','sampler_bridge.h','sampler_dispatch.h','publish_guard.h',
        'bridge_platform.h','sha256.h','probe_adapter.cpp','probe_adapter.py','probe_transport.py',
        'scan_sampler_calls.py','inventory_native.py')
    source_binding={(BRIDGE/n).relative_to(WS).as_posix():sha(BRIDGE/n) for n in source_names}
    source_binding.update({(CORE/n).relative_to(WS).as_posix():sha(CORE/n) for n in ('sampler_core.h','sampler_core.cpp')})
    source_binding[Path(__file__).resolve().relative_to(WS).as_posix()]=sha(Path(__file__))
    component=OUT/'independent-qualification.json'
    assert read(component)['status']=='passed' and not read(component)['nativeIntegrationQualified']
    artifacts={name:artifact(BRIDGE/name) for name in ('handoff.json','compile-check.json',
        'adapter-vm.json','transport-vm.json','native-inventory.json','sampler-direct-calls.json','CONTRACT.ru.txt')}
    artifacts['separateActualHostGLComponent']=artifact(component)
    artifacts.update({p['path'].rsplit('/',1)[-1]:p for p in objects})
    result={'schema':'rrp-late-sampler-bridge-independent-review-v1','status':'passed',
        'createdUTC':datetime.now(timezone.utc).isoformat(),
        'scope':'Read-only independent review of frozen ARM32/ARM64 sampler bridge source, caller/ownership/forwarding/publication safety, plus validation of current author-generated finite CPU receipts. No new VM, GPU, OS hook installation, or APK testing in this review.',
        'sourceBinding':source_binding,'artifactBinding':artifacts,
        'completedReviewChecks':[
            'Exact pinned Game/MP file identities, native consumer symbol/body/size, canonical ARM return-PC, exact one Game relocation slot and trusted EGL/GLES export owners are fail-soft gates.',
            'Inactive, foreign-caller and recursive entry forwards typed original arguments directly through an atomic acquired original; immutable installation metadata is read only after acquired active=true.',
            'Eligible core owns the sole original forwarding call, then guarded context callback rechecks active/owned slot/full consumer body/related callback slots before any additional GL query.',
            'Thread-local recursion does not erase the outer scope; no installation mutex spans original or EGL/GLES callbacks.',
            'Original is release-published before GOT CAS; resident forwarding metadata is never rewritten after a wrapper could have been observed, including failed restore/rollback.',
            'Writable page change is limited to one readable nonexecuting GOT page; CAS refuses foreign pointers; restore failure attempts only own-pointer rollback and a second protection restore.',
            'Permanent protection-restoration refusal is exposed by finalRestored=false and does not masquerade as full rollback; no foreign pointer is overwritten.',
            'Disable prevents subsequent qualified entry; resident wrapper remains and existing anisotropy is intentionally not reset.',
            'Frozen source, strict ARM objects, native transport and 44 compiled-adapter case receipts match their current file hashes; this review did not rerun or expand those tests.',
            'Existing independent Intel ANGLE state/liveness/error and real BC1 perspective quality qualification is linked separately; no actual ES2 driver qualification is inferred.'
        ],
        'resolvedReviewFinding':{'publicationWindow':'Inactive dispatch previously depended on unpublished non-atomic API/caller metadata. Final code uses atomic-original passthrough and short-circuit active gating before minimumReturn access.',
            'regressionWitness':'Actual compiled hook executes with api.originalParameteri poisoned null while active=false and still forwards exactly once through the valid atomic original.'},
        'referencedAuthorEvidence':{'transportCases':handoff['qualification']['nativeTransportCases'],
            'compiledAdapterCases':sum(sum(v.values())for v in abi_counts.values()),'perABI':abi_counts,
            'independentRerunPerformed':False},
        'productionInstallationVerified':False,'actualGameFrameVerified':False,
        'physicalPhoneVerified':False,'actualES2DriverQualified':False,
        'limits':[
            'The native CPU harness seeds synthetic module/GOT/body data and stubs EGL/GL, TLS allocation and OS publication operations; it does not execute dynamic-linker installation or real mprotect failure.',
            'The source guard assumes conforming resident Game/MP/system modules and a stable current driver. Arbitrary concurrent foreign code/GOT writers, unloading modules, and exclusion leases are not proved.',
            'Calls already in flight can complete around disable or foreign-writer transitions; no global concurrent no-write instant is claimed.',
            'Anisotropy is persistent per-texture state triggered opportunistically by eligible native MIN commands. Later native commands can overwrite it; no native-cache coherence or UI/HUD exclusion is claimed.',
            'No Game world, Android driver installation, physical ARM device, FPS, performance or universally improved image-quality result is claimed.',
            'Final linked scene dependencies/source pins, parent lifecycle integration and APK/release verification remain separate gates.'
        ]}
    # Refuse to seal if any reviewed source raced while reading the evidence.
    assert all(sha(WS/path)==pin for path,pin in source_binding.items())
    assert all(artifact(WS/b['path'])==b for b in artifacts.values())
    target=OUT/'bridge-independent-review.json'
    assert not target.exists(), 'Preserve an existing immutable review instead of overwriting'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({'status':'passed','path':target.relative_to(WS).as_posix(),'sha256':sha(target),
        'compiledAdapterCases':result['referencedAuthorEvidence']['compiledAdapterCases']}))

if __name__=='__main__':main()
