"""Read-only bounded IMG/DFF geometry PRELIT census, not shader-assignment proof."""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,math,struct,sys
import numpy as np
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent; ROOT=OUT.parents[1]; W=ROOT.parents[1]
CACHE=W/'work/unified-launch-20261206/cache/materialized-g20-r2/texdb'
CONTAINERS={0x10,0x0e,0x1a,0x0f,0x08,0x07,0x06,0x03,0x14}
def chunks(data,start,end,depth=0):
 if depth>16:raise ValueError('Chunk nesting limit')
 result=[];pos=start
 while pos<end:
  if end-pos<12:raise ValueError('Short chunk header')
  cid,size,version=struct.unpack_from('<III',data,pos);stop=pos+12+size
  if stop>end:raise ValueError('Chunk exceeds parent')
  c={'id':cid,'start':pos+12,'end':stop}
  if cid in CONTAINERS:c['children']=chunks(data,pos+12,stop,depth+1)
  result.append(c);pos=stop
 return result
def child(c,cid):return next(x for x in c['children']if x['id']==cid)
def collect(c,cid):
 r=[]
 for x in c.get('children',[]):
  if x['id']==cid:r.append(x)
  r.extend(collect(x,cid))
 return r
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha_file(p),'bytes':p.stat().st_size}
def inspect(data):
 roots=chunks(data,0,len(data));assert len(roots)==1 and roots[0]['id']==0x10
 gl=child(roots[0],0x1a);ng=struct.unpack_from('<I',data,child(gl,1)['start'])[0]
 geos=[g for g in gl['children']if g['id']==0xf];assert ng==len(geos)
 result=[]
 for gi,g in enumerate(geos):
  st=child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',data,p);p+=16
  assert nv<=1000000 and nt<=1000000 and nm<=8
  native=bool(flags&0x1000000);skin=bool(collect(g,0x116));prelit=bool(flags&8)
  r={'index':gi,'flags':hex(flags),'vertices':nv,'triangles':nt,'native':native,'skinned':skin,'PRELIT':prelit,'normalFlag':bool(flags&0x10),'morphTargets':nm}
  if native:result.append(r);continue
  if prelit:
   assert p+nv*4<=st['end'];c=np.frombuffer(data,dtype=np.uint8,count=nv*4,offset=p).reshape(nv,4);p+=nv*4
   r.update(nonwhiteRGBVertices=int(np.any(c[:,:3]!=255,axis=1).sum()),variableRGB=bool(np.any(c[:,:3]!=c[0,:3]))if nv else False,alphaMin=int(c[:,3].min())if nv else None,alphaMax=int(c[:,3].max())if nv else None)
  nuv=(flags>>16)&255 or (2 if flags&0x80 else 1 if flags&4 else 0);assert nuv<=8
  p+=nv*8*nuv+nt*8;assert p<=st['end'];normal_variance=0.;hasnormals=False
  for mi in range(nm):
   assert p+24<=st['end'];hasv,hasn=struct.unpack_from('<2I',data,p+16);p+=24;assert hasv in(0,1)and hasn in(0,1)
   if hasv:p+=nv*12
   if hasn:
    assert p+nv*12<=st['end'];n=np.frombuffer(data,dtype='<f4',count=nv*3,offset=p).reshape(nv,3)
    assert np.isfinite(n).all();hasnormals=True
    if nv:normal_variance=max(normal_variance,float(np.std(n.astype(np.float64),axis=0).max()))
    p+=nv*12
  assert p==st['end'];r['normalsPresent']=hasnormals;r['normalStdMax']=round(normal_variance,6)
  ml=child(g,8);materials=[m for m in ml['children']if m['id']==7];alphas=[];matfx=False;textures=[]
  for mat in materials:
   ms=child(mat,1);assert ms['end']-ms['start']>=16;alphas.append(data[ms['start']+7]);matfx|=bool(collect(mat,0x120))
   for tex in collect(mat,6):
    ss=[x for x in tex['children']if x['id']==2]
    if ss:textures.append(data[ss[0]['start']:ss[0]['end']].split(b'\0',1)[0].decode('ascii','replace'))
  r.update(materialCount=len(materials),materialAlphaMin=min(alphas)if alphas else None,materialMatFX=matfx,textures=sorted(set(textures)))
  result.append(r)
 return result
