"""Independent exact Decimal corner/sphere oracle and SVD affine cases."""
from pathlib import Path
from datetime import datetime,timezone
from decimal import Decimal,localcontext
import argparse,ctypes as C,hashlib,itertools,json,random,struct,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
class Vec(C.Structure):_fields_=[('x',C.c_float),('y',C.c_float),('z',C.c_float)]
class Mesh(C.Structure):_fields_=[('accepted',C.c_uint64),('count',C.c_uint64),('minimum',Vec),('maximum',Vec),('localAbs',Vec),('reserved',C.c_uint32),('digest',C.c_uint8*32)]
class ObjectID(C.Structure):_fields_=[(x,C.c_uint64)for x in('entity','geometrySerial','meshRevision','transformSerial')]
class ErrorID(C.Structure):_fields_=[(x,C.c_uint64)for x in('frame','contextSerial','programGeneration','sourceContractID','driverContractID','cameraSerial')]
class Sphere(C.Structure):_fields_=[('center',Vec),('radius',C.c_float)]
class Input(C.Structure):_fields_=[('object',ObjectID),('error',ErrorID),('lightSerial',C.c_uint64),('activeMask',C.c_uint32),('geometry',Mesh),('matrix',C.c_float*16),('camera',Vec),('lights',Sphere*3)]
class Envelope(C.Structure):_fields_=[('provided',C.c_uint32),('object',ObjectID),('error',ErrorID),('lightSerial',C.c_uint64),('activeMask',C.c_uint32),('digest',C.c_uint8*32),('matrix',C.c_float*16),('camera',Vec),('lights',Sphere*3),('slack',C.c_double)]
class Interval(C.Structure):_fields_=[('low',C.c_double),('high',C.c_double)]
class Stats(C.Structure):_fields_=[(x,C.c_uint32)for x in('active','tested','cleared','kept','touchOrOverlap','lowerGapZero')]
class Result(C.Structure):_fields_=[('mask',C.c_uint32),('cleared',C.c_uint32),('status',C.c_uint32),('reason',C.c_uint32),('statistics',Stats),('world',Interval*3),('d2lower',C.c_double*3),('r2upper',C.c_double*3)]
def sha(b):return hashlib.sha256(b).hexdigest()
def dec(x):return Decimal.from_float(float(x))
def vec(x):return [x.x,x.y,x.z]
def copy(x):return type(x).from_buffer_copy(bytes(x))
def certify(i,slack=0.):
 e=Envelope();e.provided=1;e.object=copy(i.object);e.error=copy(i.error);e.lightSerial=i.lightSerial;e.activeMask=i.activeMask;e.digest[:]=i.geometry.digest[:];e.matrix[:]=i.matrix[:];e.camera=copy(i.camera)
 for j in range(3):e.lights[j]=copy(i.lights[j])
 e.slack=slack;return e
def exact_world(i):
 lo=vec(i.geometry.minimum);hi=vec(i.geometry.maximum);corners=[]
 for xyz in itertools.product(*zip(lo,hi)):
  corners.append([sum((dec(i.matrix[y*4+x])*dec(xyz[x])for x in range(3)),dec(i.matrix[y*4+3]))for y in range(3)])
 return [min(p[a]for p in corners)for a in range(3)],[max(p[a]for p in corners)for a in range(3)],corners
