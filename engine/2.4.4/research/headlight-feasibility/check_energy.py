"""Deterministic independent numeric checks of the proposed added-light budget."""
from pathlib import Path
import hashlib,json
import numpy as np
OUT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def compute(n,r,l2,l3,c2,c3,e,dtype,coverage=None):
 n,r,l2,l3,c2,c3,e=[np.asarray(x,dtype=dtype)for x in(n,r,l2,l3,c2,c3,e)]
 def w(light):
  a=np.clip(np.sum(n*light,axis=-1),0,1);b=np.clip(np.sum(r*light,axis=-1),0,1)
  return a*np.power(b,np.asarray(10,dtype=dtype))
 w2=w(l2);w3=w(l3)
 result=np.asarray(.25,dtype=dtype)*np.clip(e,0,1)[...,None]*(np.maximum(c2,0)*w2[...,None]/(1+w2)[...,None]+np.maximum(c3,0)*w3[...,None]/(1+w3)[...,None])
 return result if coverage is None else result*np.clip(np.asarray(coverage,dtype=dtype),0,1)[...,None]
def main():
 rng=np.random.default_rng(20261209);count=100000
 n=rng.normal(size=(count,3));n/=np.linalg.norm(n,axis=1)[:,None]
 r=rng.normal(size=(count,3));r/=np.linalg.norm(r,axis=1)[:,None]
 l2=rng.normal(size=(count,3))*rng.uniform(0,4,(count,1));l3=rng.normal(size=(count,3))*rng.uniform(0,4,(count,1))
 c2=rng.uniform(0,1.5,(count,3));c3=rng.uniform(0,1.5,(count,3));e=rng.uniform(-1,2,count)
 expected=compute(n,r,l2,l3,c2,c3,e,np.float64);actual=compute(n,r,l2,l3,c2,c3,e,np.float32)
 bound=np.maximum(c2,c3)/4;assert np.all(actual>=0)and np.all(actual<=bound+2e-6)
 zero=np.zeros_like(c2);assert np.count_nonzero(compute(n,r,l2,l3,zero,zero,e,np.float32))==0
 assert np.count_nonzero(compute(n,r,l2,l3,c2,c3,np.zeros(count),np.float32))==0
 c3off=compute(n,r,l2,l3,c2,zero,e,np.float32)
 assert np.array_equal(c3off,compute(n,r,l2,np.zeros_like(l3),c2,zero,e,np.float32))
 epsilon=1e-4
 before=compute(n,r,l2,l3,c2,zero,e,np.float64)
 after=compute(n,r,l2,l3,c2,np.full_like(c3,epsilon),e,np.float64)
 assert np.all(after-before>=-1e-12)and np.max(after-before)<=epsilon/8+1e-12
 assert np.count_nonzero(compute(n,r,l2,l3,c2,c3,e,np.float32,np.zeros(count)))==0
 half=compute(n,r,l2,l3,c2,c3,e,np.float32,np.full(count,.5))
 assert np.array_equal(half,actual*np.float32(.5))
 # Backfacing w is zero even if a reflection dot is positive. No light is added.
 z=np.array([[0,0,1.]]);back=np.array([[0,0,-1.]])
 assert np.count_nonzero(compute(z,back,back,back,[[1.5]*3],[[1.5]*3],[1],np.float32))==0
 one=compute(z,z,z,z,[[1.5]*3],[[0]*3],[1],np.float64)
 two=compute(z,z,z,z,[[1.5]*3],[[1.5]*3],[1],np.float64)
 assert np.allclose(one,.1875,rtol=0,atol=1e-15)and np.allclose(two,.375,rtol=0,atol=1e-15)
 error=float(np.max(np.abs(actual.astype(float)-expected)));assert error<2e-6
 report={'schema':'rrp-morning-secondary-specular-energy-oracle-v1','status':'passed','randomCases':count,'seed':20261209,'inputDomains':{'normalAndReflection':'unit vectors','nativeLightVectors':'finite length not assumed normalized; random scales0..4','nativeRGB':'0..1.5, includes inherited RW diffuse factor1.5','E':'-1..2, clamped0..1'},'maximumFloat32AbsoluteError':error,'maximumAddedRGB':float(actual.max()),'oneSecondaryPeakRGBAtNative1_5':one.tolist(),'twoSecondaryPeakRGBAtNative1_5':two.tolist(),'mathematicalBounds':{'singleSecondary':'extra[channel] <= C2[channel]/8','twoSecondary':'extra[channel] <= (C2[channel]+C3[channel])/8 <= max(C2[channel],C3[channel])/4','looseGeneralBudget':'extra[channel] <= .25*max(C2[channel],C3[channel])'},'zeroSecondaryExact':True,'zeroEExact':True,'backfacingExactZero':True,'sourceBinding':{n:sha(OUT/n)for n in('check_energy.py','secondary_specular.cpp','secondary_specular.h','secondary_profiles.h','secondary_sha256.h')},'actualGPU':False,'runtimeEnabled':False,'limits':['Independent numeric budget/oracle, not a driver pixel test or proof of minimum implementation precision.','The new secondary term changes the BRDF intentionally. It bounds additional RGB; it is not a physically complete energy-conserving renderer.','Native per-object color attenuation and1.5 multiplier are used once. Original point position/radius cannot be recovered from existing directional uniforms.']}
 report.update(zeroC3IndependentOfItsDirection=True,smallC3FadesContinuously=True,smallC3Epsilon=epsilon,maximumSmallC3Response=float(np.max(after-before)))
 report.update(effectiveCoverageWeighted=True,zeroCoverageExact=True,fractionalCoverageHalfExact=True,coverageDefinition='clamp(fcolor.a*AlphaModulate,0,1) for the16 existing modulated families; otherwise clamp(fcolor.a,0,1). Original alpha operation is unchanged.')
 (OUT/'energy-oracle.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','cases':count,'maxFloat32Error':error,'reportSHA256':sha(OUT/'energy-oracle.json')}))
if __name__=='__main__':main()
