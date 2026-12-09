"""Bounded linear algebra counterexample; no GPU or production writes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,math
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(v):return v/np.linalg.norm(v)
def one(o,b,n,t):
 # Actual captured row-vector Btl is transpose of the local position matrix.
 actual=unit(np.linalg.solve(o.T,b@n))
 full=o@b
 target=unit(np.linalg.solve(full.T,n))
 tangent=unit(full@t)
 return {'legacyNormal':actual.tolist(),'fullNormal':target.tolist(),'worldTangent':tangent.tolist(),'legacyPerpendicularResidual':float(abs(actual@tangent)),'fullPerpendicularResidual':float(abs(target@tangent)),'normalAngleDegrees':float(math.degrees(math.acos(np.clip(actual@target,-1,1))))}
def main():
 pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(P/'normal_math/normal_adapter.cpp',P/'lighting/skin_transform.cpp',P/'lighting/skinned-multi/skinned_multi_transform.cpp',P/'lighting/known_skin_profiles.h',Path(__file__))}
 n=unit(np.array([1.,1.,1.]));t=unit(np.array([1.,-1.,0.]))
 cases=[]
 for name,o,b in(('bone-nonuniform',np.eye(3),np.diag([2.,.5,1.])),('bone-shear',np.eye(3),np.array([[1.,.6,0.],[0.,1.,.3],[0.,0.,1.]])),('both-object-and-bone',np.array([[1.1,.2,0],[0,.8,.1],[0,0,1.3]]),np.array([[1.4,.4,0],[0,.7,.2],[0,0,1.1]])),('orthogonal-bone',np.eye(3),np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]]))):
  row={'name':name,'objectPositionMatrix':o.tolist(),'bonePositionMatrix':b.tolist(),'inputNormal':n.tolist(),'inputTangent':t.tolist(),**one(o,b,n,t)};assert row['fullPerpendicularResidual']<1e-12;cases.append(row)
 rng=np.random.default_rng(20261210);maxerr=maxangle=0.;worst=None
 for i in range(5000):
  o=np.eye(3)+rng.uniform(-.25,.25,(3,3));b=np.diag(rng.uniform(.25,2.5,3))+rng.uniform(-.3,.3,(3,3))
  if np.linalg.det(o)<=.05 or np.linalg.det(b)<=.05:continue
  normal=unit(rng.normal(size=3));tangent=unit(np.cross(normal,rng.normal(size=3)));row=one(o,b,normal,tangent)
  assert row['fullPerpendicularResidual']<1e-10
  if row['legacyPerpendicularResidual']>maxerr:maxerr=row['legacyPerpendicularResidual'];worst={'index':i,**row}
  maxangle=max(maxangle,row['normalAngleDegrees'])
 assert cases[0]['legacyPerpendicularResidual']>.5 and cases[3]['normalAngleDegrees']<1e-5
 result={'schema':'rrp-skinned-linear-normal-counterexample-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-counterexample','sourceBinding':pins,'namedCases':cases,'randomTrials':5000,'maxLegacyTangentResidual':maxerr,'maxNormalAngleDegrees':maxangle,'worst':worst,'runtimeChanged':False,'GLExecuted':False,'actualGame':False,'scope':'Constant-weight affine bone deformation. Captured position is ObjMatrix*(rowPosition*Btl); present adapter corrects Obj only. Full inverse transpose is an analytic proposed reference.','limits':['No real animation pose/skin frame or frequency of nonuniform bone transforms is observed.','Spatially varying skin weights introduce derivative terms not solved by inverse transpose of one local blended matrix.','Singular/near-singular bone matrices require explicit conservative legacy fallback before production use.','CPU algebra alone does not qualify shader code, driver precision, performance or live integration.']}
 out=R/'skin-normal-counterexample.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(out.read_bytes()),'named':[(r['name'],r['legacyPerpendicularResidual'],r['normalAngleDegrees'])for r in cases],'maxResidual':maxerr,'maxAngle':maxangle}))
if __name__=='__main__':main()
