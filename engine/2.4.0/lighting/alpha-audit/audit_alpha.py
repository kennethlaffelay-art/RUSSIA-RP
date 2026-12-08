"""Read-only full-pixel BC3 alpha + actual DFF direct-material binding audit.
Only this alpha-audit directory is written; no candidate/pack/cache changes.
"""
from pathlib import Path
import collections,datetime,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1];WS=ROOT.parents[3]
ASSETS=ENGINE/'assets'
sys.path.insert(0,str(ASSETS))
import texture_mips as m
sys.path.insert(0,str(WS/'work/resource-import-20261207/models-audit'))
import inspect_dff as dff
import numpy as np

def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):
 p=Path(p);return {'file':str(p.relative_to(WS)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}

def exact_bc3_alpha(top,w,h):
 """Integer numerator /35 of BC3 alpha-byte value; zero rounding ambiguity.
 Palette modes have denominator7 or5, hence common denominator35. Logical
 pixels only; padding outside the authored width/height is not an image texel.
 """
 bh,bw=(h+3)//4,(w+3)//4
 blocks=np.frombuffer(top,dtype=np.uint8).reshape(bh,bw,16)
 a0=blocks[:,:,0].astype(np.uint32);a1=blocks[:,:,1].astype(np.uint32)
 table=np.empty((bh,bw,8),dtype=np.uint32);table[:,:,0]=35*a0;table[:,:,1]=35*a1
 seven=a0>a1
 for n in range(2,8):
  v7=5*((8-n)*a0+(n-1)*a1)
  v5=7*((6-n)*a0+(n-1)*a1)if n<6 else np.full_like(a0,0 if n==6 else 35*255)
  table[:,:,n]=np.where(seven,v7,v5)
 packed=np.zeros((bh,bw),dtype=np.uint64)
 for n in range(6):packed|=blocks[:,:,n+2].astype(np.uint64)<<(8*n)
 indices=((packed[:,:,None]>>(3*np.arange(16,dtype=np.uint64)))&7).astype(np.intp)
 values=np.take_along_axis(table,indices,axis=2).reshape(bh,bw,4,4).transpose(0,2,1,3).reshape(bh*4,bw*4)[:h,:w]
 first=int(indices[0,0,0]);constantWord=sum(first<<(3*n)for n in range(16))
 representative=bytes((int(a0[0,0]),int(a1[0,0])))+constantWord.to_bytes(6,'little')
 return values,representative

def bindings(wanted):
 refs=collections.defaultdict(list);unaccounted=collections.defaultdict(list);inputs=[]
 for path in sorted((m.SOURCE/'loader/img').glob('*.img')):
  inputs.append(pin(path))
  with path.open('rb')as f:
   magic,n=struct.unpack('<4sI',f.read(8));assert magic==b'VER2'and 1<=n<=100000
   entries=[struct.unpack('<IHH24s',f.read(32))for _ in range(n)]
   for off,stream,archive,nameBytes in entries:
    allocated=(stream or archive)*2048;assert off*2048+allocated<=path.stat().st_size
    f.seek(off*2048);header=f.read(12)
    if len(header)!=12 or struct.unpack_from('<I',header)[0]!=0x10:continue
    size=struct.unpack_from('<I',header,4)[0];assert size+12<=allocated
    data=header+f.read(size);root=dff.chunks(data,0,len(data))[0]
    name=nameBytes.split(b'\0')[0].decode('ascii');accounted=collections.Counter()
    for matIndex,material in enumerate(dff.collect(root,7)):
     children=material.get('children',[]);structs=[x for x in children if x['id']==1]
     state={}
     if len(structs)==1:
      raw=data[structs[0]['start']:structs[0]['end']];state={'structBytes':len(raw),'structSHA256':sha(raw)}
      if len(raw)==28:
       flags,color,unused,textured,ambient,specular,diffuse=struct.unpack('<I4sIIfff',raw)
       state.update(flags=hex(flags),RGBA=list(color),textured=textured,ambient=ambient,specular=specular,diffuse=diffuse)
     plugins=[]
     for ext in [x for x in children if x['id']==3]:
      for plugin in ext.get('children',[]):plugins.append({'id':hex(plugin['id']),'bytes':plugin['end']-plugin['start'],'sha256':sha(data[plugin['start']:plugin['end']])})
     for texture in [x for x in children if x['id']==6]:
      strings=[dff.cstring(data,x)for x in texture.get('children',[])if x['id']==2]
      if not strings:continue
      textureName=strings[0];mask=strings[1]if len(strings)>1 else''
      if textureName in wanted:
       sampler=dff.child(texture,1);value=struct.unpack_from('<I',data,sampler['start'])[0]
       refs[textureName].append({'model':name,'IMG':path.name,'DFF_SHA256':sha(data),'materialIndex':matIndex,'role':'direct-RW-material-diffuse-color-texture',
        'textureName':textureName,'maskName':mask,'filterAddressing':hex(value),'filterMode':value&255,'material':state,'materialPlugins':plugins})
       accounted[textureName]+=1
      if mask in wanted:
       refs[mask].append({'model':name,'IMG':path.name,'materialIndex':matIndex,'role':'RW-mask-name-reference','diffuseName':textureName});accounted[mask]+=1
    # Literal checks expose names in unknown plugin payloads/other chunk roles;
    # this is conservative evidence, not a claim that arbitrary plugins parse.
    for textureName in wanted:
     count=data.count(textureName.encode('ascii')+b'\0')
     if count>accounted[textureName]:unaccounted[textureName].append({'model':name,'IMG':path.name,'literalReferences':count,'accountedDirectOrMaskReferences':accounted[textureName]})
 return refs,unaccounted,inputs

def main():
 parentReport=ASSETS/'candidate-report.json';parentBindings=ASSETS/'material-bindings-report.json';handoff=ASSETS/'asset-handoff.json'
 frozenBefore={str(p):sha(p.read_bytes())for p in(parentReport,parentBindings,handoff)}
 source=json.loads(parentReport.read_text('utf8'));rows=source['alphaQAOnlyRecords'];assert len(rows)==47 and len({r['name']for r in rows})==47
 expectedFiles={r['name']+'.record'for r in rows};assert{p.name for p in(ASSETS/'records-alpha-QA-only').glob('*.record')}==expectedFiles
 originals={(meta['name']):record for meta,record in m.get_records(m.SOURCE/'texdb/loader_car','loader_car','dxt')}
 refs,unaccounted,imgPins=bindings({r['name']for r in rows})
 result=[];hist=collections.Counter();pixels=0
 for row in rows:
  path=ASSETS/'records-alpha-QA-only'/(row['name']+'.record');data=path.read_bytes();assert sha(data)==row['afterRecordSHA256']
  parsed=m.parse_record(data);assert parsed['format']==0x83f3
  w,h=parsed['width'],parsed['height'];top=parsed['raw'][:parsed['sizes'][0]]
  original=originals[row['name']];assert sha(original)==row['beforeRecordSHA256']
  originalRecord=m.parse_record(original);assert top==originalRecord['raw']and sha(top)==row['topEncodedSHA256']
  rgba=m.decode(0x83f3,w,h,top);alpha=rgba[:,:,3];exact,constantBlock=exact_bc3_alpha(top,w,h)
  # Independent alpha decoder agrees within documented implementation rounding.
  rounded=(exact+17)//35;decodeError=int(np.abs(alpha.astype(np.int16)-rounded.astype(np.int16)).max())
  assert decodeError<=1,(row['name'],'BC3 reference mismatch',decodeError)
  exactMin,exactMax=int(exact.min()),int(exact.max());aMin,aMax=int(alpha.min()),int(alpha.max());constant=exactMin==exactMax and aMin==aMax
  if constant:
   classification='constant-opaque255'if exactMin==35*255 else 'constant-zero0'if exactMin==0 else 'constant-other-alpha'
   probeTop=constantBlock+top[8:16];probe,_=exact_bc3_alpha(probeTop,4,4);assert np.all(probe==exactMin)
  elif aMin==aMax:classification='byte-decoded-constant-but-exact-values-vary'
  else:classification='varying-alpha-research-only'
  direct=[r for r in refs[row['name']]if r['role']=='direct-RW-material-diffuse-color-texture'];mask=[r for r in refs[row['name']]if r['role']!='direct-RW-material-diffuse-color-texture']
  samplerOK=bool(direct)and all(r['filterMode']==6 for r in direct)
  colorBindingsOnly=bool(direct)and not mask and not unaccounted[row['name']]
  plugins=sorted({p['id']for r in direct for p in r['materialPlugins']})
  protected=bool(m.PROTECTED.search(row['sourceName']))
  # MatFX/specular/reflection/private material plugins need role review, even
  # if direct color binding is known. Root decides whether any can be admitted.
  unknownPlugins=[p for p in plugins if p not in('0x1f',)]
  eligible=constant and colorBindingsOnly and samplerOK and not protected and not unknownPlugins
  item={'name':row['name'],'sourceName':row['sourceName'],'bank':row['bank'],'variant':row['variant'],'format':'BC3_RGBA/0x83f3','alphaMode':row['alphaMode'],'width':w,'height':h,'logicalPixels':w*h,
   'record':pin(path),'originalRecordSHA256':sha(original),'level0EncodedSHA256':sha(top),'level0DecodedRGBASHA256':sha(rgba.tobytes()),'level0Unchanged':True,
   'decodedAlphaMin':aMin,'decodedAlphaMax':aMax,'decodedDistinctAlphaValues':int(np.unique(alpha).size),'decodedAlphaSHA256':sha(alpha.tobytes()),
   'decodedAlphaHistogram':np.bincount(alpha.reshape(-1),minlength=256).tolist(),
   'zeroAlphaPixels':int(np.count_nonzero(alpha==0)),'opaque255Pixels':int(np.count_nonzero(alpha==255)),
   'intermediateAlphaPixels':int(np.count_nonzero((alpha>0)&(alpha<255))),
   'exactAlphaNumeratorMin':exactMin,'exactAlphaNumeratorMax':exactMax,'exactAlphaDenominatorOfByteValue':35,'alphaReferenceMaxByteDifference':decodeError,
   'classification':classification,'allLogicalPixelsExamined':True,'exactConstantAlpha':constant,'constantAlphaBlockHex':constantBlock.hex()if constant else None,
   'directDiffuseReferences':direct,'maskReferences':mask,'unaccountedNameReferences':unaccounted[row['name']],
   'materialPluginIDs':plugins,'unknownMaterialPluginIDs':unknownPlugins,'allDirectReferencesTrilinear':samplerOK,'onlyKnownDiffuseLiteralBindings':colorBindingsOnly,
   'protectedSemanticName':protected,'preliminaryConstantDiffuseEligible':eligible,'productionApproved':False}
  result.append(item);hist[classification]+=1;pixels+=w*h
 assert frozenBefore=={str(p):sha(p.read_bytes())for p in(parentReport,parentBindings,handoff)},'Sealed assets were modified during audit'
 report={'schema':'rrp-bc3-alpha-readonly-audit-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'generator':pin(Path(__file__)),'sourceFiles':[pin(p)for p in(parentReport,parentBindings,handoff,Path(m.__file__),Path(dff.__file__))],
  'IMGInputs':imgPins,'totalTextures':47,'logicalPixelsExamined':pixels,'classificationCounts':dict(hist),'constantAlphaTextures':sum(r['exactConstantAlpha']for r in result),
  'constantDiffusePreliminaryEligible':sum(r['preliminaryConstantDiffuseEligible']for r in result),'materialReferences':sum(len(v)for v in refs.values()),
  'allLevel0BytesPreserved':True,'sealedCandidatesPacksCacheGateModified':False,'mipsGeneratedOrInstalledByThisAudit':False,
  'constantAlphaRecipe':'Use each eligible texture\'s verified constantAlphaBlockHex in ALL lower BC3 blocks; filter RGB in linear color, keep top encoded bytes/format/alphaMode/materials unchanged. Exact constant-alpha proof does not authorize unknown semantic bindings.',
  'primaryReference':'https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_compression_s3tc.txt','textures':result}
 (ROOT/'alpha-audit-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:v for k,v in report.items()if k not in('sourceFiles','IMGInputs','textures')},ensure_ascii=False))
 print(json.dumps([{'name':r['sourceName'],'alpha':r['decodedAlphaMin'],'class':r['classification'],'directRefs':len(r['directDiffuseReferences']),'plugins':r['materialPluginIDs'],'eligible':r['preliminaryConstantDiffuseEligible']}for r in result if r['exactConstantAlpha']],ensure_ascii=False))

if __name__=='__main__':main()
