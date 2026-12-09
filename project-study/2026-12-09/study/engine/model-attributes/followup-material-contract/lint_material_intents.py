"""Read-only study prototype, NOT a game material manifest or shader selector.
Reject obvious source-attribute incompatibilities before an isolated candidate build.
Never loads a shader, model, engine, plugin or credentials. All files remain metadata.
"""
from pathlib import Path
import argparse,copy,hashlib,json,math,sys

HERE=Path(__file__).resolve().parent
AUDIT=HERE.parent

def sha(b):return hashlib.sha256(b).hexdigest()
def finite_number(x):
    if not isinstance(x,(int,float))or isinstance(x,bool):return False
    try:return math.isfinite(x)
    except(OverflowError,TypeError):return False
def index_value(x):return isinstance(x,int)and not isinstance(x,bool)and x>=0
def load_inventory():
    raw=(AUDIT/'attributes.json').read_bytes()
    manifest=json.loads((AUDIT/'MODEL-ATTRIBUTES-MANIFEST.json').read_text('utf8'))
    expected=next(r for r in manifest['files']if r['path'].endswith('/attributes.json'))
    assert sha(raw)==expected['sha256']and len(raw)==expected['bytes']
    attrs=json.loads(raw);index={}
    for model in attrs['models']:
        for geo in model['geometry']:
            for mat in geo['materials']:
                key=(model['kind'],model['targetID'],geo['index'],mat['index'])
                assert key not in index
                index[key]=(model,geo,mat)
    return {'attributesSHA256':sha(raw),'materialChunkEntries':len(index)},index

