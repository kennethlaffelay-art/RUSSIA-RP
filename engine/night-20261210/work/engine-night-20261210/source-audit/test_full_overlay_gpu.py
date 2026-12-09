"""Full fragment path A/B against independently corrected input-normal reference.

The reference runs the exact old full shader with a CPU-derived source normal
whose old transform yields inverse-transpose(Obj*Bone)*N. Positions/bones stay
unchanged. This exercises active reflection, secondary lobes and fog together.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ctypes as C,hashlib,importlib.util,json,math,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2];G=W/'work/engine-graphics-20261209/research/headlight-feasibility'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=('granted',),required=True);ap.parse_args();helper=R/'test_skin_gpu_v2.py';s=importlib.util.spec_from_file_location('rrp_full_skin_oracle',helper);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.gl.Renderer();U=C.c_uint;I=C.c_int
 for n in('glGetActiveUniform','glGetActiveAttrib'):r.g[n]=r.c.fn(n,None,[U,U,I,C.POINTER(I),C.POINTER(I),C.POINTER(U),C.c_char_p])
 pins={helper.relative_to(W).as_posix():sha(helper.read_bytes()),Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())};old=json.loads((G/'secondary-manifest.json').read_bytes());new=json.loads((R/'overlay76-equivalence.json').read_bytes());rows=[];compares=0;worst=0;fallback=0
 originalScalar,originalVec=r.scalar,r.vec
 def scalar(p,name,value):
  if name=='EnvMapCoefficient':
   originalScalar(p,name,.37)
   originalVec(p,'DirLight2Direction',m.unit(np.array([.4,-.2,.9])));originalVec(p,'DirLight2DiffuseColor',[.22,.31,.4]);originalVec(p,'DirLight3Direction',m.unit(np.array([-.3,.5,.7])));originalVec(p,'DirLight3DiffuseColor',[.35,.2,.11])
  else:originalScalar(p,name,value)
 def vec(p,name,value):originalVec(p,name,[0,0,.2]if name=='FogDistances'else value)
 r.scalar,r.vec=scalar,vec
 selected=[c for c in m.cases()if c['name']in('two-rigid-90-weight0.5','bone-nonuniform','bone-shear','object-and-bone','mirrored-bone','singular-rank2','near-singular-rank2')]
 a=math.radians(50);rx=np.array([[1.,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]);selected.append(dict(name='noncommuting-mixed-rigid',object=np.array([[1.1,.2,0],[0,.8,.1],[0,0,1.3]]),bones=[m.rotz(70),rx],weights=[.35,.65]))
 try:
  ibo=r.buffer(0x8893,np.array([0,1,2],'<u2'));texture=r.texture(np.array([[[255,255,255,255]]],np.uint8))
  for i in range(76):
   pairs=[]
   for stages,base in((old['profiles'][i]['stages'],G),(new['profiles'][i]['stages'],W)):
    pair=[]
    for label in('candidate.vertex','candidate.fragment'):
     row=stages[label];p=(base/row['file'])if'file'in row else(base/row['path']);b=p.read_bytes();assert sha(b)==row['sha256']and len(b)==row['bytes'];pins[p.relative_to(W).as_posix()]=sha(b);pair.append(b)
    pairs.append(pair)
   programs=[m.bind_program(r,*p)for p in pairs];assert m.metadata(r,programs[0],True)==m.metadata(r,programs[1],True)and m.metadata(r,programs[0],False)==m.metadata(r,programs[1],False)
   if i<20:assert pairs[0]==pairs[1];rows.append({'profile':i,'staticShaderPairByteExact':True,'sameUniformAttributeMetadata':True});continue
   cases=[]
   for c in selected:
    oldN,target,b,det=m.normal_values(c);normalRef=m.N if c.get('fallback')else m.unit(np.linalg.solve(b,c['object'].T@target))
    residual=float(np.max(np.abs(m.unit(np.linalg.solve(c['object'].T,b@normalRef))-target)));assert residual<1e-10
    vbos=[]
    for n in(normalRef,m.N):vbos.append(r.buffer(0x8892,np.concatenate((m.POS,np.tile(n,(3,1))),axis=1).astype('<f4')))
    a,*_=m.draw(r,programs[0],c,vbos[0],ibo,texture);bimg,*_=m.draw(r,programs[1],c,vbos[1],ibo,texture);visible=a[:,:,3]>0;assert visible.sum()>1500;assert np.array_equal(a[:,:,3],bimg[:,:,3])and np.array_equal(visible,bimg[:,:,3]>0);delta=np.abs(a[:,:,:3].astype(int)-bimg[:,:,:3].astype(int));error=int(delta.max());assert error<=2,(i,c['name'],error);worst=max(worst,error);compares+=int(visible.sum())*3
    if c.get('fallback'):assert np.array_equal(a,bimg);fallback+=1
    cases.append({'name':c['name'],'normalReferenceResidual':residual,'visiblePixels':int(visible.sum()),'maxCombinedRGBDifferenceByte':error,'alphaCoverageByteExact':True,'fallbackEntireRGBAExact':bool(c.get('fallback'))})
   rows.append({'profile':i,'sameUniformAttributeMetadata':True,'activePrimarySecondaryReflectionFog':True,'cases':cases})
  report={'schema':'rrp-scopedV3-full-overlay-independent-input-normal-GPU-oracle-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'profiles':rows,'comparedVisibleRGBChannels':compares,'maxCombinedDifferenceByte':worst,'RGBToleranceByte':2,'singularLegacyEntireRGBAExactChecks':fallback,'sourceBinding':pins,'newUniforms':0,'newAttributes':0,'newVaryings':0,'runtimeChanged':False,'actualGame':False,'physicalPhone':False,'reference':'Exactpublished244shader withindependentlyCPUcomputedinputnormal, comparedagainstactualV3shaderwithoriginalnormal; positions/bones/weights/lighting/textures/fogareidentical.','limits':['Reference solvesconstant-weight affine matrixmath, not varyingboneweightderivatives orrealanimatedcharacter.','ANGLEhostdriver only. NoAndroid/device/FPS/heatqualification.','White1x1environment/diffusetextures isolatefullBRDF/palette/alpha/fog interactions but not authoredreflectiontexturefrequency.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==v for n,v in pins.items());p=R/'skin-full-overlay-gpu.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'profiles':len(rows),'comparedChannels':compares,'maxError':worst,'fallbackExact':fallback}))
if __name__=='__main__':main()