def main():
 rows=[];containers=[];candidates=[]
 for name in('gta3.img','gta_int.img','samp.img'):
  path=CACHE/name;size=path.stat().st_size;counts=collections.Counter();failures=[]
  with path.open('rb')as f:
   magic,n=struct.unpack('<4sI',f.read(8));assert magic==b'VER2' and n<100000
   directory=f.read(n*32);assert len(directory)==n*32
   for off,stream,archive,rawname in struct.iter_unpack('<IHH24s',directory):
    model=rawname.split(b'\0',1)[0].decode('ascii','replace')
    if not model.lower().endswith('.dff'):continue
    counts['DFFEntries']+=1;pos=off*2048;allocated=(stream or archive)*2048
    row={'container':name,'name':model,'offset':pos,'allocatedBytes':allocated}
    try:
     assert pos>=8+n*32 and allocated>=12 and pos+allocated<=size
     f.seek(pos);head=f.read(12);cid,payload,version=struct.unpack('<III',head)
     prefix=0
     while cid==0x2b:
      assert prefix+payload+12+12<=allocated
      prefix+=payload+12;f.seek(pos+prefix);head=f.read(12);cid,payload,version=struct.unpack('<III',head)
     row['UVAnimationDictionaryPrefixBytes']=prefix
     assert cid==0x10 and prefix+payload+12<=allocated and payload+12<=16*1024*1024
     data=head+f.read(payload);assert len(data)==payload+12
     geos=inspect(data);row.update(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data),geometry=geos);counts['parsedModels']+=1
     for g in geos:
      counts['geometry']+=1
      if g['native']:counts['nativeGeometry']+=1;continue
      if g['skinned']:counts['skinnedGeometry']+=1;continue
      counts['staticNonNativeGeometry']+=1;counts['staticVertices']+=g['vertices']
      counts['staticPRELITGeometry']+=g['PRELIT'];counts['staticPRELITVertices']+=g['vertices']*g['PRELIT']
      if g['PRELIT']:
       counts['variablePrelitRGBGeometry']+=g['variableRGB'];counts['allNonwhitePrelitRGBVertices']+=g['nonwhiteRGBVertices']
       counts['prelitNoNormalGeometry']+=not g['normalsPresent'];counts['prelitAlphaNot255Geometry']+=g['alphaMin']!=255
      counts['noNormalGeometry']+=not g['normalsPresent']
      if g['normalsPresent']:
       counts['staticNormalGeometry']+=1;counts['staticNormalVertices']+=g['vertices']
       if g['PRELIT']:
        counts['staticNormalPRELITGeometry']+=1;counts['staticNormalPRELITVertices']+=g['vertices'];counts['nonwhitePrelitRGBVertices']+=g['nonwhiteRGBVertices']
        if g['variableRGB']:counts['staticNormalVariableRGBGeometry']+=1
       else:counts['staticNormalNoPRELITGeometry']+=1
     if geos and all(not g['native']and not g['skinned']and not g['PRELIT']and g['normalsPresent']and g['morphTargets']==1 and not g['materialMatFX']and g['materialAlphaMin']==255 for g in geos):
      if sum(g['triangles']for g in geos) in range(20,12001)and max(g['normalStdMax']for g in geos)>.25:
       candidates.append({'container':name,'name':model,'offset':pos,'bytes':len(data),'sha256':row['sha256'],'geometries':len(geos),'vertices':sum(g['vertices']for g in geos),'triangles':sum(g['triangles']for g in geos),'normalStdMax':max(g['normalStdMax']for g in geos),'textures':sorted({t for g in geos for t in g['textures']})})
    except Exception as e:row['error']=type(e).__name__+': '+str(e);failures.append({'name':model,'error':row['error']});counts['failedModels']+=1
    rows.append(row)
  containers.append({'source':bind(path),'counts':dict(counts),'failures':failures});print(name,dict(counts),flush=True)
 target=OUT/'world-geometry-records-v2.json';assert not target.exists();target.write_text(json.dumps(rows,separators=(',',':'))+'\n','utf8')
 summary={'schema':'rrp-world-geometry-prelit-census-v2','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'completed','scope':'Serialized available materialized-g20-r2 world-cache IMG entries only, not current live Game shader selection.','containers':containers,'records':bind(target),'previewCandidates':sorted(candidates,key=lambda x:(x['triangles']<200,x['container']!='samp.img',x['triangles']))[:40],'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():sha_file(Path(__file__))},'actualGame':False,'actualGPU':False,'limits':['RWGeometry PRELIT flag8 is not a shader-family bit. Shader assignment and plugin/instance overrides are not inferred from serialized DFF.','Static means non-native geometry without skin plugin, not proof of world entity role. Vehicles/props may coexist in archives.','Current phone/cache-generation23 equality is not proven; this is the available baseline world-cache corpus.','Material effects, UV/triangle correctness, collision and authored hierarchy are not fully validated by this census.']}
 target=OUT/'world-prelit-census-v2.json';assert not target.exists();target.write_text(json.dumps(summary,indent=2)+'\n','utf8');print(json.dumps({'report':bind(target),'candidates':summary['previewCandidates'][:5]}),flush=True)
if __name__=='__main__':main()
