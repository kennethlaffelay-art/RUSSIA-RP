"""Bounded read-only RenderWare skin extraction; never modifies the cache."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2]
PARSER=W/'work/engine-graphics-20261209/research/vertex-color-audit/audit_world_dff_v2.py'
s=importlib.util.spec_from_file_location('rrp_bounded_rw',PARSER);rw=importlib.util.module_from_spec(s);s.loader.exec_module(rw)
def sha(b):return hashlib.sha256(b).hexdigest()
def text(data,c):return data[c['start']:c['end']].split(b'\0',1)[0].decode('ascii','replace')
def parse(data):
 roots=rw.chunks(data,0,len(data));assert len(roots)==1 and roots[0]['id']==0x10;root=roots[0]
 gl=rw.child(root,0x1a);ng=struct.unpack_from('<I',data,rw.child(gl,1)['start'])[0];assert ng==1
 g=next(x for x in gl['children']if x['id']==0xf);st=rw.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',data,p);p+=16
 assert flags&0x10 and not flags&0x1000000 and nm==1 and 0<nv<=20000 and 0<nt<=30000
 arrays={};ranges={}
 def array(name,dtype,count,shape):
  nonlocal p
  size=np.dtype(dtype).itemsize*count;assert p+size<=st['end'];a=np.frombuffer(data,dtype,count,p).copy().reshape(shape);ranges[name]=[p,size];p+=size;arrays[name]=a;return a
 color=array('colors','u1',nv*4,(nv,4))if flags&8 else np.full((nv,4),255,'u1')
 if not flags&8:arrays['colors']=color
 nuv=(flags>>16)&255 or(2 if flags&0x80 else 1 if flags&4 else 0);assert nuv==1
 uv=array('uv','<f4',nv*2,(nv,2));enc=array('encodedTriangles','<u2',nt*4,(nt,4));indices=enc[:,[1,0,3]].astype('<u2');matids=enc[:,2].copy();arrays.update(indices=indices,materialIDs=matids);assert indices.max()<nv
 sphere=struct.unpack_from('<4f',data,p);hv,hn=struct.unpack_from('<II',data,p+16);p+=24;assert hv==hn==1
 pos=array('positions','<f4',nv*3,(nv,3));normal=array('normals','<f4',nv*3,(nv,3));assert p==st['end']
 skins=rw.collect(g,0x116);assert len(skins)==1;skin=skins[0];p=skin['start'];nb,nu,nw,unused=struct.unpack_from('<4B',data,p);p+=4;assert 0<nb<=255 and nw<=4
 old=nu==0
 if not old:used=list(data[p:p+nu]);p+=nu;assert len(used)==nu and max(used)<nb
 else:used=[]
 def skinarray(name,dtype,count,shape):
  nonlocal p
  size=np.dtype(dtype).itemsize*count;assert p+size<=skin['end'];a=np.frombuffer(data,dtype,count,p).copy().reshape(shape);ranges[name]=[p,size];p+=size;arrays[name]=a;return a
 bone_indices=skinarray('boneIndices','u1',nv*4,(nv,4));weights=skinarray('weights','<f4',nv*4,(nv,4));inverse=[]
 for i in range(nb):
  if old:assert struct.unpack_from('<I',data,p)[0]==0xdeaddead;p+=4
  start=p;assert p+64<=skin['end'];inverse.append(np.frombuffer(data,'<f4',16,p).copy().reshape(4,4,order='F'));p+=64;ranges['inverseMatrix'+str(i)]=[start,64]
 inverse=np.asarray(inverse,dtype='<f4');arrays['inverseBindMatrices']=inverse
 split=None
 if not old:
  assert p+12<=skin['end'];limit,nmesh,rle=struct.unpack_from('<3I',data,p);p+=12;assert nmesh<=256 and rle<=65536
  tail=nb+2*(nmesh+rle)if nmesh else 0;assert p+tail==skin['end'];split={'boneLimit':limit,'meshes':nmesh,'rleSize':rle,'opaqueSplitBytes':tail};p+=tail
 assert p==skin['end']
 assert all(np.isfinite(a).all()for a in(pos,normal,uv,weights,inverse))
 assert weights.min()>=0 and weights.max()<=1 and np.max(np.abs(weights.sum(1)-1))<=1e-4
 assert bone_indices.max()<nb and(np.linalg.norm(normal,axis=1)>1e-6).all()
 ml=rw.child(g,8);materials=[]
 for mat in(x for x in ml['children']if x['id']==7):
  st=rw.child(mat,1);assert st['end']-st['start']==28
  mf,rgba,unused,tex,ambient,specular,diffuse=struct.unpack_from('<I4sIIfff',data,st['start']);textures=[x for x in mat['children']if x['id']==6];assert len(textures)==bool(tex)
  names=[text(data,x)for x in textures[0]['children']if x['id']==2]if textures else[]
  sampler=struct.unpack_from('<I',data,rw.child(textures[0],1)['start'])[0]if textures else 0x1102
  materials.append({'RGBA':list(rgba),'ambient':ambient,'specular':specular,'diffuse':diffuse,'texture':names[0]if names else'','mask':names[1]if len(names)>1 else'','sampler':sampler})
 assert matids.max()<len(materials)
 bins=rw.collect(g,0x50e);assert len(bins)==1;bp=bins[0]['start'];bf,bn,bt=struct.unpack_from('<3I',data,bp);bp+=12;assert bf in(0,1);batches=[];total=0;alltri=[];allmid=[]
 for j in range(bn):
  count,mid=struct.unpack_from('<II',data,bp);bp+=8;assert mid<len(materials)and count<=200000 and bp+4*count<=bins[0]['end'];seq=np.frombuffer(data,'<u4',count,bp).copy();bp+=4*count;total+=count;assert seq.max()<nv
  if bf==0:assert count%3==0;tri=seq.reshape(-1,3)
  else:
   tri=np.asarray([(seq[i-2],seq[i-1],seq[i])if i%2==0 else(seq[i-1],seq[i-2],seq[i])for i in range(2,count)],'<u4');tri=tri[np.asarray([len(set(x))==3 for x in tri])]
  batches.append({'material':mid,'start':len(alltri),'triangles':len(tri)});alltri.extend(tri.tolist());allmid.extend([mid]*len(tri))
 assert total==bt and bp==bins[0]['end'] and len(alltri)==nt
 import collections
 assert collections.Counter(tuple(sorted(x))for x in alltri)==collections.Counter(tuple(sorted(x))for x in indices.tolist())
 arrays['drawIndices']=np.asarray(alltri,'<u2');arrays['drawMaterialIDs']=np.asarray(allmid,'<u2')
 frame=rw.child(root,0xe);st=rw.child(frame,1);nf=struct.unpack_from('<I',data,st['start'])[0];assert 0<nf<=256 and st['end']-st['start']==4+nf*56
 frames=[]
 for i in range(nf):
  v=struct.unpack_from('<12fii',data,st['start']+4+i*56);local=np.eye(4);local[:3,0]=v[:3];local[:3,1]=v[3:6];local[:3,2]=v[6:9];local[:3,3]=v[9:12];parent=v[12];assert -1<=parent<i
  world=local if parent<0 else frames[parent]['world']@local;frames.append({'local':local,'world':world,'parent':parent})
 atomics=[]
 for a in(x for x in root['children']if x['id']==0x14):
  fi,gi,af,unused=struct.unpack_from('<4I',data,rw.child(a,1)['start']);assert fi<nf and gi==0
  if af&4:atomics.append({'frame':fi,'geometry':gi,'flags':af})
 assert len(atomics)==1;arrays['objectMatrix']=frames[atomics[0]['frame']]['world'].astype('<f4')
 metadata={'vertices':nv,'triangles':nt,'flags':hex(flags),'bones':nb,'usedBones':used,'maxInfluencesHeader':nw,'maxActualInfluences':int((weights>0).sum(1).max()),'weightSumMaxError':float(np.max(np.abs(weights.sum(1)-1))),'maxBoneIndexIncludingZeroWeights':int(bone_indices.max()),'mixedWeightVertices':int(((weights>0).sum(1)>1).sum()),'spatiallyVaryingWeightTriangles':int(np.any(weights[indices]!=weights[indices[:,0]][:,None,:],axis=(1,2)).sum()),'oldSkinFormat':old,'skinSplit':split,'materials':materials,'batches':batches,'frames':nf,'atomic':atomics[0],'rawRanges':ranges,'authoredArraySHA256':{k:sha(v.tobytes())for k,v in arrays.items()}}
 return arrays,metadata
def main():
 census=R/'skinned-cache-candidates-v2.json';rows=json.loads(census.read_bytes())['rows'];chosen=('Petrovich_man_model.dff','styleMilKL.dff','copgrl1.dff');out=[]
 for name in chosen:
  row=next(x for x in rows if x['name']==name);bank=rw.CACHE/row['container'];offset=row['offset']+row['UVAnimationDictionaryPrefixBytes'];assert row['bytes']<1024**2
  with bank.open('rb')as f:f.seek(offset);data=f.read(row['bytes'])
  assert len(data)==row['bytes']and sha(data)==row['sha256'];arrays,meta=parse(data);assert meta['bones']<=32
  stem=Path(name).stem;source=R/(stem+'.dff');dataset=R/(stem+'.npz');assert not source.exists()and not dataset.exists();source.write_bytes(data);np.savez_compressed(dataset,**arrays)
  with np.load(dataset,allow_pickle=False)as n:
   assert set(n.files)==set(arrays)
   for k,v in arrays.items():assert n[k].tobytes()==v.tobytes()and n[k].dtype==v.dtype
  out.append({'name':name,'container':{'path':bank.relative_to(W).as_posix(),'bytes':bank.stat().st_size,'entryOffset':offset,'wholeBankSHA256Recomputed':False},'sourceSHA256':sha(data),'sourceBytes':len(data),'dataset':dataset.name,'datasetSHA256':sha(dataset.read_bytes()),**meta})
 result={'schema':'rrp246-authored-skin-cache-input-v1','models':out,'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(Path(__file__),PARSER,census)},'cacheChanged':False,'originalMeshNormalsUVColorsWeightsAndIndicesPreserved':True,'actualGame':False,'animationCaptured':False,'limits':['Inverse bind matrices and bone indices/weights are original; any future pose here is controlled synthetic, not an actual animation capture.','Triangle topology is crosschecked between native BINMESH and raw triangle records; no normals or geometry are regenerated.','Only bounded authored DFF entries copied; entire IMG banks are not copied or rehashed.']}
 p=R/'models.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'models':[{'name':x['name'],'v':x['vertices'],'tri':x['triangles'],'bones':x['bones'],'mixedVertices':x['mixedWeightVertices'],'varyingTriangles':x['spatiallyVaryingWeightTriangles'],'textures':[m['texture']for m in x['materials']]}for x in out],'reportSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