def lint(plan,meta,index):
    errors=[];reviews=[];checked=0;seen=set()
    def error(code,at):errors.append({'code':code,'entry':at})
    if not isinstance(plan,dict):return {'staticVerdict':'REJECTED','errors':[{'code':'PLAN_NOT_OBJECT','entry':None}],
        'qualification':'NOT_QUALIFIED','reviews':[],'entriesChecked':0}
    if plan.get('schema')!='rrp-material-intents-study-v1':error('SCHEMA_MISMATCH',None)
    if plan.get('attributesSHA256')!=meta['attributesSHA256']:error('SOURCE_PIN_MISMATCH',None)
    rows=plan.get('entries')
    if not isinstance(rows,list):error('ENTRIES_NOT_ARRAY',None);rows=[]
    if len(rows)>4000:error('ENTRY_BUDGET',None);rows=[]
    if not rows:error('NO_ENTRIES',None)
    for i,row in enumerate(rows):
        if not isinstance(row,dict):error('ENTRY_NOT_OBJECT',i);continue
        kind=row.get('kind');mid=row.get('targetID');gi=row.get('geometryIndex');mi=row.get('materialChunkIndex')
        if kind not in('ped','vehicle')or not all(index_value(x)for x in(mid,gi,mi)):
            error('INVALID_MATERIAL_KEY',i);continue
        key=(kind,mid,gi,mi)
        if key in seen:error('DUPLICATE_MATERIAL_KEY',i);continue
        seen.add(key)
        if key not in index:error('UNKNOWN_MATERIAL_KEY',i);continue
        model,geo,mat=index[key];checked+=1
        if row.get('candidateDFFSHA256')!=model['candidateSHA256']:error('MODEL_PIN_MISMATCH',i)
        required_uv=row.get('requiredUVSet')
        if required_uv is not None and(not index_value(required_uv)or required_uv>=geo['texcoordSets']):
            error('REQUIRED_UV_SET_ABSENT',i)
        vertex_color=row.get('vertexColorInput')
        if vertex_color not in('none','constant','core_prelit'):error('VERTEX_COLOR_POLICY_UNKNOWN',i)
        elif vertex_color=='core_prelit'and not geo['prelightFlag']:error('REQUIRED_PRELIT_ABSENT',i)
        if vertex_color=='constant':
            c=row.get('constantVertexRGBA')
            if not isinstance(c,list)or len(c)!=4 or not all(finite_number(x)and 0<=x<=1 for x in c):
                error('INVALID_CONSTANT_VERTEX_RGBA',i)
        skin=geo['skin']
        influences=row.get('shaderInfluences');palette=row.get('shaderBonePalette')
        if skin:
            expected=max(int(k)for s in skin for k,n in s['positiveInfluenceHistogramEpsilon1e6'].items()if n)
            if not index_value(influences)or influences<expected:error('INSUFFICIENT_SHADER_INFLUENCES',i)
            # Some shaders fetch zero-weight slots unconditionally; require all raw indices in range.
            highest=max(s['maxRawBoneIndexIncludingZeroWeightSlots']for s in skin)
            if not index_value(palette)or palette<=highest:error('INSUFFICIENT_SHADER_BONE_PALETTE',i)
        elif influences is not None or palette is not None:error('SKIN_REQUIREMENT_ON_NON_SKIN_GEOMETRY',i)
        mode=row.get('mode')
        if mode not in('preserve_legacy','normal_map','pbr'):error('MATERIAL_MODE_UNKNOWN',i)
        if mode in('normal_map','pbr'):
            if required_uv is None:error('MAP_MODE_REQUIRES_EXPLICIT_UV',i)
            if row.get('tangentPolicy')not in('authored_basis','qualified_generated_basis','qualified_derivative_basis'):
                error('TANGENT_POLICY_REQUIRED',i)
            maps=row.get('authoredMaps')
            if not isinstance(maps,list)or not maps:error('AUTHORED_MAP_METADATA_REQUIRED',i)
            else:
                for mapping in maps:
                    if not isinstance(mapping,dict):error('MAP_NOT_OBJECT',i);continue
                    if mapping.get('semantic')not in('base_color','normal','roughness','metallic','occlusion','emissive'):
                        error('MAP_SEMANTIC_UNKNOWN',i)
                    digest=mapping.get('sha256')
                    if not isinstance(digest,str)or len(digest)!=64 or any(c not in'0123456789abcdef'for c in digest):
                        error('MAP_HASH_REQUIRED',i)
                    if mapping.get('colorSpace')not in('linear','sRGB'):error('MAP_COLOR_SPACE_REQUIRED',i)
                    if mapping.get('semantic')in('normal','roughness','metallic','occlusion')and mapping.get('colorSpace')!='linear':
                        error('NUMERIC_MATERIAL_MAP_MARKED_SRGB',i)
                # This linter checks declared intent only; it does not verify map images, channel layout or native format support.
        alpha=row.get('alphaPolicy')
        if alpha not in('preserve_legacy','qualified_opaque','qualified_mask','qualified_blend'):error('ALPHA_POLICY_UNKNOWN',i)
        if alpha!='preserve_legacy':reviews.append({'code':'ALPHA_PASS_REQUIRES_EXTERNAL_QUALIFICATION','entry':i})
        if mode!='preserve_legacy':reviews.append({'code':'AUTHORED_SEMANTICS_AND_UPLOAD_NOT_VERIFIED','entry':i})
        reviews.append({'code':'ACTUAL_PASS_SELECTOR_AND_VBO_BINDING_NOT_OBSERVED','entry':i})
    return {'schema':'rrp-material-intents-static-lint-v1','staticVerdict':'REJECTED'if errors else'STATIC_COMPATIBLE_INTENT',
        'qualification':'NOT_QUALIFIED','errors':errors,'reviews':reviews,'entriesChecked':checked,
        'inventory':meta,'runtimeOrGamePASS':False,'activationAllowedByThisTool':False,
        'coverage':{'coveredEntries':checked,'inventoryEntries':len(index),'complete':checked==len(index)},
        'limits':['Study-only schema; not consumed by launcher/native engine and cannot activate a material.',
            'Material chunk identity is not proven renderer pass/material-slot identity; aliases/plugin handling are outside this tool.',
            'Declared four weights/palette/semantics are not proof actual shader text or selector uses them.',
            'Map hashes are syntax-checked only: no image read, reconstruction, color-space metadata or texture upload verification.',
            'Finite schema checks cannot certify tangent generation, PBR quality, animation, GPU limits, alpha pass or device performance.']}

def fixture_entry(index,key):
    m,g,mat=index[key]
    return {'kind':m['kind'],'targetID':m['targetID'],'geometryIndex':g['index'],'materialChunkIndex':mat['index'],
        'candidateDFFSHA256':m['candidateSHA256'],'mode':'preserve_legacy','requiredUVSet':None,
        'vertexColorInput':'constant','constantVertexRGBA':[1,1,1,1],
        'shaderInfluences':4 if g['skin']else None,'shaderBonePalette':32 if g['skin']else None,
        'alphaPolicy':'preserve_legacy'}

