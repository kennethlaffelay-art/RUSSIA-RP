"""Independent exact-dyadic bounds/semantic SHA/static-assets peer. No GL/ADB."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction
import ctypes as C,hashlib,json,re,struct,subprocess,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'mesh-bounds-v1';B=A/'build/r-e499c10b'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
class Result(C.Structure):_fields_=[('accepted',C.c_uint64),('count',C.c_uint64),('rest',C.c_uint8*72)]
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(w):
 e=(w>>23)&255;f=w&0x7fffff;assert e!=255
 mant=f if e==0 else f+(1<<23);power=-149 if e==0 else e-150
 return (-1 if w>>31 else 1)*Fraction(mant)*(Fraction(2)**power)
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith('work/')and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 proof=load(A/'proof.json','cc276d23039fb418d989f557faf1ae08d1e8f38078eec8677060a80f4a534158');bindings(proof)
 reports={name:load(W/entry['path'],entry['sha256'])for name,entry in proof['evidence'].items()}
 for report in reports.values():assert report['status']=='passed';bindings(report)
 build=reports['build'];vm=reports['nativeARMVM'];prop=reports['propertiesAndStaticModels'];edge=reports['indexAndBudgetEdges'];header=pin(A/'mesh_bounds.h','daacc1be21360adbebd6cfbe2b189ffcccff3bc54b5f52bb01666aea34cad2f7').decode();adapter=pin(A/'range_adapter.h','86c6b8aa7fef35808174485a90c22117db0da27a62238c932fbff59b39bbd204').decode();readme=pin(A/'README.md').decode()
 assert build['deterministic']['checks']==268 and build['deterministic']['returnCode']==build['deterministic']['failures']==0 and C.sizeof(Result)==build['deterministic']['resultBytes']==88
 assert vm['buildReceiptSHA256']==sha((B/'report.json').read_bytes())
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  item=build['artifacts'][abi];binary=pin(W/item['path'],item['sha256'],item['bytes']);assert binary[:4]==b'\x7fELF'and binary[4]==cl and struct.unpack_from('<H',binary,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/item['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
  if abi in vm['ABIs']:row=vm['ABIs'][abi];assert row['checks']==268 and row['failures']==row['returnCode']==0 and row['externalCallStubs']==[]and not row['actualAndroidProcess']
 dll=build['artifacts']['Windows'];pin(W/dll['path'],dll['sha256'],dll['bytes']);lib=C.CDLL(str(W/dll['path']));U=C.c_uint64;P=C.c_void_p;lib.Compute.argtypes=[P,U,U,U,U,P,U,U,U,C.c_uint32,U,U,U,C.POINTER(Result)];lib.Compute.restype=None;lib.Adapt.argtypes=[C.POINTER(Result),U,U,U,P,P];lib.Adapt.restype=C.c_uint32
 calls=valid=rejects=dyadic=0;rows=[]
 def call(data,indices=None,mode=0,logical=None,po=0,stride=12,pc=None,io=0,count=None):
  nonlocal calls,valid,rejects,dyadic
  pc=(len(data)-po)//stride if pc is None else pc
  if logical is None:logical=list(range(pc))if mode==0 else indices
  count=len(logical)if count is None else count;packed=b''if mode==0 else b'head!'+b''.join(int(i).to_bytes(2 if mode==1 else 4,'little')for i in indices);io=0 if mode==0 else 5
  pb=C.create_string_buffer(data);ib=C.create_string_buffer(packed);out=Result();lib.Compute(pb,len(data),po,stride,pc,ib,len(packed),io,len(indices)if mode else 0,mode,0,count,1<<20,C.byref(out));calls+=1
  used=[data[po+i*stride:po+i*stride+12]for i in logical];words=[struct.unpack('<III',b)for b in used]
  if any(w&0x7f800000==0x7f800000 for xyz in words for w in xyz):assert bytes(out)==bytes(88);rejects+=1;return out
  assert out.accepted==1 and out.count==count;stream=b'RRP-MB1\0'+int(mode!=0).to_bytes(4,'little')+count.to_bytes(8,'little')+b''.join(i.to_bytes(8,'little')+b for i,b in zip(logical,used));assert bytes(out)[56:]==hashlib.sha256(stream).digest()
  expected=[]
  for kind in ('min','max','abs'):
   for axis in range(3):
    candidate=[xyz[axis]for xyz in words]
    if kind=='abs':candidate=[w&0x7fffffff for w in candidate]
    chosen=(min if kind=='min'else max)(candidate,key=exact);expected.append(0 if chosen&0x7fffffff==0 else chosen)
  assert struct.unpack_from('<9I',bytes(out),16)==tuple(expected);assert bytes(out)[52:56]==bytes(4);valid+=1;dyadic+=len(words)*3;return out
 # Exact dyadic scalar reference differs from floating min/max or bit-sort.
 special=[0,0x80000000,1,0x80000001,0x007fffff,0x807fffff,0x00800000,0x80800000,0x3f800000,0xbf800000,0x7f7fffff,0xff7fffff]
 for n in range(len(special)):
  points=b''.join(struct.pack('<III',special[(n+j)%12],special[(n+2*j+1)%12],special[(n+3*j+2)%12])for j in range(4))
  call(points);a=call(points,[3,0,3,1],1);b=call(points,[3,0,3,1],2);assert bytes(a)==bytes(b)
 zero=b'\0'*12;minus=struct.pack('<III',0x80000000,0,0);a=call(zero);b=call(minus);assert bytes(a)[16:52]==bytes(b)[16:52]and bytes(a)[56:]!=bytes(b)[56:]
 duplicated=struct.pack('<fff',1,2,3)*2;a=call(duplicated,[0],1);b=call(duplicated,[1],1);assert bytes(a)[16:52]==bytes(b)[16:52]and bytes(a)[56:]!=bytes(b)[56:]
 array=call(duplicated);indexed=call(duplicated,[0,1],1);assert bytes(array)[16:52]==bytes(indexed)[16:52]and bytes(array)[56:]!=bytes(indexed)[56:]
 unused=zero+struct.pack('<III',0x7fc00000,0,0);a=call(unused,[0],1);b=call(zero,[0],1);assert bytes(a)==bytes(b)
 for w in (0x7f800000,0xff800000,0x7fc00000,0x7f800001):call(struct.pack('<III',w,0,0))
 models=[]
 for row in prop['actualStaticModels']:
  name=row['model'];z=np.load(W/'work/engine-graphics-20261209/research/world-material-preview'/f'{name}.npz',allow_pickle=False);position=np.ascontiguousarray(z['g0_positions'],dtype='<f4');indices=np.asarray(z['g0_indices'],dtype='<u2').ravel();assert pin(A/'fixtures'/f'{name}.positions.bin')==position.tobytes()and pin(A/'fixtures'/f'{name}.indices-u16.bin')==indices.tobytes()
  indexed=call(position.tobytes(),indices.tolist(),1);full=call(position.tobytes());assert bytes(indexed)[56:].hex()==row['indexedSemanticSHA256']and bytes(full)[56:].hex()==row['fullPositionArraySemanticSHA256']
  interleaved=bytearray(7+(len(position)-1)*37+12)
  for j,p in enumerate(position):interleaved[7+j*37:7+j*37+12]=p.tobytes()
  equivalent=call(bytes(interleaved),indices.tolist(),2,po=7,stride=37,pc=len(position));assert bytes(indexed)==bytes(equivalent)
  expectedbounds=np.r_[row['minimum'],row['maximum'],row['localAbs']].astype('<f4');assert bytes(indexed)[16:52]==expectedbounds.tobytes();models.append({'name':name,'vertices':len(position),'triangles':len(indices)//3,'exactDyadicBoundsAndSemanticSHARecomputed':True,'strided37Offset7U32Equivalent':True})
 # Typed range conversion does not reauthenticate a mutable caller Result.
 forged=Result();forged.accepted=1;forged.count=1;forged.rest[40]=1;local=(C.c_float*3)();digest=(C.c_uint8*32)();assert lib.Adapt(C.byref(forged),1,2,3,local,digest)==1
 for field in ('accepted','count'):
  bad=Result.from_buffer_copy(bytes(forged));setattr(bad,field,0);local=(C.c_float*3)(99,99,99);digest=(C.c_uint8*32)(*([99]*32));assert lib.Adapt(C.byref(bad),1,2,3,local,digest)==0 and bytes(local)==bytes(12)and bytes(digest)==bytes(32)
 # Independently recompute max-budget semantic digest in chunked hashlib; no
 # second million-reference C++ parser run is necessary for this closure.
 h=hashlib.sha256(b'RRP-MB1\0'+struct.pack('<IQ',1,1<<20));chunk=(bytes(8)+struct.pack('<fff',-1,2,-3))*(1<<16)
 for _ in range(16):h.update(chunk)
 assert h.hexdigest()==edge['maximumReferenceSHA256']and edge['maximumAcceptedReferences']==1<<20 and len(edge['rejectedIndexMetadata'])==18
 history=load(A/'history-edge-v1/finding.json');assert history['observedAccepted']and 'fixture assertion only'in history['scope']
 # Descriptor integer validation and primitive bounds precede every data read.
 assert header.index('!readableSpan(p.data,p.byteLength)')<header.index('for(u64 n=0;n<draw.count;n++)')and 'multiply(count-1,stride,delta)&&add(offset,delta,last)&&inside(last,element,length)'in header
 assert 'if(!add(draw.first,draw.count,end))return {}'in header and 'if(logical>=p.vertexCount)return {}'in header
 assert 'x>range::LocalLimit'in adapter and 'mesh.accepted!=1'in adapter and 'for(u32 j=0;j<32;j++)'in adapter
 for text in ('readable allocation','keep it immutable','not a whole-VBO','fabricating a Result','No animated skin AABB claim'):assert text in readme
 pin(Path(__file__));result={'schema':'rrp-mesh-bounds-independent-exact-dyadic-parser-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-owned-static-CPU-parser-OFF','blockersForStatedScope':[],'sourceBinding':pins,'resultBytes':88,'fullSemanticDigestBytes':32,'independentFrozenDLLCalls':calls,'independentValidCalls':valid,'independentNonfiniteAll88ByteZeroRejections':rejects,'exactDyadicReferencedComponentsCompared':dyadic,'models':models,'maxReferenceHashlibDigestIndependentlyRecomputed':h.hexdigest(),'forgedResultAcceptedNoAttestationWitnessRepeated':True,'hostAuthorChecksSourceBound':268,'ARM32VMChecksSourceBound':268,'ARM64VMChecksSourceBound':268,'threeABIsUndefinedImportsIndependentlyChecked':0,'authorRandomizedInputCountSourceBound':1600,'authorComputeCallCountSourceBound':2420,'authorHashlibComparisonsSourceBound':1905,'authorIndexMetadataRejectCasesSourceBound':18,'readableImmutableSpanPreconditionRequired':True,'noLiveBufferOrRasterOwnershipAuthentication':True,'runtimeEnabled':False,'GLExecuted':False,'ADBUsed':False,'actualGame':False,'physicalGPU':False,'sourceReview':['All descriptor extent/draw arithmetic uses checkedu64 before read; pointerinteger spanend checks are conservative and assume a genuinely readable owned allocation.','The full declared position/index arrays must fit even when selected draw is a subset. Only referenced vertex values must be finite; arrays mode ignores index descriptor.','Bitwisefinite classification and integer order extrema avoid hostFTZ loss of subnormals. Bounds canonicalize+0; full SHA retains raw±0,duplicate/order/logicalindex distinctions.','SHA domain+mode0arrays/1indexed+LEu64count+orderedLEu64indices/rawXYZ establishes semantic sequence identity independent of physicalstride/padding/u16vsu32. It deliberately excludes unreferenced data/nativebufferidentity/attributes.','Rangeadapter copies full32byte digest and localAbs into549e with callerlease IDs,finite/nonnegative<=4096 checks and zeroed rejection. It does not recompute or authenticate a callerfabricatedResult,lease,draworbuffer.','SHA streaming arithmetic is bounded to20+20×2^20semantic bytes in compute; fixed stack storage/noallocation. No coordinates are clamped.'],'limits':['Independent exact rational/dyadic extrema and hashlib streams are compared against selected actual frozenDLL calls and both authored STATIC models. The full1600random/property and268deterministic/ARMVM matrices remain source/binary-bound prior evidence,not rerun here.','Maximum2^20 stream digest independently recomputed; prior actualC++maximum-boundary execution remains source-bound. Old wrongu16descriptor rejection expectation is preserved and corrected without changing parser.','Result88byteallzero and typed conversion rejection are not memory safety for arbitrary unreadable pointers or cryptographicattestation. Ownership/immutable lifetime/revision coherence remain callerpreconditions.','Static local positions only. No baseVertex,compressedpositions,primitive topology,animatedskin/accessory deformation,morphing or runtimeGPUbuffer mapping is supported.','No GL/Android/Game renderer integration,camera/program freshness,raster/helpercertificate producer,physicalGPU,timing,FPS,thermal or battery claim.']}
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins),'calls':calls,'valid':valid,'rejections':rejects,'dyadicComponents':dyadic}))
if __name__=='__main__':main()
