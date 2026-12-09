"""Pin primary GLES reference and seal owned reports without repeating fixtures."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, urllib.request
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    dest=R/'HANDOFF.json';assert not dest.exists()
    source=R/'SOURCES.json';assert not source.exists()
    url='https://raw.githubusercontent.com/KhronosGroup/OpenGL-Registry/main/specs/es/2.0/es_full_spec_2.0.pdf'
    with urllib.request.urlopen(url,timeout=25)as response:pdf=response.read(4*1024**2)
    assert pdf.startswith(b'%PDF')and len(pdf)<4*1024**2
    inherited=[]
    for abi in('arm64-v8a','armeabi-v7a'):
        path=R.parents[2]/'cache/sampler-policy'/('draw-state-'+abi+'.json')
        inherited.append({'path':path.relative_to(R.parents[3]).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),
            'scope':'Reuse exact static SetupDrawState body; no disassembly or sampler fixtures repeated.'})
    source.write_text(json.dumps({'createdUTC':datetime.now(timezone.utc).isoformat(),
        'primaryReferences':[{'url':url,'canonicalURL':'https://registry.khronos.org/OpenGL/specs/es/2.0/es_full_spec_2.0.pdf','bytes':len(pdf),'sha256':sha(pdf),
            'revision':'OpenGL ES2.0.25,2010-11-02','sections':['2.8 vertex arrays','2.10 vertex shader attribute binding'],
            'fullSourceSavedOrRedistributed':False}],
        'failedAlternativeURLsUsedAsEvidence':False,
        'failedAlternativeURLs':['https://registry.khronos.org/OpenGL-Refpages/es2.0/xhtml/glBindAttribLocation.xml','https://registry.khronos.org/OpenGL-Refpages/es2.0/xhtml/glVertexAttribPointer.xml','https://registry.khronos.org/OpenGL/specs/es/2.0/es_full_spec_2.0.pdf (urllib HTTP403; web reference read succeeded)'],
        'inheritedStaticEvidence':inherited},indent=2)+'\n',encoding='utf8')
    finite=json.loads((R/'attribute-prefix-finite-v2.json').read_text('utf8'))
    binding=json.loads((R/'attribute-bindings-static-v2.json').read_text('utf8'))
    assert finite['status']=='passed'and sum(v['caseCount']for v in finite['ABIs'].values())==16
    assert all(v['allSevenNamesAndIndicesResolved']for v in binding['ABIs'].values())
    rows=[]
    for p in sorted(R.rglob('*')):
        if not p.is_file()or'__pycache__'in p.parts:continue
        b=p.read_bytes();assert len(b)<600000
        if p.suffix=='.json':json.loads(b)
        rows.append({'path':p.relative_to(R.parents[5]).as_posix(),'bytes':len(b),'sha256':sha(b)})
    handoff={'schema':'rrp-skin-attribute-selection-followup-handoff-v1',
        'createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed',
        'files':rows,'fileCount':len(rows),'finiteCases':16,'resolvedBindingsPerABI':7,
        'previousFailedOrPartialEvidenceRetained':True,'currentDrawOrPhysicalGameQualified':False,
        'productionOrSharedRuntimeChanged':False,'selfExcluded':True}
    dest.write_text(json.dumps(handoff,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'files':len(rows),'HANDOFF_SHA256':sha(dest.read_bytes()),'referenceSHA256':sha(pdf)}))
if __name__=='__main__':main()
