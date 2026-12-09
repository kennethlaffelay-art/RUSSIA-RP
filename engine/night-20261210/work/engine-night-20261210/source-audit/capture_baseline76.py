"""Actual current and scopedV3 pure-C++76 outputs; regenerate only reviewedSHA."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 helper=W/'work/engine-graphics-20261209/lighting/car-next/pure_vm.py';sp=importlib.util.spec_from_file_location('rrp_baseline76_vm',helper);vm=importlib.util.module_from_spec(sp);sp.loader.exec_module(vm)
 header=P/'lighting/secondary-next/secondary_profiles.h';original=header.read_bytes();assert sha(original)=='32fc599fcf470ac9df9bf9fb1304c25f755e8e33446479677087bfe343259aea';pattern=r' \{"([0-9a-f]{64})","([0-9a-f]{64})",(true|false),(true|false),(\d+),(\d+)\},';known=re.findall(pattern,original.decode());assert len(known)==76
 allrows={}
 for variant in('current76','candidate-v3'):
  vm.OUT=R/variant;runner=vm.VM();assert runner.call('CrossCount')==76;dest=R/(variant+'-extracted');dest.mkdir(exist_ok=False);rows=[]
  for index in range(76):
   name=runner.cstring(runner.call('CrossName',index)).decode();assert runner.call('CrossSelect',index)==3;stages={}
   for stage,label in enumerate(('native.vertex','native.fragment','baseline.vertex','baseline.fragment')):
    raw=runner.cstring(runner.call('CrossSource',index,stage));assert 100<len(raw)<65536;p=dest/(str(index)+'-'+label+'.glsl');p.write_bytes(raw);stages[label]={'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
   fs=(W/stages['baseline.fragment']['path']).read_bytes();rows.append({'index':index,'name':name,'skinned':index>=20,'alphaModulated':b'AlphaModulate'in fs,'lights':3 if b'uniform highp vec3 DirLight3Direction;'in fs else 2,'varyings':runner.call('CrossVaryings'),'stages':stages})
  allrows[variant]=rows;print(json.dumps({'variant':variant,'profiles':len(rows),'heap':runner.heap-0x2000000}),flush=True)
 staticExact=fragmentExact=0;mapping={}
 for before,after,old in zip(allrows['current76'],allrows['candidate-v3'],known):
  assert before['stages']['baseline.vertex']['sha256']==old[0]and before['stages']['baseline.fragment']['sha256']==old[1]
  assert (before['skinned'],before['alphaModulated'],before['lights'],before['varyings'])==(old[2]=='true',old[3]=='true',int(old[4]),int(old[5]))
  assert {k:after[k]for k in('name','skinned','alphaModulated','lights','varyings')}=={k:before[k]for k in('name','skinned','alphaModulated','lights','varyings')}
  for label in('native.vertex','native.fragment','baseline.fragment'):assert before['stages'][label]['sha256']==after['stages'][label]['sha256']
  fragmentExact+=1
  if not before['skinned']:assert before['stages']['baseline.vertex']['sha256']==after['stages']['baseline.vertex']['sha256'];staticExact+=1
  else:
   a=before['stages']['baseline.vertex']['sha256'];b=after['stages']['baseline.vertex']['sha256'];assert a!=b
   if a in mapping:assert mapping[a]==b
   mapping[a]=b
 updated=original.decode()
 for a,b in mapping.items():assert a in updated;updated=updated.replace(a,b)
 result=updated.encode();out=R/'candidate-v3/secondary_profiles.h';assert not out.exists();out.write_bytes(result);new=re.findall(pattern,updated);assert len(new)==76
 for old,changed in zip(known,new):assert old[1:]==changed[1:]
 report={'schema':'rrp-scopedV3-actual76-secondary-fingerprint-regeneration-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'currentProfiles':allrows['current76'],'candidateProfiles':allrows['candidate-v3'],'currentHeader':{'path':header.relative_to(W).as_posix(),'sha256':sha(original)},'candidateHeader':{'path':out.relative_to(W).as_posix(),'sha256':sha(result),'bytes':len(result)},'staticVertexByteExactCount':staticExact,'allFragmentByteExactCount':fragmentExact,'skinnedVertexChangedCount':56,'all76NativeAndMetadataUnchanged':True,'uniqueVertexFingerprintChanges':len(mapping),'inputBuildReports':{v:sha((R/v/'probe-build-report.json').read_bytes())for v in('current76','candidate-v3')},'extractorSHA256':sha(Path(__file__).read_bytes()),'VMSourceSHA256':sha(helper.read_bytes()),'newUniforms':0,'newAttributes':0,'newVaryings':0,'runtimeChanged':False,'GLExecuted':False,'limits':['Actual pureC++multi/skinned-multi transforms plus normal adapter before overlay, in finite64MiBARM64VM withcontrolledlibcstubs.','Header replaces only vertexSHAfields for56knownskinnedpairs; all20static rows and76fragmentSHAs/metadata remainexact.','Full integrated GLwrapper rollback/secondary lobes/device performance are separate checks.']};p=R/'baseline76-regeneration.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'headerSHA256':sha(result),'reportSHA256':sha(p.read_bytes()),'staticExact':staticExact,'fragmentExact':fragmentExact,'changedSkinned':56,'uniqueVertexSHAchanges':len(mapping)}))
if __name__=='__main__':main()
