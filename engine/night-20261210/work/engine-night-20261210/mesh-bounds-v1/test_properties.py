"""Independent Python integers/minmax/hashlib vs the actual compiled C++ parser."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,json,random,struct,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
class Vec(C.Structure):_fields_=[('x',C.c_float),('y',C.c_float),('z',C.c_float)]
class Result(C.Structure):_fields_=[('accepted',C.c_uint64),('count',C.c_uint64),('minimum',Vec),('maximum',Vec),('localAbs',Vec),('reserved',C.c_uint32),('digest',C.c_uint8*32)]
def sha(b):return hashlib.sha256(b).hexdigest()
def fbits(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def vector(v):return [v.x,v.y,v.z]
def ref(p,po,ps,pc,index,io,ic,mode,first,count,budget,pl=None,il=None):
 pl=len(p)if pl is None else pl;il=len(index)if il is None else il
 if not 0<budget<=2**20 or not 0<count<=budget or not 0<pl<=64*1024**2 or ps<12 or pc<1 or po+(pc-1)*ps+12>pl:return None
 if mode not in(0,1,2)or first+count>2**64-1:return None
 if mode:
  width=2 if mode==1 else 4
  if not 0<il<=64*1024**2 or ic<1 or io+(ic-1)*width+width>il or first+count>ic:return None
 elif first+count>pc:return None
 stream=bytearray(b'RRP-MB1\0'+struct.pack('<IQ',int(mode!=0),count));points=[]
 for n in range(first,first+count):
  logical=struct.unpack_from('<H'if mode==1 else'<I',index,io+n*width)[0]if mode else n
  if logical>=pc:return None
  words=struct.unpack_from('<III',p,po+logical*ps)
  if any(w&0x7f800000==0x7f800000 for w in words):return None
  point=struct.unpack('<fff',struct.pack('<III',*words));points.append(point);stream.extend(struct.pack('<QIII',logical,*words))
 a=np.asarray(points,np.float64);minimum=a.min(axis=0);maximum=a.max(axis=0);absolute=np.abs(a).max(axis=0)
 minimum[minimum==0]=0.;maximum[maximum==0]=0.;absolute[absolute==0]=0.
 return {'minimumBits':[fbits(x)for x in minimum],'maximumBits':[fbits(x)for x in maximum],'absBits':[fbits(x)for x in absolute],'SHA256':sha(stream),'count':count}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('build',type=Path);args=ap.parse_args();build=args.build.resolve();assert build.is_relative_to(R/'build');meta=json.loads(build.read_bytes());assert meta['status']=='passed';pins=dict(meta['sourceBinding']);pins[build.relative_to(W).as_posix()]=sha(build.read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes());entry=meta['artifacts']['Windows'];dll=W/entry['path'];assert sha(dll.read_bytes())==entry['sha256'];lib=C.CDLL(str(dll));U=C.c_uint64;P=C.c_void_p
 lib.Compute.argtypes=[P,U,U,U,U,P,U,U,U,C.c_uint32,U,U,U,C.POINTER(Result)];lib.Compute.restype=None;lib.RawSHA.argtypes=[P,U,P];lib.RawSHA.restype=C.c_uint32;lib.Adapt.argtypes=[C.POINTER(Result),U,U,U,P,P];lib.Adapt.restype=C.c_uint32
 rng=random.Random(2460718);counts={'actualComputeCalls':0,'valid':0,'invalidAll88BytesZero':0,'SHA256AgainstHashlib':0,'rangeAccepted':0,'rangeRejectedAllZero':0,'storageEquivalentSHA256':0};records=[]
 def run(p,po,ps,pc,index=b'',io=0,ic=0,mode=0,first=0,count=None,budget=2**20,pl=None,il=None):
  count=pc if count is None else count;pb=C.create_string_buffer(bytes(p));ib=C.create_string_buffer(bytes(index));out=Result();lib.Compute(pb,len(p)if pl is None else pl,po,ps,pc,ib,len(index)if il is None else il,io,ic,mode,first,count,budget,C.byref(out));counts['actualComputeCalls']+=1;expected=ref(p,po,ps,pc,index,io,ic,mode,first,count,budget,pl,il)
  if expected is None:assert bytes(out)==bytes(88);counts['invalidAll88BytesZero']+=1;return out
  assert out.accepted==1 and out.count==expected['count'];assert [fbits(x)for x in vector(out.minimum)]==expected['minimumBits'];assert [fbits(x)for x in vector(out.maximum)]==expected['maximumBits'];assert [fbits(x)for x in vector(out.localAbs)]==expected['absBits'];assert bytes(out.digest).hex()==expected['SHA256'];counts['valid']+=1;counts['SHA256AgainstHashlib']+=1;return out
 def adapt(out,entity=1,serial=2,revision=3):
  local=(C.c_float*3)(99,99,99);digest=(C.c_uint8*32)(*([99]*32));accepted=lib.Adapt(C.byref(out),entity,serial,revision,local,digest);expected=out.accepted and entity and serial and revision and max(vector(out.localAbs))<=4096
  assert bool(accepted)==bool(expected)
  if accepted:assert [fbits(x)for x in local]==[fbits(x)for x in vector(out.localAbs)]and bytes(digest)==bytes(out.digest);counts['rangeAccepted']+=1
  else:assert bytes(local)==bytes(12)and bytes(digest)==bytes(32);counts['rangeRejectedAllZero']+=1
 for length in(list(range(0,130))+[255,256,511,512,1023,4096,65536,1048576]):
  data=rng.randbytes(length);out=(C.c_uint8*32)();assert lib.RawSHA(C.create_string_buffer(data),length,out)==1 and bytes(out).hex()==sha(data);counts['SHA256AgainstHashlib']+=1
 for case in range(1600):
  pc=rng.randint(1,65);ps=rng.randint(12,65);po=rng.randint(0,17);p=bytearray(rng.randbytes(po+(pc-1)*ps+12+rng.randint(0,9)))
  for j in range(pc):
   words=[]
   for c in range(3):
    bits=rng.getrandbits(32)
    if bits&0x7f800000==0x7f800000:bits^=0x00800000
    if case%7==0:bits=rng.choice([0,0x80000000,1,0x80000001,0x007fffff,0x807fffff,0x7f7fffff,0xff7fffff])
    words.append(bits)
   struct.pack_into('<III',p,po+j*ps,*words)
  mode=rng.randrange(3);count=rng.randint(1,pc);first=rng.randint(0,pc-count);index=b'';io=ic=0
  if mode:
   width=2 if mode==1 else 4;first=rng.randint(0,4);ic=first+count+rng.randint(0,5);io=rng.randint(0,9);index=bytearray(rng.randbytes(io+ic*width+rng.randint(0,7)))
   for j in range(ic):struct.pack_into('<H'if mode==1 else'<I',index,io+j*width,rng.randrange(pc))
  result=run(p,po,ps,pc,index,io,ic,mode,first,count);adapt(result)
  if case%8==0:adapt(result,serial=0)
  # Independent equivalent physical layout, same logical positions/index order.
  if case%10==0:
   packed=b''.join(p[po+j*ps:po+j*ps+12]for j in range(pc));equiv=run(packed,0,12,pc,index,io,ic,mode,first,count);assert bytes(result.digest)==bytes(equiv.digest);counts['storageEquivalentSHA256']+=1
  if case%5==0:
   if mode:
    changed=bytearray(index);struct.pack_into('<H'if mode==1 else'<I',changed,io+first*(2 if mode==1 else 4),pc);run(p,po,ps,pc,changed,io,ic,mode,first,count)
   else:run(p,po,ps,pc,first=pc,count=1)
   selected=struct.unpack_from('<H'if mode==1 else'<I',index,io+first*(2 if mode==1 else 4))[0]if mode else first;bad=bytearray(p);struct.pack_into('<I',bad,po+selected*ps,rng.choice([0x7f800000,0xff800000,0x7fc00000,0x7f800001]));run(bad,po,ps,pc,index,io,ic,mode,first,count)
 # Descriptor arithmetic attacks are metadata only; no unreadable memory is run.
 base=struct.pack('<fffffffff',-1,2,3,4,-5,6,7,8,-9)
 for keyword,value in [('po',2**64-1),('ps',2**64-1),('pc',2**64-1),('pl',64*1024**2+1),('pl',0),('ps',11),('budget',0),('budget',2**20+1),('first',2**64-1),('count',0),('count',2**20+1),('mode',9)]:
  params={'p':base,'po':0,'ps':12,'pc':3,'count':3};params[keyword]=value;run(**params)
 out=Result();lib.Compute(C.c_void_p(2**(C.sizeof(P)*8)-8),36,0,12,3,None,0,0,0,0,0,3,2**20,C.byref(out));assert bytes(out)==bytes(88);counts['invalidAll88BytesZero']+=1;counts['actualComputeCalls']+=1
 # Unreferenced nonfinite positions and untouched padding must not expand draw.
 unused=bytearray(base);struct.pack_into('<I',unused,24,0x7fc00000);r=run(unused,0,12,3,struct.pack('<HH',0,1),0,2,1,0,2);adapt(r);assert vector(r.maximum)==[4.,2.,6.]
 actual=[];fixture=R/'fixtures';fixture.mkdir(exist_ok=True)
 for name in('postbox1','pumpkin01'):
  source=W/'work/engine-graphics-20261209/research/world-material-preview'/(name+'.npz');pins[source.relative_to(W).as_posix()]=sha(source.read_bytes());z=np.load(source,allow_pickle=False);position=np.ascontiguousarray(z['g0_positions'],dtype='<f4');indices=np.ascontiguousarray(z['g0_indices'].ravel(),dtype='<u2');assert position.ndim==2 and position.shape[1]==3 and indices.max()<len(position)
  rawp=position.tobytes();rawi=indices.tobytes();pfile=fixture/(name+'.positions.bin');ifile=fixture/(name+'.indices-u16.bin');pfile.write_bytes(rawp);ifile.write_bytes(rawi)
  for pth in(pfile,ifile):pins[pth.relative_to(W).as_posix()]=sha(pth.read_bytes())
  result=run(rawp,0,12,len(position),rawi,0,len(indices),1,0,len(indices));adapt(result);used=position[indices].astype(np.float64);assert vector(result.minimum)==used.min(axis=0).tolist()and vector(result.maximum)==used.max(axis=0).tolist()
  interleaved=bytearray(7+(len(position)-1)*37+12+11)
  for j in range(len(position)):interleaved[7+j*37:7+j*37+12]=rawp[j*12:j*12+12]
  equivalent=run(interleaved,7,37,len(position),b'pad!!'+indices.astype('<u4').tobytes()+b'!!!',5,len(indices),2,0,len(indices));assert bytes(equivalent.digest)==bytes(result.digest);counts['storageEquivalentSHA256']+=1
  array=run(rawp,0,12,len(position));adapt(array)
  actual.append({'model':name,'staticLocalMeshOnly':True,'skinDeformationBounds':False,'sourceNPZSHA256':sha(source.read_bytes()),'vertices':len(position),'triangles':len(indices)//3,'references':len(indices),'referencedUniqueVertices':len(np.unique(indices)),'minimum':vector(result.minimum),'maximum':vector(result.maximum),'localAbs':vector(result.localAbs),'indexedSemanticSHA256':bytes(result.digest).hex(),'numpyMinmaxExact':True,'unalignedStride37Offset7U32StorageSameSHA256':True,'fullPositionArraySemanticSHA256':bytes(array.digest).hex()})
 # A mutable fabricated Result/lease remains trusted input, NOT attestation.
 forged=Result();forged.accepted=1;forged.count=1;forged.digest[0]=1;assert lib.Adapt(C.byref(forged),1,2,3,(C.c_float*3)(),(C.c_uint8*32)())==1
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'owned-static-mesh-bounds-independent-properties-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'artifact':entry,'randomSeed':2460718,'randomizedInputs':1600,'counts':counts,'actualStaticModels':actual,'forgedResultAcceptedDemonstratesNoAttestation':True,'noGLOrADBCalls':True,'actualGame':False,'limits':['Readable live allocation length, exclusive immutable ownership and mutation/lease freshness are caller preconditions, not provable from a pointer descriptor.','SHA256 is a full semantic ordered referenced index/position digest. It does not hash unrelated VBO attributes/padding/unreferenced vertices, authenticate a renderer or establish raster/helper envelopes.','Static local positions only. No undeformed skinned mesh is claimed to bound its animated pose.','The parser validates bounds and work limits; Range549e material/camera/matrix/draw freshness and raster certificates remain separate obligations.']};target=R/'property-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'counts':counts,'actualModels':actual}))
if __name__=='__main__':main()
