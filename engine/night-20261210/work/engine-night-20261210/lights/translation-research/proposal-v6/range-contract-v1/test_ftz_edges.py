"""Additional true-subnormal/helper-division stresses; frozen header unchanged."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[5]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=R/'test_range.py';spec=importlib.util.spec_from_file_location('rrp_range_ro_ops',parent);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);report=R/'host-property-report.json';assert sha(report.read_bytes())=='40932ff8cf7e5420ec081b072ad9d2a83b3589cd23691c4aa4a2ac7f517c6cde';old=json.loads(report.read_bytes());dll=W/old['artifact']['path'];assert sha(dll.read_bytes())==old['artifact']['sha256'];lib=C.CDLL(str(dll));fn=lib.EvaluateRange;F=C.POINTER(C.c_float);D=C.POINTER(C.c_double);fn.argtypes=[F,F,D,F,F,F,C.c_uint32,C.c_uint32,C.c_uint32,F,D];fn.restype=C.c_uint32;Base=t.Ops;instances=[];mode='gradual'
 class TraceOps(Base):
  def __init__(self,ftz):super().__init__(ftz);self.flushed=0;self.denormInputs=0;instances.append(self)
  def f(self,x):
   v=np.float32(x)
   if self.ftz and 0<abs(v)<np.finfo(np.float32).tiny:self.flushed+=1
   return super().f(x)
  def source(self,x):
   v=np.float32(x)
   if mode=='DAZ+FTZ'and 0<abs(v)<np.finfo(np.float32).tiny:self.denormInputs+=1;return np.copysign(np.float32(0),v)
   return v
  def add(self,a,b):return self.f(float(self.source(a))+float(self.source(b)))
  def sub(self,a,b):return self.f(float(self.source(a))-float(self.source(b)))
  def mul(self,a,b):return self.f(float(self.source(a))*float(self.source(b)))
  def div(self,a,b):a,b=self.source(a),self.source(b);assert b!=0;return self.f(float(a)/float(b))
 t.Ops=TraceOps;rows=[];flushed=0;daz=0;differences=0;smallest=0.
 with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
  for coefficient,localExponent,wvalue in((2.**-100,-40,1.),(2.**-60,-55,65536.),(1.,-130,1.),(64.,-130,65536.),(2.**-120,0,65536.),(1.,-60,1/256)):
   matrix=np.eye(4,dtype=np.float32);matrix[:3,:3]=np.eye(3,dtype=np.float32)*np.float32(coefficient);local=np.full(3,np.float32(2.**localExponent));positions=np.array([[-.75,-.625,.5],[.75,-.625,.5],[0,.75,.5]],np.float32)*local;lam=np.array([[.25,.25,.5],[.265625,.234375,.5],[.234375,.25,.515625],[.25,.234375,.515625]],np.float32);w=np.full(3,wvalue,np.float32);cert=np.array([1.5,wvalue,wvalue,1/wvalue,17.,1.],np.float64);camera=np.zeros(3,np.float32);light=np.zeros((3,3),np.float32);radii=np.ones(3,np.float32);packet=np.empty(48,np.float32);proof=np.empty(15,np.float64);code=fn(matrix.ctypes.data_as(F),local.ctypes.data_as(F),cert.ctypes.data_as(D),camera.ctypes.data_as(F),light.ctypes.data_as(F),radii.ctypes.data_as(F),0,0,1,packet.ctypes.data_as(F),proof.ctypes.data_as(D));assert code&1 and not code&2 and np.all(packet.view(np.uint32)==0);base=np.tile(np.array([.2,.3,.4],np.float32),(3,1));results={}
   for mode in('gradual','FTZ','DAZ+FTZ'):
    result=t.emulate(matrix,positions,lam,w,packet,proof,base,mode!='gradual');instance=instances[-1];flushed+=instance.flushed;daz+=instance.denormInputs;result['flushedResults']=instance.flushed;result['denormalInputsFlushed']=instance.denormInputs;results[mode]=result
   if results['gradual']['maxRelativeVarying']!=results['FTZ']['maxRelativeVarying']:differences+=1
   rows.append({'basisCoefficient':coefficient,'localExponent':localExponent,'clipW':wvalue,'acceptedNativeWithZeroPacket':True,'proofBounds':proof.tolist(),'models':results})
  assert flushed>0 and differences>0 and daz>0
  # A perspective helper lane can approach a rational interpolation pole while
  # all raw values remain finite. Such a certificate is explicitly rejected.
  matrix=np.eye(4,dtype=np.float32);local=np.ones(3,np.float32);camera=np.array([0,0,3],np.float32);light=np.array([[0,0,.45]]*3,np.float32);radii=np.ones(3,np.float32);packet=np.empty(48,np.float32);proof=np.empty(15,np.float64);cert=np.array([3.,1.,4.,.0001,17.,1.],np.float64);code=fn(matrix.ctypes.data_as(F),local.ctypes.data_as(F),cert.ctypes.data_as(D),camera.ctypes.data_as(F),light.ctypes.data_as(F),radii.ctypes.data_as(F),7,2,1,packet.ctypes.data_as(F),proof.ctypes.data_as(D));assert not code&1 and np.all(packet.view(np.uint32)==0)
 pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(parent,Path(__file__),R/'range_snapshot.h',report,dll)};result={'schema':'rrp-v6-range-contract-subnormal-helper-edges-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','sourceBinding':pins,'acceptedCases':len(rows),'arithmeticModels':['gradual float32','FTZ float32 results','DAZ input +FTZ result float32'],'subnormalResultsFlushed':flushed,'denormalInputsFlushed':daz,'casesWithDifferentFiniteGradualVsFTZVaryings':differences,'perspectivePoleCertificateRejectedAll48Zero':True,'rows':rows,'actualCXXAdmission':True,'GLExecuted':False,'ADBUsed':False,'runtimeEnabled':False,'limits':['DAZ/FTZ models apply to explicit emulated shader binary32 arithmetic; CPU admission bounds are computed with the compiled host default binary64 environment.','Finite arithmetic and zero-normal guarded fallback do not imply identical visual precision between gradual/FTZ hardware.','Synthetic certified helper quads only; no real renderer certificate producer or GPU driver behavior is established.']};p=R/'ftz-edge-report.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'accepted':len(rows),'flushedResults':flushed,'DAZInputs':daz,'differentFiniteCases':differences}))
if __name__=='__main__':main()