def selfcheck(meta,index):
    skin_key=next(k for k,(m,g,mat)in index.items()if g['skin'])
    no_uv_key=next(k for k,(m,g,mat)in index.items()if g['texcoordSets']==0)
    base={'schema':'rrp-material-intents-study-v1','attributesSHA256':meta['attributesSHA256'],
        'entries':[fixture_entry(index,skin_key),fixture_entry(index,no_uv_key)]}
    cases=[]
    def check(name,p,expected):
        result=lint(p,meta,index);codes={r['code']for r in result['errors']}
        ok=(expected is None and not codes)or expected in codes
        assert ok,(name,codes,expected)
        assert result['qualification']=='NOT_QUALIFIED'and not result.get('runtimeOrGamePASS',False)
        cases.append({'case':name,'expectedError':expected,'passed':True,'errorCodes':sorted(codes),
                      'runtimeQualificationAlwaysFalse':True})
    check('legacy_intent_with_four_weights_is_only_static_compatible',base,None)
    p=copy.deepcopy(base);p['attributesSHA256']='0'*64;check('stale_inventory_pin',p,'SOURCE_PIN_MISMATCH')
    p=copy.deepcopy(base);p['entries'][0]['candidateDFFSHA256']='0'*64;check('stale_model_pin',p,'MODEL_PIN_MISMATCH')
    p=copy.deepcopy(base);p['entries'][0]['shaderInfluences']=3;check('four_weight_skin_rejects_xyz_only_declaration',p,'INSUFFICIENT_SHADER_INFLUENCES')
    p=copy.deepcopy(base);p['entries'][0]['shaderBonePalette']=31;check('palette_31_cannot_cover_index31',p,'INSUFFICIENT_SHADER_BONE_PALETTE')
    p=copy.deepcopy(base);p['entries'][1]['requiredUVSet']=0;check('BMX_part_has_no_UV0',p,'REQUIRED_UV_SET_ABSENT')
    p=copy.deepcopy(base);p['entries'][0]['vertexColorInput']='core_prelit';check('PRELIT_absent',p,'REQUIRED_PRELIT_ABSENT')
    p=copy.deepcopy(base);p['entries'][0]['constantVertexRGBA']=[1,1,float('nan'),1];check('nonfinite_constant_color',p,'INVALID_CONSTANT_VERTEX_RGBA')
    p=copy.deepcopy(base);p['entries'][0]['constantVertexRGBA']=[1,1,10**1000,1];check('overflowing_integer_color',p,'INVALID_CONSTANT_VERTEX_RGBA')
    p=copy.deepcopy(base);p['entries'].append(copy.deepcopy(p['entries'][0]));check('duplicate_model_material_key',p,'DUPLICATE_MATERIAL_KEY')
    p=copy.deepcopy(base);p['entries'][0]['targetID']=True;check('bool_not_accepted_as_numeric_ID',p,'INVALID_MATERIAL_KEY')
    p=copy.deepcopy(base);p['entries'][0]['mode']='normal_map';check('normal_map_without_UV_contract',p,'MAP_MODE_REQUIRES_EXPLICIT_UV')
    p=copy.deepcopy(base);p['entries'][0].update(mode='normal_map',requiredUVSet=0,tangentPolicy='authored_basis',
        authoredMaps=[{'semantic':'normal','sha256':'a'*64,'colorSpace':'sRGB'}])
    check('normal_data_marked_sRGB',p,'NUMERIC_MATERIAL_MAP_MARKED_SRGB')
    p['entries'][0]['authoredMaps'][0]['colorSpace']='linear';check('syntactically_authored_map_still_NOT_QUALIFIED',p,None)
    check('non_object_plan',[], 'PLAN_NOT_OBJECT')
    p=copy.deepcopy(base);p['entries']=[];check('empty_plan_cannot_look_complete',p,'NO_ENTRIES')
    return base,{'schema':'rrp-material-intents-study-selfcheck-v1','cases':cases,'passed':all(c['passed']for c in cases),
        'assetOrShaderExecuted':False,'productModified':False,'fixturePlanIsNotGameConfiguration':True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--selfcheck',action='store_true')
    args=parser.parse_args();meta,index=load_inventory()
    if args.selfcheck:
        plan,result=selfcheck(meta,index)
        (HERE/'study-example.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
        (HERE/'selfcheck-result.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
        (HERE/'study-example-lint.json').write_text(json.dumps(lint(plan,meta,index),indent=2)+'\n','utf8')
        print(json.dumps({'cases':len(result['cases']),'passed':result['passed'],'runtimeQualified':False}));return
    if not args.plan:parser.error('Provide --plan or --selfcheck. This tool cannot activate anything.')
    if args.plan.stat().st_size>8*1024**2:raise ValueError('Metadata plan exceeds 8 MiB limit')
    result=lint(json.loads(args.plan.read_text('utf8')),meta,index)
    print(json.dumps(result,ensure_ascii=True,indent=2));sys.exit(1 if result['errors']else 0)

if __name__=='__main__':main()
