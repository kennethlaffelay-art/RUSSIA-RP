"""Actual compiled transform checks + exact shader extraction, no GL execution."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sys
sys.dont_write_bytecode=True
from pure_vm import VM,LOADER
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];CAPTURE=ROOT/'research/car-feasibility'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 matrix=json.loads((OUT/'profiles.json').read_text());full=json.loads((CAPTURE/'final-capture-proof.json').read_text());vm=VM();assert vm.call('CarProbeCount')==24
 sources={}
 for r in full['profiles']:
  sources[(int(r['flags'],16),r['controlledGameQuality'])]=tuple((CAPTURE/r['stages'][s]['file']).read_text('ascii')for s in('vertex','fragment'))
 checks=[];outputs=[]
 def check(ok,name):
  assert ok,name;checks.append(name)
 extracted=OUT/'extracted';extracted.mkdir(exist_ok=True)
 for row in matrix['exactRows']:
  i=row['profile'];v,f=sources[(int(row['flags'],16),row['quality'])];r=vm.known(i);req=4+int('Out_FogAmt'in v)
  check(r['ready']and r['normalApplied']and r['varyings']==req,f'{i}: matched+normal+budget')
  check('Out_Spec'not in r['vertex']+r['fragment']and 'Out_Refl'not in r['vertex']+r['fragment'],f'{i}: replaced legacy varying channels')
  check(r['fragment'].count('fcolor.xyz+=rrpL_Spec;')==1,f'{i}: one primary specular term')
  check(r['fragment'].count('EnvMapCoefficient*2.0')==1,f'{i}: original spec coefficient')
  check(('rrCoat'in f)==('rrCoat'in r['fragment']),f'{i}: native coat family preserved')
  if 'rrCoat'in f:
   start=f.index('vec3 rrCoat(');end=f.index('\n',start)
   check(f[start:end]in r['fragment'],f'{i}: rrCoat body byte exact')
   check(r['fragment'].index('rrCoat(fcolor.rgb')<r['fragment'].index('fcolor.xyz+=rrpL_Spec;'),f'{i}: coat precedes native primary specular')
  if 'rrDiffuse'in f:
   start=f.index('vec4 rrDiffuse(');end=f.index('\n',start)
   check(f[start:end]in r['fragment'],f'{i}: rrDiffuse body byte exact')
  if 'Out_FogAmt'in f:
   check(r['fragment'].index('fcolor.xyz+=rrpL_Spec;')<r['fragment'].index('fcolor.rgb=mix(fcolor.rgb,FogColor'),f'{i}: fog remains after specular')
  low=vm.known(i,req-1);check(not low['ready']and low['unchangedOnReject']and low['reason']=='varying-budget',f'{i}: reject insufficient budget without output mutation')
  exact=vm.known(i,req);check(exact['ready'],f'{i}: exact varying budget accepted')
  raw=vm.known(i,8,False);check(raw['ready']and not raw['normalApplied']and 'rrpN_'not in raw['vertex'],f'{i}: standalone normal adapter opt-out')
  stages={}
  for kind,result in(('raw',raw),('normal',r)):
   for stage in('vertex','fragment'):
    b=result[stage].encode('ascii');name=f'profile-{i:02d}-{kind}.{stage}.glsl';(extracted/name).write_bytes(b);stages[kind+'.'+stage]={'file':'extracted/'+name,'sha256':sha(b),'bytes':len(b)}
  outputs.append({'profile':i,'flags':row['flags'],'quality':row['quality'],'requiredVectors':req,'stages':stages})
  for label,a,b in(('ambient coefficient',v.replace('*.94','*.93',1),f),('primary exponent',v.replace('10.0','11.0',1),f),('diffuse sampler bias',v,f.replace('-.18','-.17',1))):
   assert(a,b)!=(v,f);bad=vm.source(a,b);check(not bad['ready']and bad['unchangedOnReject'],f'{i}: rejects altered {label}')
  bad=vm.source(v+'\0',f);check(not bad['ready']and bad['unchangedOnReject'],f'{i}: rejects embedded NUL')
 for (flags,q),(v,f)in sources.items():
  if (flags,q)in{(int(r['flags'],16),r['quality'])for r in matrix['exactRows']}:continue
  r=vm.source(v,f);check(not r['ready']and r['unchangedOnReject'],f'unknown {flags:x}/{q}: strict fallback')
 v,f=next(iter(sources.values()))
 for label,a,b in(('oversized vertex',b' '*65537,f.encode()),('oversized fragment',v.encode(),b' '*65537),('empty vertex',b'',f.encode()),('empty fragment',v.encode(),b'')):
  r=vm.source(a,b);check(not r['ready']and r['unchangedOnReject'],label)
 receipt=json.loads((OUT/'probe-build-report.json').read_text());pins={p.name:sha(p.read_bytes())for p in(OUT/'test_transform.py',OUT/'pure_vm.py',OUT/'profiles.json',OUT/'probe-build-report.json',OUT/'car-probe.so',LOADER)}
 result={'schema':'rrp-car-OutRefl-actual-Cpp-transform-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':True,'checks':len(checks),'checkNames':checks,'sourceBuildReceiptSHA256':sha((OUT/'probe-build-report.json').read_bytes()),'probeSHA256':receipt['probeSHA256'],'inputPins':pins,'profiles':outputs,'boundedVMMapBytes':0x4000000,'allocatorHighWaterBytes':vm.heap-0x2000000,'allocatorCalls':vm.allocations,'importCalls':vm.importCalls,'libcStubs':'Bounded allocation/free, ASCII classification, byte memory/string operations; fortify size enforced. Single-thread static-init mutex success and gettid=1 only. atexit suppressed.','actualGLExecuted':False,'nativeOSLoaded':False,'GameFrame':False,'integrationInstalled':False}
 (OUT/'transform-verification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k in('passed','checks','allocatorHighWaterBytes','probeSHA256')}))
if __name__=='__main__':main()
