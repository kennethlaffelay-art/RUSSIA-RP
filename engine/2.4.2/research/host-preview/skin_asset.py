"""One actual production skin, read in-place; no authored resource rewriting."""
from pathlib import Path
from collections import Counter
import hashlib,json,math,struct,sys
sys.dont_write_bytecode=True
import numpy as np
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
sys.path.insert(0,str(WS/'work/resource-import-20261207/models-audit'));import inspect_dff as dff
sys.path.insert(0,str(OLD/'assets'));import texture_mips as m
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
 inventory=json.loads((ROOT/'asset-inventory.json').read_text('utf8'));entry=next(r for r in inventory['models']if r['name']=='omykara.dff');img=WS/inventory['IMG']
 with img.open('rb')as f:f.seek(entry['offset']);raw=f.read(entry['bytes'])
 assert sha(raw)==entry['sha256'];root=dff.chunks(raw,0,len(raw))[0];framesChunk=dff.child(root,0xe);fs=dff.child(framesChunk,1);nf=struct.unpack_from('<I',raw,fs['start'])[0];frames=[]
 for n in range(nf):
  vals=struct.unpack_from('<12fii',raw,fs['start']+4+n*56);local=np.eye(4);local[:3,0]=vals[:3];local[:3,1]=vals[3:6];local[:3,2]=vals[6:9];local[:3,3]=vals[9:12];parent=vals[12];assert -1<=parent<n;frames.append(local if parent<0 else frames[parent]@local)
 geos=[];allTexNames=set()
 for gi,g in enumerate(x for x in dff.child(root,0x1a)['children']if x['id']==0xf):
  st=dff.child(g,1);p=st['start'];flags,nt,nv,nm=struct.unpack_from('<4I',raw,p);p+=16;assert not(flags&0x1000000)and flags&0x10 and nm==1 and nv<=65535
  colors=np.full((nv,4),255,dtype=np.uint8)
  if flags&8:colors=np.frombuffer(raw,dtype=np.uint8,count=nv*4,offset=p).reshape(nv,4).copy();p+=nv*4
  uvCount=(flags>>16)&255 or(2 if flags&0x80 else 1 if flags&4 else 0);assert uvCount==1;uv=np.frombuffer(raw,dtype='<f4',count=nv*2,offset=p).reshape(nv,2).copy();p+=nv*8
  encoded=np.frombuffer(raw,dtype='<u2',count=nt*4,offset=p).reshape(nt,4).copy();p+=nt*8;triangles=encoded[:,[1,0,3]];p+=16;hasv,hasn=struct.unpack_from('<2I',raw,p);p+=8;assert hasv==1 and hasn==1
  pos=np.frombuffer(raw,dtype='<f4',count=nv*3,offset=p).reshape(nv,3).copy();p+=nv*12;norm=np.frombuffer(raw,dtype='<f4',count=nv*3,offset=p).reshape(nv,3).copy();p+=nv*12;assert p==st['end']
  sk=dff.collect(g,0x116);assert len(sk)==1;sp=sk[0]['start'];nb,nu,nw,pad=struct.unpack_from('<4B',raw,sp);assert nb==32 and nu>0 and nw==4;sp+=4+nu
  indices=np.frombuffer(raw,dtype=np.uint8,count=nv*4,offset=sp).reshape(nv,4).copy();sp+=nv*4;weights=np.frombuffer(raw,dtype='<f4',count=nv*4,offset=sp).reshape(nv,4).copy();sp+=nv*16
  assert np.all(np.isfinite(weights))and np.all(weights>=0)and np.max(np.abs(weights.sum(axis=1)-1))<2e-6 and np.max(indices)<nb
  bindHash=sha(raw[sp:sp+nb*64]);sp+=nb*64;assert sp+12<=sk[0]['end'];limit,meshes,rle=struct.unpack_from('<3I',raw,sp);assert meshes==0 and sp+12==sk[0]['end']
  matList=dff.child(g,8);ml=dff.child(matList,1);nmat=struct.unpack_from('<I',raw,ml['start'])[0];assert all(x==-1 for x in struct.unpack_from('<'+'i'*nmat,raw,ml['start']+4));mats=[]
  for mat in(x for x in matList['children']if x['id']==7):
   ms=dff.child(mat,1);assert ms['end']-ms['start']==28;mf,rgba,unused,textured,ambient,specular,diffuse=struct.unpack_from('<I4sIIfff',raw,ms['start']);textures=[x for x in mat['children']if x['id']==6];assert len(textures)==int(bool(textured))and textures
   strings=[dff.cstring(raw,x)for x in textures[0]['children']if x['id']==2];assert not(strings[1]if len(strings)>1 else'');name=strings[0];allTexNames.add(name);sampler=struct.unpack_from('<I',raw,dff.child(textures[0],1)['start'])[0];mats.append({'texture':name,'RGBA':list(rgba),'ambient':ambient,'diffuse':diffuse,'specular':specular,'sampler':sampler})
  assert len(mats)==nmat
  bm=dff.collect(g,0x50e);assert len(bm)==1;bp=bm[0]['start'];bf,nmeshes,total=struct.unpack_from('<3I',raw,bp);bp+=12;assert bf in(0,1);batches=[];combined=[]
  for _ in range(nmeshes):
   count,mat=struct.unpack_from('<2I',raw,bp);bp+=8;ids=np.frombuffer(raw,dtype='<u4',count=count,offset=bp).copy();bp+=4*count;assert mat<nmat and np.max(ids)<nv
   if bf==0:assert count%3==0;ts=ids.reshape(-1,3)
   else:ts=np.array([(int(ids[n-1]),int(ids[n-2]),int(ids[n]))if n&1 else(int(ids[n-2]),int(ids[n-1]),int(ids[n]))for n in range(2,len(ids))if len({int(ids[n]),int(ids[n-1]),int(ids[n-2])})==3],dtype=np.uint32)
   batches.append({'indices':ts.astype('<u2').reshape(-1),'material':mats[mat]});combined.extend(ts.tolist())
  assert bp==bm[0]['end']and Counter(tuple(sorted(t))for t in combined)==Counter(tuple(sorted(t))for t in triangles.tolist())
  vertex=np.concatenate((pos,norm,uv,colors.astype(np.float32)/255,weights,indices.astype(np.float32)),axis=1).astype('<f4');assert vertex.shape==(nv,20)
  geos.append({'vertex':vertex,'positions':pos,'batches':batches,'inverseBindSHA256':bindHash,'maxWeights':nw,'bones':nb,'sourceGeometry':gi})
 atoms=[];points=[]
 for atom in(x for x in root['children']if x['id']==0x14):
  frame,geo,flags,unused=struct.unpack_from('<4I',raw,dff.child(atom,1)['start']);assert flags&4 and geo<len(geos)and frame<len(frames);atoms.append({'geometry':geo,'frame':frame,'world':frames[frame]});h=np.concatenate((geos[geo]['positions'],np.ones((len(geos[geo]['positions']),1))),axis=1);points.append((frames[frame]@h.T).T[:,:3])
 bank='loader_skin';folder=m.SOURCE/'texdb'/bank;rows=m.metadata(folder/(bank+'.txt'));tocraw=(folder/(bank+'.dxt.toc')).read_bytes();toc=struct.unpack('<'+'I'*(len(rows)+1),tocraw);dat=folder/(bank+'.dxt.dat');assert toc[0]==dat.stat().st_size;textures={};texProof=[]
 with dat.open('rb')as f:
  for i,meta in enumerate(rows):
   if meta['name']not in allTexNames:continue
   offset=toc[i+1];assert offset!=0xffffffff and offset+12<=toc[0];f.seek(offset);header=f.read(12);size=struct.unpack_from('<I',header,8)[0];assert 0<size<=8*1024*1024 and offset+12+size<=toc[0];record=header+f.read(size);p=m.parse_record(record);assert max(p['width'],p['height'])<=2048;top=p['raw'][:p['sizes'][0]];rgba=m.decode(p['format'],p['width'],p['height'],top);assert int(rgba[:,:,3].min())==255,'Alpha semantics unresolved; do not fake a cutout preview';textures[meta['name']]=rgba
   texProof.append({'name':meta['name'],'dat':dat.relative_to(WS).as_posix(),'recordOffset':offset,'recordBytes':len(record),'recordSHA256':sha(record),'encodedTopSHA256':sha(top),'decodedRGBA_SHA256':sha(rgba.tobytes()),'width':p['width'],'height':p['height'],'format':hex(p['format']),'alphaMin':255,'alphaMax':255})
 assert set(textures)==allTexNames;pts=np.concatenate(points);bounds=[pts.min(axis=0),pts.max(axis=0)];report={'schema':'rrp-host-one-production-skin-component-v1','model':entry,'sourceIMG':inventory['IMG'],'nativeResourceBytesCopied':False,'frames':nf,'atomics':[{'geometry':a['geometry'],'frame':a['frame'],'worldMatrixColumnMajor':a['world'].flatten(order='F').tolist()}for a in atoms],'drawBatches':sum(len(geos[a['geometry']]['batches'])for a in atoms),'renderedTriangles':sum(len(b['indices'])//3 for a in atoms for b in geos[a['geometry']]['batches']),'bounds':[b.tolist()for b in bounds],'textures':texProof,'neutralPalette':'32 identity delta matrices; authored four bone weights/indices retained; no animation or real Game pose reconstructed','inverseBindMatrixSHA256':[g['inverseBindSHA256']for g in geos],'allAuthoredDiffusePixelsOpaque':True,'sampler':'Controlled shared GL_LINEAR level0; no cache mip quality/performance claim','materialUniforms':'Authored RGBA/ambient/diffuse coefficients with explicit shared laboratory ambient/three-directional uniforms; not an observed Game snapshot'}
 (ROOT/'asset-manifest.json').write_text(json.dumps(report,indent=2)+'\n');return geos,atoms,textures,bounds,report
if __name__=='__main__':
 _,_,_,_,r=load();print(json.dumps({'model':r['model']['name'],'triangles':r['renderedTriangles'],'batches':r['drawBatches'],'textures':len(r['textures']),'bounds':r['bounds']}))
