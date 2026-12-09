"""Embed exact qualified skin programs, actual rounded matrices and CPU targets."""
from pathlib import Path
import hashlib,importlib.util,json,math,struct,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;S=R.parents[1];W=R.parents[3];A=W/'work/engine-night-20261210/source-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def arr(x):return '{'+','.join(format(float(v),'.10g')+('f'if '.'in format(float(v),'.10g')or'e'in format(float(v),'.10g')else'.f')for v in np.asarray(x).ravel())+'}'
def f32(x):return np.asarray(x,dtype=np.float32).astype(float)
def unit(v):return v/np.linalg.norm(v)
def main():
 spec=importlib.util.spec_from_file_location('rrp_skin_source_cases',A/'test_skin_gpu_v2.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
 basefile=A/'current-extraction.json';newfile=A/'candidate-v2-extraction.json';eq=A/'v3-primary28-equivalence.json';assert sha(newfile.read_bytes())=='f6578b00a9941518cd8b938632de7f85aabd5c7f74048b6b3657782de7bebd67'and sha(eq.read_bytes())=='a55b027becde81831af67e1cf1f637b25932b554a58e7ba9bbbbec8ae8624e3f'
 normal=S/'normal_math/normal_adapter.cpp';assert sha(normal.read_bytes())=='3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1';report=S/'build/scene-build-report.json';assert sha(report.read_bytes())=='50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'
 pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(basefile,newfile,eq,normal,report,A/'test_skin_gpu_v2.py')}
 for name,pin in json.loads(report.read_bytes())['sourceSHA256'].items():assert sha((S/name).read_bytes())==pin;pins[(S/name).relative_to(W).as_posix()]=pin
 before=json.loads(basefile.read_bytes())['profiles'];after=json.loads(newfile.read_bytes())['profiles'];assert len(before)==len(after)==28
 lines=['struct Source{int index;bool wrapped,alphaModulate;const char* oldVertex;const char* oldFragment;const char* newVertex;const char* newFragment;};static const Source sources[]={']
 for i,(b,a)in enumerate(zip(before,after)):
  parts=[];texts=[]
  for row in(b,a):
   for k in('candidate.vertex','candidate.fragment'):
    binding=row['stages'][k];p=W/binding['path'];raw=p.read_bytes();assert len(raw)==binding['bytes']and sha(raw)==binding['sha256'];pins[binding['path']]=binding['sha256'];t=raw.decode();assert ')RRPSKIN"'not in t;parts.append('R"RRPSKIN('+t+')RRPSKIN"');texts.append(t)
  lines.append('{'+','.join([str(i),str('rrpS_Wrap'in texts[1]).lower(),str('AlphaModulate'in texts[1]).lower(),*parts])+'},')
 lines.append('};');cases=[];N=f32(old.N);POS=f32(old.POS);lines.append('static const float vertices[]={'+','.join(format(float(v),'.10g')+'f'for v in np.concatenate((POS,np.tile(N,(3,1))),axis=1).ravel())+'};')
 lines.append('struct SkinCase{const char* name;float object[16],view[16],projection[16],bones[48],weights[4],direction[3],expectedOld[3],expectedNew[3];bool fallback,equivalent;};static const SkinCase cases[]={')
 for c in old.cases():
  obj3=f32(c['object']);bones3=[f32(m)for m in c['bones']];weights=f32(c['weights']);blend=sum((m*w for m,w in zip(bones3,weights)),np.zeros((3,3)));oldn=unit(np.linalg.solve(obj3.T,blend@N));combined=obj3/max(abs(obj3).ravel())@(blend/max(abs(blend).ravel()));combined/=max(abs(combined).ravel());det=np.linalg.det(combined);fallback=abs(det)<=1e-6;assert fallback==c.get('fallback',False);newn=oldn if fallback else unit(np.linalg.solve((obj3@blend).T,N));world=(obj3@blend@POS.T).T
  right=unit(world[1]-world[0]);face=unit(np.cross(world[1]-world[0],world[2]-world[0]));up=np.cross(face,right);view=np.eye(4);view[:3,:3]=np.vstack((right,up,face));projected=world@view[:3,:3].T;low=projected.min(0);high=projected.max(0);view[:3,3]=-(low+high)/2;projection=np.eye(4);projection[0,0]=1.6/(high[0]-low[0]);projection[1,1]=1.6/(high[1]-low[1]);projection[2,2]=.1;obj=np.eye(4);obj[:3,:3]=obj3
  bones=np.zeros((12,4),float)
  for i in range(4):bones[i*3:i*3+3,:3]=bones3[i]if i<len(bones3)else np.eye(3)
  weight=list(weights)+[0.]*(4-len(weights));direction=f32(newn);oldcos=max(0.,float(oldn@direction));newcos=max(0.,float(newn@direction));oldRGB=np.array([.8*.6,.7*.65,.6*.7])*oldcos*255;newRGB=np.array([.8*.6,.7*.65,.6*.7])*newcos*255
  cases.append({'name':c['name'],'scaledDeterminant':float(det),'fallback':bool(fallback),'oldCosine':oldcos,'newCosine':newcos,'worldTangentNormalNew':newn.tolist()})
  lines.append('{'+','.join([json.dumps(c['name']),*(arr(x)for x in(obj.flatten(order='F'),view.flatten(order='F'),projection.flatten(order='F'),bones.ravel(),weight,direction,oldRGB,newRGB)),str(bool(fallback)).lower(),str(c.get('equivalent',False)).lower()])+'},')
 lines.append('};');header=R/'skin_sources.h';assert not header.exists();header.write_bytes(('\n'.join(lines)+'\n').encode())
 prefixpath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';raw=prefixpath.read_bytes();prefix=raw.decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "skin_sources.h"').replace('static ','[[maybe_unused]] static ');body=R/'fixture_body.inc';out=R/'skin_fixture.cpp';assert not out.exists();out.write_bytes((prefix+body.read_text('utf8')).encode())
 for p in(Path(__file__).resolve(),header,body,out):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 result={'schema':'rrp246-exact-skin-Android-fixture-source-v1','sourceBinding':pins,'profiles':28,'cases':cases,'normalCXXV3':sha(normal.read_bytes()),'V3SkinShadersByteExactToQualifiedV2':True,'previousUtilitySource':{'path':prefixpath.relative_to(W).as_posix(),'sha256':sha(raw)},'actualGame':False,'scope':'Full exact C++-extracted current/proposed skin GLSL; constant-weight triangles, independent rounded CPU diffuse targets, white texture/zero EnvMap/fog controls. Combined EnvMap/secondary/fog separately qualified on host.'}
 p=R/'source-receipt.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'receiptSHA256':sha(p.read_bytes()),'sourceFiles':len(pins),'headerBytes':header.stat().st_size,'caseCount':len(cases)}))
if __name__=='__main__':main()
