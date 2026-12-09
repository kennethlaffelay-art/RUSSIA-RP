"""Derive small metadata tables and source/recipe witnesses; no asset modification.
Does not reparse any DFF. ZIP reads are bounded JSON members only.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, re, zipfile

OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
R = WS / 'work/resource-import-20261207/models-audit'
LIBRW = WS / 'work/crmp-mobile-rebase-20261206/client/revc-android/native/vendor/librw/src'
CAPTURE = WS / 'work/engine-evening-20261208/lighting/skinned-multi'

def sha(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(p.read_text('utf8'))
def bind(p):
    b = p.read_bytes()
    return {'path': p.relative_to(WS).as_posix(), 'bytes': len(b), 'sha256': sha(b)}
def save(n, d): (OUT/n).write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', 'utf8')
def hist(items): return dict(collections.Counter(map(str, items)))
def line_sites(p, patterns):
    text = p.read_text('utf8')
    return dict(bind(p), sites=[{'line': i, 'pattern': pat, 'text': line.strip()}
        for i, line in enumerate(text.splitlines(), 1) for pat in patterns if pat in line])

def main():
    data = read(OUT/'attributes.json')
    models = data['models']
    assert len(models) == 94
    geos = [g for m in models for g in m['geometry']]
    skins = [s for g in geos for s in g['skin']]
    mats = [s for g in geos for s in g['materials']]
    table = []
    for m in models:
        gs = m['geometry']; ss = [s for g in gs for s in g['skin']]
        ns = [morph['normals'] for g in gs for morph in g['morphs'] if morph['normals']]
        table.append({k: m[k] for k in ('targetID','kind','target','source','sourceContainer',
            'sourceRootBytes','sourceSHA256','candidateSHA256','vertices','triangles','atomicCount')}
            | {'geometryChunks':len(gs),'materialSlots':sum(g['materialSlots'] for g in gs),
            'UVSetGeometryHistogram':hist(g['texcoordSets'] for g in gs),
            'prelitGeometryCount':sum(g['prelightFlag'] for g in gs),
            'zeroLengthNormals':sum(n['zeroLength'] for n in ns),
            'nonUnitNormalsTolerance01':sum(n['outsideUnitLengthTolerance01'] for n in ns),
            'bones':sorted({s['bones'] for s in ss}),
            'positiveFourthWeightVertices':sum(s['verticesWithPositiveFourthWeight'] for s in ss),
            'maxFourthWeight':max((s['maximumFourthWeight'] for s in ss), default=0),
            'UV0DegenerateTrianglesEpsilon1e12':sum(g['UV'][0]['uvDegenerateTrianglesEpsilon1e12'] for g in gs if g['UV']),
            'overlayCounterpartBanks':[a['bank'] for a in m['after']]})
    save('model-table.json', {'schema':'rrp-selected94-compact-model-table-v1',
        'attributes':bind(OUT/'attributes.json'),'rows':table})
    rows = ['Selected 94 DFFs: static decoded attributes, not measured GPU draw calls.',
        'ID\tkind\ttarget\tvertices\ttriangles\tgeometry\tatomics\tmaterials\tUVsets:geometry\tnormal-zero/nonunit\tbones\tfourth-weight-vertices']
    for m in table:
        rows.append('\t'.join(map(str,[m['targetID'],m['kind'],m['target'],m['vertices'],m['triangles'],m['geometryChunks'],
            m['atomicCount'],m['materialSlots'],json.dumps(m['UVSetGeometryHistogram'],separators=(',',':')),
            str(m['zeroLengthNormals'])+'/'+str(m['nonUnitNormalsTolerance01']),','.join(map(str,m['bones'])) or '-',m['positiveFourthWeightVertices']])))
    (OUT/'model-table.txt').write_text('\n'.join(rows)+'\n','utf8')

    chunks = collections.Counter()
    for m in models: chunks.update(m['chunkIDs'])
    normal_rows=[{k:m[k] for k in ('targetID','target','zeroLengthNormals','nonUnitNormalsTolerance01')}
                 for m in table if m['zeroLengthNormals'] or m['nonUnitNormalsTolerance01']]
    supplemental = {'schema':'rrp-selected94-supplemental-attributes-v1',
        'chunkIDCounts':dict(chunks),
        'coreRGBAOnly':True, 'extraNightVertexColorChunk0x253f2f9Count':chunks.get('0x253f2f9',0),
        'opaqueExtensionsStillPresent':True,
        'materialRGBAAlphaHistogram':hist(m.get('RGBA',[0,0,0,255])[3] for m in mats),
        'materialTexturedCount':sum(m.get('textured',False) for m in mats),
        'materialStructureBytesHistogram':hist(m['structBytes'] for m in mats),
        'logicalDecodedVertexBytesPerGeometryHistogram':hist(g['logicalCoreVertexAttributeBytes'] for g in geos),
        'logicalDecodedCoreVertexBytes':sum(g['logicalCoreVertexAttributeBytes']*g['vertices'] for g in geos),
        'notMeasuredGPUStride':True,
        'maxAbsSkinWeightSumError':max(s['maxAbsWeightSumError'] for s in skins),
        'negativeSkinWeightComponents':sum(s['negativeWeightComponents'] for s in skins),
        'declaredMaxWeightsHistogram':hist(s['declaredMaxWeights'] for s in skins),
        'rawUVFallbackBothFlagsAmbiguityCount':sum(((int(g['flags'],16)>>16)&255)==0 and int(g['flags'],16)&0x84==0x84 for g in geos),
        'normalLengthReviewModels':normal_rows,
        'noUVGeometries':[{'targetID':m['targetID'],'target':m['target'],
            'geometryIndex':g['index'],'vertices':g['vertices'],'triangles':g['triangles']}
            for m in models for g in m['geometry'] if g['texcoordSets']==0],
        'topAtomicCounts':[{k:m[k] for k in ('targetID','target','vertices','triangles','atomicCount','materialSlots')}
                           for m in sorted(table,key=lambda m:m['atomicCount'],reverse=True)[:10]],
        'limits':['Normal tolerance is abs(length-1)>0.01; zero length threshold 1e-8.',
            'Fourth-positive-weight and weighted-index statistics use epsilon 1e-6.',
            'UV determinant threshold 1e-12 is a static screen-independent review indicator.',
            'Counts do not establish active material modes, loaded frame, draw calls, performance or asset defects.']}
    save('supplemental.json',supplemental)

    cache_evidence=WS/'work/project-study-20261209/study/cache/evidence.json'
    ce=read(cache_evidence); manifest=read(R/'production-overlay-manifest.json')
    overlay={r['path']:r for r in manifest['files'] if r['path'].endswith('.img')}
    apk=WS/ce['APK']['path']; witnesses=[];members=[]
    with zipfile.ZipFile(apk) as z:
        for name,expected in [('assets/unified/target-manifest.json',ce['cacheTarget']['PIN']),
                              ('assets/unified/source-plan.json',ce['cacheTarget']['sourcePlanSHA256'])]:
            assert z.getinfo(name).file_size<1024*1024
            b=z.read(name);assert sha(b)==expected
            members.append({'member':name,'bytes':len(b),'sha256':sha(b),'freshMemberHash':True})
            obj=json.loads(b)
            if name.endswith('target-manifest.json'): target={r['path']:r for r in obj['files']}
            else: plan={r['path']:r for r in obj['files']};sources=obj['sources']
    recipe_rows={r['path']:r for r in ce['resourcePack']['rows']}
    for name,row in overlay.items():
        t,p=target[name],plan[name];step=p['recipe']['step']
        assert (row['size'],row['sha256'])==(t['size'],t['sha256'])==(p['size'],p['sha256'])
        assert (step['outputBytes'],step['outputSHA256'])==(row['size'],row['sha256'])
        r=recipe_rows[name]
        assert r['recipeSHA256'] in step['payload']
        witnesses.append({'path':name,'bytes':row['size'],'wholeFileSHA256':row['sha256'],
            'overlayAndAPKTargetAndSourcePlanOutputPinsEqual':True,
            'recipeSHA256':r['recipeSHA256'],'recipePayload':step['payload'],
            'recipeMemberHashInheritedFromCacheEvidence':True,
            'wholeFileRehashedInThisScope':False})
    save('cache-provenance.json',{'schema':'rrp-selected94-current-cache-provenance-v1',
        'createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed_pin_linkage_not_phone_install',
        'APK':dict(ce['APK'],wholeAPKHashInheritedFromCacheEvidence=True,wholeAPKRehashedInThisScope=False),
        'cacheEvidence':bind(cache_evidence),'APKMembers':members,'cacheTarget':ce['cacheTarget'],
        'resourcePack':sources['resourcePack'],'banks':witnesses,
        'sourceBanksReceipt':bind(R/'extracted-resources.json'),
        'sourceBanks':read(R/'extracted-resources.json'),
        'limits':['94 per-DFF source and 127 overlay payload hashes were freshly checked by inspect_selected.py.',
                  'Current APK embedded target/source-plan pins were freshly checked; whole APK, pack and IMG hashes are inherited pins.',
                  'The recipe content/tile checks are inherited from separately hashed cache/evidence.json, not repeated here.',
                  'No phone Wake folder/install contents or loaded game frame were observed.']})

    vertex=CAPTURE/'captured/flags-000060c2-bones32-quality3.vertex.glsl'
    capture=read(CAPTURE/'capture-proof.json');gen=read(CAPTURE/'generation-proof.json')
    qual=read(CAPTURE/'skinned-multi-qualification.json')
    assert sha((CAPTURE/'capture-proof.json').read_bytes())==gen['captureProofSHA256']
    for n in ('capture_profiles.py','capture-proof.json','generation-proof.json'):
        assert sha((CAPTURE/n).read_bytes())==qual['sourceAndEvidenceSHA256'][n]
    row=next(r for r in capture['profiles'] if r['flags']=='0x60c2' and r['controlledRQMaxBones']==32 and r['controlledGameQuality']==3)
    text=vertex.read_text('utf8');assert sha(vertex.read_bytes())==row['stages']['vertex']['sha256']
    main=text.split('void main()',1)[1]
    assert 'Bones[96]'in text and 'BlendIndexArray.w'not in main and 'BoneWeight.w'not in main
    matrix_lines=re.findall(r'Btl\s*\[([012])\]\s*(\+?=)\s*Bones\[BlendIndexArray\.([xyz])\*3(?:\+[12])?\]\s*\*\s*BoneWeight\.([xyz])',main)
    assert len(matrix_lines)==9 and all(index==weight for _,_,index,weight in matrix_lines)
    assert all(len([r for r in matrix_lines if r[2]==axis])==3 for axis in 'xyz')
    assert len(re.findall(r'Bones\[BlendIndexArray\.',main))==9
    assert len(re.findall(r'BoneWeight\.[xyzw]',main))==9
    current_inventory=WS/'work/project-study-20261209/study/engine/skin-variants/profile-influences-v1.json'
    inventory=read(current_inventory)
    current_header=WS/inventory['sourceHeader']['path']
    current_build=read(WS/inventory['buildReport']['path'])
    assert bind(current_header)['sha256']==inventory['sourceHeader']['sha256']==current_build['sourceSHA256']['lighting/known_skin_profiles.h']
    assert inventory['profilePairs']==28 and inventory['influenceGroups']=={'3':10,'4':18}
    assert sum('w'in p['matrixContributionIndices'] and 'w'in p['weightComponents']for p in inventory['profiles'])==18
    save('shader-compatibility.json',{'schema':'rrp-selected94-captured-skin-variant-boundary-v1',
        'status':'captured_variant_has_three_contributions_only','shader':bind(vertex),
        'sourceProof':bind(CAPTURE/'capture-proof.json'),'captureScript':bind(CAPTURE/'capture_profiles.py'),
        'generationProof':bind(CAPTURE/'generation-proof.json'),'qualificationReceipt':bind(CAPTURE/'skinned-multi-qualification.json'),
        'currentKnownProfileInventory':dict(bind(current_inventory),profilePairs=inventory['profilePairs'],
            influenceGroups=inventory['influenceGroups'],sourceHeader=bind(current_header),
            sourceHeaderMatchesPinnedBuildReport=True,
            statement='Current known-profile header already contains four-influence variants; historical xyz capture is not exhaustive.'),
        'producerInputMP_SHA256':capture['multiplayerSHA256'],'producerInputGame_SHA256':capture['gameSHA256'],
        'controls':{k:row[k] for k in ('flags','controlledRQMaxBones','controlledGameQuality')},
        'matrixContributions':['x','y','z'],'matrixArrayVec4Slots':96,'threeVec4PerBone':True,
        'fourthIndexFetchPresent':False,'fourthWeightPresent':False,'handwrittenRemainderContributionPresent':False,
        'textReview':'Whole main() constructs Btl from x/y/z only. Constant homogeneous Btl[3] is not a fourth weighted matrix.',
        'selectedAssets':{'skins':len(skins),'skinsWithFourthWeights':sum(s['verticesWithPositiveFourthWeight']>0 for s in skins),
            'fourthWeightVertices':sum(s['verticesWithPositiveFourthWeight']for s in skins),
            'maxFourthWeight':max(s['maximumFourthWeight']for s in skins)},
        'conclusion':'This exact captured variant is not a universal four-influence implementation; preserve four weights and qualify actual variant selection.',
        'limits':['Capture is controlled historical builder/rewriter evidence, not observation of current APK VBOs or real geometry shader selection.',
                  'No current runtime deformation defect, universal 32-bone limit, or physical GPU/phone PASS is claimed.',
                  'No native builder, emulator, Game, GLES or shader compiler was executed by this study.']})

    files={'geometry.cpp':['numTexCoordSets =','PRELIT','hasNormals','MatStreamData','SurfaceProperties','mat->color ='],
           'skin.cpp':['numBones, numUsedBones','oldFormat','read8(skin->indices','read32(skin->weights'],
           'rwobjects.h':['TEXTURED   ','PRELIT','NORMALS','TEXTURED2','TexCoords *texCoords','MorphTarget *morphTargets']}
    save('local-source-evidence.json',{'schema':'rrp-selected94-format-reference-v1',
        'sources':[line_sites(LIBRW/n,p)for n,p in files.items()],
        'scope':'Vendored librw stream layout reference only; not proof this reVC library renders the active SAMP/CRMP models.'})
    print(json.dumps({'models':len(table),'bankPinLinks':len(witnesses),'threeWeightContributions':len(matrix_lines),
        'extraNightColorChunks':chunks.get('0x253f2f9',0),'sourceReparse':False}))

if __name__=='__main__':main()
