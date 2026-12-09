"""Independent bounded IMG/RW byte parser and preserved-array review, no GPU."""
from pathlib import Path
from datetime import datetime,timezone
import collections,hashlib,json,struct,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;N=R.parents[1];W=R.parents[3];A=N/'skin-real-assets'
def sha(b):return hashlib.sha256(b).hexdigest()
def tree(b,start,end):
 out=[]
 while start<end:
  assert end-start>=12;typ,size,version=struct.unpack_from('<III',b,start);stop=start+12+size;assert stop<=end;c={'id':typ,'data':start+12,'end':stop,'version':version};c['kids']=tree(b,start+12,stop)if typ in(0x10,0xe,0x1a,0xf,8,7,6,3,0x14)else[];out.append(c);start=stop
 assert start==end;return out
def child(c,typ):v=[x for x in c['kids']if x['id']==typ];assert len(v)==1;return v[0]
def collect(c,typ):return ([c]if c['id']==typ else[])+[v for k in c['kids']for v in collect(k,typ)]
def canon(v):t=tuple(map(int,v));return min(t,t[1:]+t[:1],t[2:]+t[:2])
def main():
 metaPath=A/'models.json';meta=json.loads(metaPath.read_bytes());pins={metaPath.relative_to(W).as_posix():sha(metaPath.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};rows=[]
 for name,pin in meta['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;pins[name]=pin
 for record in meta['models']:
  source=A/record['name'];dataset=A/record['dataset'];b=source.read_bytes();assert len(b)==record['sourceBytes']and sha(b)==record['sourceSHA256'];assert sha(dataset.read_bytes())==record['datasetSHA256'];pins[source.relative_to(W).as_posix()]=sha(b);pins[dataset.relative_to(W).as_posix()]=sha(dataset.read_bytes())
  bank=W/record['container']['path'];assert bank.stat().st_size==record['container']['bytes']
  with bank.open('rb')as f:
   header=f.read(8);magic,count=struct.unpack('<4sI',header);assert magic==b'VER2'and count<=100000;directory=f.read(count*32);assert len(directory)==count*32;entries=[(off,s1,s2,n,raw)for raw in(struct.pack('<IHH24s',*x)for x in struct.iter_unpack('<IHH24s',directory))for off,s1,s2,n in[struct.unpack('<IHH24s',raw)]if n.split(b'\0')[0].decode('ascii')==record['name']];assert len(entries)==1;off,s1,s2,n,raw=entries[0];offset=off*2048;allocated=(s1 or s2)*2048;assert offset>=8+count*32 and offset+allocated<=bank.stat().st_size;prefix=0
   while True:
    f.seek(offset+prefix);typ,size,ver=struct.unpack('<III',f.read(12))
    if typ!=0x2b:break
    prefix+=12+size;assert prefix+12<=allocated
   assert typ==0x10 and prefix+12+size<=allocated and offset+prefix==record['container']['entryOffset'];f.seek(offset+prefix);assert f.read(size+12)==b
  roots=tree(b,0,len(b));assert len(roots)==1 and roots[0]['id']==0x10;root=roots[0];glist=child(root,0x1a);assert struct.unpack_from('<I',b,child(glist,1)['data'])[0]==1;g=child(glist,0xf);st=child(g,1);p=st['data'];flags,nt,nv,nm=struct.unpack_from('<4I',b,p);p+=16;assert nm==1 and flags&0x10 and not flags&0x1000000;arrays={};ranges={}
  def get(name,dtype,shape):
   nonlocal p
   length=int(np.prod(shape))*np.dtype(dtype).itemsize;assert p+length<=st['end'];arr=np.frombuffer(b,dtype,int(np.prod(shape)),p).copy().reshape(shape);ranges[name]=[p,length];p+=length;arrays[name]=arr;return arr
  if flags&8:get('colors','u1',(nv,4))
  else:arrays['colors']=np.full((nv,4),255,'u1')
  uvsets=(flags>>16)&255 or(2 if flags&128 else 1 if flags&4 else 0);assert uvsets==1;get('uv','<f4',(nv,2));encoded=get('encodedTriangles','<u2',(nt,4));arrays['indices']=encoded[:,[1,0,3]].astype('<u2');arrays['materialIDs']=encoded[:,2].copy();sphere=struct.unpack_from('<4f',b,p);hasp,hasn=struct.unpack_from('<II',b,p+16);p+=24;assert hasp==hasn==1;get('positions','<f4',(nv,3));get('normals','<f4',(nv,3));assert p==st['end'];skin=collect(g,0x116);assert len(skin)==1;skin=skin[0];p=skin['data'];nb,nu,nw,pad=struct.unpack_from('<4B',b,p);p+=4;assert 0<nu<=nb<=32 and nw<=4;used=list(b[p:p+nu]);p+=nu
  for name,dtype,shape in(('boneIndices','u1',(nv,4)),('weights','<f4',(nv,4))):
   length=np.dtype(dtype).itemsize*nv*4;ranges[name]=[p,length];arrays[name]=np.frombuffer(b,dtype,nv*4,p).copy().reshape(shape);p+=length
  inverse=[];padding=[]
  for bone in range(nb):
   words=struct.unpack_from('<16I',b,p);padding.append([words[i]for i in(3,7,11,15)]);inverse.append(np.array(struct.unpack_from('<16f',b,p),'<f4').reshape((4,4),order='F'));ranges['inverseMatrix'+str(bone)]=[p,64];p+=64
  arrays['inverseBindMatrices']=np.array(inverse,'<f4');boneLimit,splitMeshes,rle=struct.unpack_from('<3I',b,p);p+=12;assert splitMeshes==rle==0 and p==skin['end'];materialList=child(g,8);materials=[x for x in materialList['kids']if x['id']==7];binmesh=collect(g,0x50e);assert len(binmesh)==1;binmesh=binmesh[0];p=binmesh['data'];mode,nbatches,ntotal=struct.unpack_from('<3I',b,p);p+=12;draw=[];mids=[];batches=[];total=0
  for batch in range(nbatches):
   n,mid=struct.unpack_from('<II',b,p);p+=8;seq=list(struct.unpack_from('<'+str(n)+'I',b,p));p+=n*4;total+=n;assert mid<len(materials);tri=[seq[i:i+3]for i in range(0,n,3)]if mode==0 else[(seq[i-2],seq[i-1],seq[i])if i%2==0 else(seq[i-1],seq[i-2],seq[i])for i in range(2,n)];tri=[v for v in tri if len(set(v))==3];batches.append({'material':mid,'start':len(draw),'triangles':len(tri)});draw.extend(tri);mids.extend([mid]*len(tri))
  assert mode in(0,1)and p==binmesh['end']and total==ntotal and len(draw)==nt;arrays['drawIndices']=np.array(draw,'<u2');arrays['drawMaterialIDs']=np.array(mids,'<u2');orientedRaw=collections.Counter(canon(v)for v in arrays['indices']);orientedDraw=collections.Counter(canon(v)for v in draw);assert orientedRaw==orientedDraw;rawWithMaterial=collections.Counter((int(mid),canon(v))for v,mid in zip(arrays['indices'],arrays['materialIDs']));drawWithMaterial=collections.Counter((int(mid),canon(v))for v,mid in zip(draw,mids));materialMismatch=sum((rawWithMaterial-drawWithMaterial).values());assert batches==record['batches']
  flist=child(root,0xe);fs=child(flist,1);nf=struct.unpack_from('<I',b,fs['data'])[0];assert fs['end']-fs['data']==4+nf*56;worlds=[]
  for i in range(nf):
   values=struct.unpack_from('<12fii',b,fs['data']+4+i*56);parent=values[12];assert -1<=parent<i;local=np.eye(4);local[:3,:]=np.array(values[:12]).reshape((4,3)).T;worlds.append(local if parent<0 else worlds[parent]@local)
  active=[]
  for atomic in[x for x in root['kids']if x['id']==0x14]:
   fi,gi,af,unused=struct.unpack_from('<4I',b,child(atomic,1)['data']);assert fi<nf and gi==0
   if af&4:active.append({'frame':fi,'geometry':gi,'flags':af})
  assert active==[record['atomic']];arrays['objectMatrix']=worlds[active[0]['frame']].astype('<f4');assert ranges==record['rawRanges']
  with np.load(dataset,allow_pickle=False)as data:
   assert set(data.files)==set(arrays)
   for name,value in arrays.items():assert data[name].dtype==value.dtype and data[name].shape==value.shape and data[name].tobytes()==value.tobytes()and sha(value.tobytes())==record['authoredArraySHA256'][name]
  weights=arrays['weights'];bones=arrays['boneIndices'];assert np.isfinite(weights).all()and weights.min()>=0 and weights.max()<=1 and bones.max()<nb;assert np.max(np.abs(weights.sum(1)-1))<=1e-4;actualUsed=sorted(set(bones[weights>0].tolist()));full=np.zeros((nv,nb),float)
  for slot in range(4):np.add.at(full,(np.arange(nv),bones[:,slot]),weights[:,slot])
  rawVariation=int(np.any(weights[arrays['indices']]!=weights[arrays['indices'][:,0]][:,None,:],axis=(1,2)).sum());influenceVariation=int(np.any(full[arrays['indices']]!=full[arrays['indices'][:,0]][:,None,:],axis=(1,2)).sum());assert rawVariation==record['spatiallyVaryingWeightTriangles'];canonical=arrays['inverseBindMatrices'].astype(float);canonical[:,3,:]=[0,0,0,1];svd=np.linalg.svd(canonical[:,:3,:3],compute_uv=False);rows.append({'name':record['name'],'sourceSHA256':sha(b),'datasetSHA256':sha(dataset.read_bytes()),'IMGDirectorySHA256':sha(directory),'IMGEntryDirectoryRecordSHA256':sha(raw),'IMGHeaderSHA256':sha(header),'boundedOriginalBankBytesExact':True,'wholeBankSHARecomputed':False,'vertices':nv,'triangles':nt,'bones':nb,'usedBonesHeader':used,'actualPositiveWeightBones':actualUsed,'fourIndicesAndFourWeightsExact':True,'positiveWeightSlotsMax':int((weights>0).sum(1).max()),'rawWeightVectorVaryingTriangles':rawVariation,'perBoneAggregatedInfluenceVaryingTriangles':influenceVariation,'orientedTriangleTopologyExact':True,'rawVersusBINMESHMaterialDisagreements':materialMismatch,'rawMaterialTriangleCounts':dict(collections.Counter(map(int,arrays['materialIDs']))),'BINMESHMaterialTriangleCounts':dict(collections.Counter(mids)),'BINMESHBatchMaterialSelectionPreserved':True,'rawInverseMatrixPaddingWordsDistinct':sorted(set(tuple(hex(x)for x in v)for v in padding)),'rawInverseMatricesAreNotCanonicalHomogeneousMat4':True,'canonicalAffineCopyTop3RowsPreserved':True,'canonicalInverseBindBasisSingularValueMin':float(svd.min()),'canonicalInverseBindBasisSingularValueMax':float(svd.max()),'objectMatrixExact':True,'objectMatrixDeterminant':float(np.linalg.det(arrays['objectMatrix'][:3,:3])),'vertexColorsWerePresent':bool(flags&8),'vertexColorWhiteDefaultDerived':not bool(flags&8)})
 assert all(sha((W/path).read_bytes())==pin for path,pin in pins.items());report={'schema':'rrp-real-skin-raw-array-independent-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-with-explicit-representation-findings','sourceBinding':pins,'models':rows,'blockersForPreservedInputData':[],'requiredRenderFixtureActions':['Never invert/use raw inverseBindMatrices as full homogeneous mat4: preserve raw array, construct separate affine copy of top3rows with fourthrow[0,0,0,1]. Padding/flags bytes are not a homogeneous matrix row.','Use BINMESH drawIndices/drawMaterialIDs/batches for native material assignment. styleMilKL raw triangle material0 disagrees with BINMESH material1 on5524triangles; topology/winding still exact.','Absent PRELIT vertex color arrays use an explicit derived white default, not an authored original color attribute.','Weights are spatially varying across actual triangles. Corrected inverse-transpose uses a locally constant per-vertex blended transform; it does not include derivatives of the spatial weight field or prove exact deformed surface-normal reconstruction.','Future controlled bone palettes/poses must be described as synthetic. These raw assets do not constitute an actual animation or Game capture.'],'cacheChanged':False,'productionFilesChanged':False,'GLExecuted':False,'ADBUsed':False,'actualGame':False,'limits':['Independent bounded source entry/directory and all-array review only; entire original IMG banks were not rehashed/copied.','This review confirms raw layouts/data preservation and observed material mismatch, not full RenderWare animation/hierarchy runtime semantics or physical rendering.','Independent SVD/per-vertex reference of a future synthetic palette is a later task.']};p=R/'asset-review.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'models':[{k:r[k]for k in('name','vertices','triangles','rawVersusBINMESHMaterialDisagreements','perBoneAggregatedInfluenceVaryingTriangles')}for r in rows]}))
if __name__=='__main__':main()
