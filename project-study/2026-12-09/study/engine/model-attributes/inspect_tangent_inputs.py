"""A second, distinct bounded question: UV/position degeneracy and used normals.
No tangent generation, asset export or cache edit. Only selected94 source payloads.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, math, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
R=WS/'work/resource-import-20261207/models-audit'
sys.path.insert(0,str(R))
import inspect_dff as dff

def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    assert sha(Path(dff.__file__).read_bytes())=='93c4846f9cdfb5ee206ed05625b037700cc2614bdb52d1a7aa9e1423d035abc5'
    attrs=json.loads((OUT/'attributes.json').read_text('utf8'))
    index=json.loads((R/'model-entry-index.json').read_text('utf8'))
    by={(r['container'],r['name'].lower()):r for r in index}
    handles={c:(R/'extracted'/c).open('rb')for c in ('CARS.img','SKINS.img')}
    models=[];bytes_read=0
    try:
        for model in attrs['models']:
            e=by[(model['sourceContainer'],model['source'].lower())]
            f=handles[model['sourceContainer']];f.seek(e['offset']);head=f.read(12)
            cid,size,version=struct.unpack('<3I',head)
            assert cid==0x10 and size+12<=16*1024**2 and size+12<=e['allocatedBytes']
            data=head+f.read(size);assert len(data)==size+12 and sha(data)==model['sourceSHA256']
            bytes_read+=len(data)
            root=dff.chunks(data,0,len(data))[0];gl=dff.child(root,0x1a)
            geometries=[]
            for gi,g in enumerate(x for x in gl['children']if x['id']==0xf):
                st=dff.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',data,p);p+=16
                assert not(flags&0x1000000) and nm==1
                nuv=(flags>>16)&255 or (2 if flags&0x80 else 1 if flags&4 else 0)
                if flags&8:p+=nv*4
                uv=[list(struct.iter_unpack('<2f',memoryview(data)[p+i*nv*8:p+(i+1)*nv*8]))for i in range(nuv)]
                p+=nuv*nv*8
                triangles=list(struct.iter_unpack('<4H',memoryview(data)[p:p+nt*8]));p+=nt*8
                hasv,hasn=struct.unpack_from('<II',data,p+16);p+=24;assert hasv and hasn
                positions=list(struct.iter_unpack('<3f',memoryview(data)[p:p+nv*12]));p+=nv*12
                normals=list(struct.iter_unpack('<3f',memoryview(data)[p:p+nv*12]));p+=nv*12
                assert p==st['end']
                zero={i for i,n in enumerate(normals)if sum(x*x for x in n)<1e-16}
                nonunit={i for i,n in enumerate(normals)if abs(math.sqrt(sum(x*x for x in n))-1)>0.01}
                counts=collections.Counter();used=set();used_nonzeroarea=set();uvcounts=[collections.Counter()for _ in range(nuv)]
                for v1,v0,material,v2 in triangles:
                    ids=(v0,v1,v2);used.update(ids)
                    a,b,c=(positions[i]for i in ids)
                    e0=tuple(b[i]-a[i]for i in range(3));e1=tuple(c[i]-a[i]for i in range(3))
                    cross=(e0[1]*e1[2]-e0[2]*e1[1],e0[2]*e1[0]-e0[0]*e1[2],e0[0]*e1[1]-e0[1]*e1[0])
                    cross2=sum(x*x for x in cross);edgeprod=sum(x*x for x in e0)*sum(x*x for x in e1)
                    repeated=len(set(ids))<3;position_zero=cross2==0
                    near=position_zero or cross2<=edgeprod*1e-20
                    counts['triangles']+=1;counts['repeatedIndexTriangles']+=repeated
                    counts['exactZeroAreaPositionTriangles']+=position_zero;counts['relativeNearZeroAreaPositionTriangles']+=near
                    if not near:used_nonzeroarea.update(ids)
                    for ui,coords in enumerate(uv):
                        (x,y),(s,t),(m,n)=(coords[i]for i in ids)
                        det=(s-x)*(n-y)-(t-y)*(m-x);ud=abs(det)<=1e-12
                        uc=uvcounts[ui];uc['triangles']+=1;uc['UVDeterminantNearZero']+=ud
                        uc['UVNearZeroAndPositionNearZero']+=ud and near
                        uc['UVNearZeroAndPositionNondegenerate']+=ud and not near
                        uc['UVNondegenerateAndPositionNondegenerate']+=not ud and not near
                        uc['UVPositiveDeterminantNondegeneratePosition']+=not near and det>1e-12
                        uc['UVNegativeDeterminantNondegeneratePosition']+=not near and det< -1e-12
                geometries.append({'geometry':gi,'vertices':nv,**dict(counts),
                    'unreferencedVertexCount':nv-len(used),'zeroNormalVertexCount':len(zero),
                    'zeroNormalReferencedByAnyTriangle':len(zero&used),
                    'zeroNormalReferencedByNondegeneratePositionTriangles':len(zero&used_nonzeroarea),
                    'nonunitNormalReferencedByNondegeneratePositionTriangles':len(nonunit&used_nonzeroarea),
                    'UV':[{'set':i,**dict(row)}for i,row in enumerate(uvcounts)]})
            models.append({'targetID':model['targetID'],'kind':model['kind'],'target':model['target'],
                'sourceSHA256':model['sourceSHA256'],'geometry':geometries})
    finally:
        for f in handles.values():f.close()
    gs=[g for m in models for g in m['geometry']]
    metrics=('triangles','repeatedIndexTriangles','exactZeroAreaPositionTriangles','relativeNearZeroAreaPositionTriangles',
             'unreferencedVertexCount','zeroNormalVertexCount','zeroNormalReferencedByAnyTriangle',
             'zeroNormalReferencedByNondegeneratePositionTriangles','nonunitNormalReferencedByNondegeneratePositionTriangles')
    totals={k:sum(g[k]for g in gs)for k in metrics}
    uvkeys=('triangles','UVDeterminantNearZero','UVNearZeroAndPositionNearZero','UVNearZeroAndPositionNondegenerate',
            'UVNondegenerateAndPositionNondegenerate','UVPositiveDeterminantNondegeneratePosition','UVNegativeDeterminantNondegeneratePosition')
    totals['UVSetTotals']=[{'set':ui,**{k:sum(u[k]for g in gs for u in g['UV']if u['set']==ui)for k in uvkeys}}
                          for ui in range(2)]
    assert totals['UVSetTotals'][0]['UVDeterminantNearZero']==attrs['summary']['UV0DegenerateTriangleCount']
    result={'schema':'rrp-selected94-tangent-input-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
        'status':'passed_bounded_static_review','selectedSourcePayloadsRead':len(models),'sourcePayloadBytesRead':bytes_read,
        'thresholds':{'zeroNormalSquaredLength':1e-16,'nonunitNormalAbsLengthError':0.01,
            'UVAbsDeterminant':1e-12,'positionCrossSquaredRelativeToEdgeLengthProduct':1e-20},
        'totals':totals,'models':models,
        'limits':['Distinct follow-up question; selected94 source DFFs read again, historical723 not reparsed.',
            'UV determinant sign is chart orientation only; it is not an exporter coordinate-system defect.',
            'Near-degenerate classifications depend on documented thresholds and are not asset rejection rules.',
            'Zero-area or unused geometry may be intentional LOD/damage/dummy content; runtime selection unobserved.',
            'No tangents, asset patch, shader compile, Game/GPU or cache activation performed.']}
    (OUT/'tangent-inputs.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps(totals))
if __name__=='__main__':main()