def main():
 ap=argparse.ArgumentParser();ap.add_argument('build',type=Path);a=ap.parse_args();build=a.build.resolve();assert build.is_relative_to(R/'build');meta=json.loads(build.read_bytes());assert meta['status']=='passed';artifact=meta['artifacts']['Windows'];assert sha((W/artifact['path']).read_bytes())==artifact['sha256'];lib=C.CDLL(str(W/artifact['path']));lib.Cull.argtypes=[C.POINTER(Input),C.POINTER(Envelope),C.POINTER(Result)];lib.Cull.restype=None;lib.ComputeMesh.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint64,C.POINTER(Mesh)];lib.Exact.argtypes=[C.c_uint32];lib.Exact.restype=C.c_double
 for name in('GetSizeState','GetSizeCommand','GetSizeResult'):getattr(lib,name).restype=C.c_uint64
 assert(lib.GetSizeState(),lib.GetSizeCommand(),lib.GetSizeResult())==(C.sizeof(Input),C.sizeof(Envelope),C.sizeof(Result))==(312,264,136)
 rng=random.Random(24639201);nr=np.random.default_rng(24639201);pins=dict(meta['sourceBinding']);pins[build.relative_to(W).as_posix()]=sha(build.read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes());counts={'numericCalls':0,'qualified':0,'noActive':0,'uncertain':0,'quarantine':0,'worldCornerEnclosures':0,'activeSphereProofs':0,'clearedLights':0,'touchOrOverlapKept':0,'SVDNormEnclosures':0,'exactF32DecodeChecks':0};witnesses=[]
 def mesh(points):
  data=np.ascontiguousarray(points,dtype='<f4').tobytes();out=Mesh();lib.ComputeMesh(C.create_string_buffer(data),len(data),0,12,len(points),C.byref(out));assert out.accepted;return out
 def input_for(geometry,matrix,mask=7):
  i=Input();i.object=ObjectID(1,2,3,4);i.error=ErrorID(10,11,12,13,14,15);i.lightSerial=16;i.activeMask=mask;i.geometry=copy(geometry);i.matrix[:]=np.asarray(matrix,'<f4').ravel().tolist();i.camera=Vec(32768,-16384,3);return i
 def run(i,e,expectedStatus=None):
  out=Result();lib.Cull(C.byref(i),C.byref(e),C.byref(out));counts['numericCalls']+=1;assert not(out.mask&~i.activeMask)and(out.mask|out.cleared)==i.activeMask and not(out.mask&out.cleared);assert out.statistics.active==int(i.activeMask&7).bit_count()
  if expectedStatus is not None:assert out.status==expectedStatus,(out.status,out.reason,expectedStatus)
  if out.status!=1:assert out.mask==i.activeMask and out.cleared==0;counts[{0:'uncertain',2:'noActive',3:'quarantine'}[out.status]]+=1;return out
  counts['qualified']+=1
  with localcontext()as ctx:
   ctx.prec=2500;lower,upper,corners=exact_world(i)
   for axis in range(3):assert dec(out.world[axis].low)<=lower[axis]<=upper[axis]<=dec(out.world[axis].high);counts['worldCornerEnclosures']+=1
   for j in range(3):
    if not i.activeMask&(1<<j):continue
    center=[dec(x)for x in vec(i.lights[j].center)];d2=sum((max(lower[k]-center[k],center[k]-upper[k],Decimal(0))**2 for k in range(3)),Decimal(0));r2=(dec(i.lights[j].radius)+dec(e.slack))**2;assert dec(out.d2lower[j])<=d2 and dec(out.r2upper[j])>=r2;counts['activeSphereProofs']+=1
    if out.cleared&(1<<j):assert d2>r2;counts['clearedLights']+=1
    elif d2<=r2:counts['touchOrOverlapKept']+=1
  # Independent spectral-norm sanity of transformed corners; Decimal above is
  # the admission proof, while SVD here cross-checks nonuniform affine cases.
  matrix=np.asarray(i.matrix).reshape(4,4).astype(float);localLo=np.array(vec(i.geometry.minimum));localHi=np.array(vec(i.geometry.maximum));center=(localLo+localHi)/2;extent=(localHi-localLo)/2;singular=np.linalg.svd(matrix[:3,:3],compute_uv=False);radius=np.linalg.norm(extent)*singular[0];worldCenter=matrix[:3,:3]@center+matrix[:3,3]
  for xyz in itertools.product(*zip(localLo,localHi)):
   distance=np.linalg.norm(matrix[:3,:3]@np.asarray(xyz)+matrix[:3,3]-worldCenter);assert distance<=radius+1e-12*max(radius,np.linalg.norm(worldCenter),1e-100);counts['SVDNormEnclosures']+=1
  return out
 # Every finite binary32 exponent class, signs, zero and subnormal samples.
 decode=[0,0x80000000,1,0x80000001,0x7fffff,0x807fffff,0x7f7fffff,0xff7fffff]
 decode += [rng.getrandbits(23)|(exponent<<23)|(rng.randrange(2)<<31)for exponent in range(255)for _ in range(8)]
 for word in decode:expected=struct.unpack('<f',struct.pack('<I',word))[0];assert struct.pack('<d',lib.Exact(word))==struct.pack('<d',expected);counts['exactF32DecodeChecks']+=1
 simple=mesh([[-1,-1,-1],[1,1,1]]);identity=np.eye(4,dtype=np.float32)
 # Exact touch, near touch on either side, tiny/light-radius0, and explicit
 # accumulated-error slack witnesses, all with actual uploaded f32 centers.
 for radius in(0.,2**-120,.5,1.,2**20):
  for side in(-1,0,1):
   i=input_for(simple,identity);distance=np.float32(1+radius);distance=np.nextafter(distance,np.float32(-np.inf if side<0 else np.inf))if side else distance;i.lights[0]=Sphere(Vec(distance,0,0),radius);i.lights[1]=Sphere(Vec(0,0,0),radius);i.lights[2]=Sphere(Vec(100,0,0),1);o=run(i,certify(i),1)
   if radius==1 and side==0:assert o.mask&1;witnesses.append({'name':'exact-touch-kept','mask':o.mask})
 i=input_for(simple,identity,1);i.lights[0]=Sphere(Vec(10,0,0),1);without=run(i,certify(i),1);withSlack=run(i,certify(i,8),1);assert without.mask==0 and withSlack.mask==1;witnesses.append({'name':'distance-slack-restores-light','withoutSlack':without.mask,'withSlack8':withSlack.mask})
 for case in range(3000):
  scale=rng.choice([2**-140,2**-30,.01,1.,1e4,1e20,1e30]);points=(nr.uniform(-1,1,(2,3))*scale).astype('<f4');geometry=mesh(points);u,_,vh=np.linalg.svd(nr.normal(size=(3,3)));singular=np.array(rng.choice([[1,1,1],[.001,2,7],[-1,1,1],[0,0,0],[0,.25,3],[2**-120,2**-100,1e-20],[1e20,1e25,1e30]]),float);linear=(u@np.diag(singular)@vh).astype('<f4');matrix=identity.copy();matrix[:3,:3]=linear;matrix[:3,3]=np.asarray(rng.choice([[0,0,0],[32768,-16384,0],[-32768,16384,0],[1e30,-1e30,1e30]]),'<f4');i=input_for(geometry,matrix,case%8)
  rough=np.max(np.abs(points.astype(float))) * np.max(np.abs(linear.astype(float)))*3+float(np.max(np.abs(matrix[:3,3])))+1;rough=min(rough,np.finfo(np.float32).max/8);translation=matrix[:3,3].astype(float)
  for j in range(3):
   center=np.clip(translation+nr.normal(size=3)*rough,np.finfo(np.float32).min,np.finfo(np.float32).max).astype('<f4');radius=np.float32(min(rough*rng.choice([0,.01,.5,1.,3.]),np.finfo(np.float32).max));i.lights[j]=Sphere(Vec(*map(float,center)),float(radius))
  slack=rng.choice([0.,2**-1074,2**-120,.001,1.,100.]);run(i,certify(i,slack),2 if not i.activeMask else 1)
 # Explicit finite FLT_MAX products remain valid double math (not GPU safety).
 i=input_for(mesh([[-np.finfo(np.float32).max]*3,[np.finfo(np.float32).max]*3]),identity,1);i.matrix[0]=np.finfo(np.float32).max;i.lights[0]=Sphere(Vec(0,0,0),1);run(i,certify(i),1)
 # Unknown/mismatched camera/context/program/driver/source contracts keep all.
 i=input_for(simple,identity);i.lights[0]=Sphere(Vec(10,0,0),1);i.lights[1]=Sphere(Vec(20,0,0),1);i.lights[2]=Sphere(Vec(30,0,0),1)
 for kind in range(27):
  q=copy(i);e=certify(q)
  if kind==0:e.provided=0
  elif kind<7:setattr(e.error,ErrorID._fields_[kind-1][0],999)
  elif kind==7:e.camera.x+=1
  elif kind==8:e.camera.z+=1
  elif kind<13:setattr(e.object,ObjectID._fields_[kind-9][0],999)
  elif kind==13:e.digest[0]^=1
  elif kind==14:e.matrix[3]=1
  elif kind==15:e.lights[0].center.x+=1
  elif kind==16:e.lights[0].radius+=1
  elif kind==17:e.lightSerial+=1
  elif kind==18:e.activeMask=1
  elif kind==19:e.slack=-2**-1074
  elif kind==20:e.slack=float('nan')
  elif kind==21:e.slack=float('inf')
  elif kind==22:e.slack=np.finfo(float).max
  elif kind==23:q.error.driverContractID=0;e=certify(q)
  elif kind==24:q.object.geometrySerial=0;e=certify(q)
  elif kind==25:e.matrix[12]=-0.
  else:e.camera.x=-0.
  run(q,e,0)
 for kind in range(20):
  q=copy(i)
  if kind<16:q.matrix[kind]=float('nan')
  elif kind==16:q.matrix[12]=2**-149
  elif kind==17:q.geometry.minimum.x=float('inf')
  elif kind==18:q.camera.y=float('nan')
  else:q.lights[1].radius=-1
  run(q,certify(q),3)
 actual=[]
 for name in('postbox1','pumpkin01'):
  path=W/'work/engine-graphics-20261209/research/world-material-preview'/(name+'.npz');pins[path.relative_to(W).as_posix()]=sha(path.read_bytes());z=np.load(path,allow_pickle=False);position=np.ascontiguousarray(z['g0_positions'],dtype='<f4');geometry=mesh(position);assert vec(geometry.minimum)==position.min(axis=0).tolist()and vec(geometry.maximum)==position.max(axis=0).tolist();modelRows=[]
  for label,linear,tr in [('identity',np.eye(3),[0,0,0]),('large',np.eye(3),[32768,-16384,0]),('mirror',np.diag([-1,1,1]),[-32768,16384,0]),('shear',[[1,.5,-.2],[0,2,.3],[.1,0,1]],[100,-100,20]),('tiny',np.eye(3)*2**-120,[0,0,0]),('nonuniform',np.diag([.01,100,2]),[0,0,0])]:
   matrix=identity.copy();matrix[:3,:3]=linear;matrix[:3,3]=tr;i=input_for(geometry,matrix);i.lights[0]=Sphere(Vec(*map(float,tr)),1);i.lights[1]=Sphere(Vec(float(tr[0]+1000),float(tr[1]),float(tr[2])),1);i.lights[2]=Sphere(Vec(float(tr[0]+2),float(tr[1]),float(tr[2])),1);o=run(i,certify(i,.125),1);modelRows.append({'transform':label,'mask':o.mask,'cleared':o.cleared})
  actual.append({'model':name,'vertices':len(position),'sourceNPZSHA256':sha(path.read_bytes()),'staticLocalGeometryOnly':True,'skinBoundsClaimed':False,'cases':modelRows})
 assert counts['clearedLights']>500 and counts['qualified']>2500 and counts['worldCornerEnclosures']>7000
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'light-volume-cull-independent-Decimal-SVD-properties-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'artifact':artifact,'seed':24639201,'randomizedInputs':3000,'DecimalPrecisionDigits':2500,'counts':counts,'witnesses':witnesses,'actualStaticModels':actual,'toleranceForCullingProof':0,'SVDRole':'Independent spectral-norm sanity of8transformedcorners and SVD-generated noncommuting/singular/nonuniform transforms. Exact Decimal corner/distance arithmetic is the conservative admission oracle.','runtimeEnabled':False,'actualGame':False,'GLOrADBCalls':0,'errorEnvelopeProducerImplemented':False,'limits':['Certificates are supplied explicit trusted promises, not observed live shader/driver errors. Unknown/stale camera/program/source/driver context keeps all.','A qualified numeric cull does not prove original geometry or shader safety; existing range/material/raster admission remains mandatory.','Computed static local AABBs only; no animated skin bounds or live GPU buffer ownership/mutation tracking.','No CPU/GPU timing or FPS claim.']};target=R/'property-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'counts':counts,'actualModels':actual}))
if __name__=='__main__':main()
