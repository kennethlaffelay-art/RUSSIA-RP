"""Independent numeric cross-check of frozen queued-light observations, no VM rerun."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}

def oracle(lights,sun,quality):
 # These extension cases are indoor kind0 points, all inside radius and <=3.
 # Derive energy and direction directly here, without reading VM EmuLight data.
 values=[{'rgb':[1.5*.4,1.5*.3,1.5*.2],'direction':[0.,0.,-1.]}]if sun else[]
 for position,rgb in lights:
  distance=math.sqrt(sum(v*v for v in position));radius=20.
  assert 0<distance<radius
  power=(1-distance/radius)**2
  values.append({'rgb':[1.5*power*v for v in rgb],'direction':[v/distance for v in position]})
 selected=values[:3 if quality else 2];expected={}
 for n,light in enumerate(selected):
  index=(1,4,6)[n];expected[index]=light['rgb'];expected[index+1]=light['direction']
  if n==0:expected[3]=[-.2*v for v in light['direction']]
 return expected

def main():
 proof=OUT/'uniform-queue-proof.json'
 assert sha(proof)=='e8624462c250d3c370a747e617f050b19a07c1b230e86e48ee60764efa171353'
 data=json.loads(proof.read_text('utf8'));assert data['status']=='passed' and data['caseCount']==7
 lights=[((3,4,0),(.2,.1,.08)),((-4,0,3),(.4,.25,.1)),((0,3,4),(.9,.6,.3))]
 stages=[(lights,True,3),(lights,True,3),([((6,8,0),(.2,.1,.08)),*lights[1:]],True,3),
  ([],True,3),(lights,False,3),(lights,True,0),([],False,3)]
 checks=[];driver={};components=0
 for row,(sources,sun,quality)in zip(data['cases'],stages):
  expected=oracle(sources,sun,quality)
  stored={int(k):v for k,v in row['selectedUniformOracle'].items()}
  assert set(stored)==set(expected)
  for index,vector in expected.items():
   assert all(abs(a-b)<=max(6e-6,abs(b)*6e-6)for a,b in zip(stored[index],vector)),(row['name'],index,stored[index],vector)
   components+=len(vector)
  for event in row['nativeGLBoundaryEvents']:
   if event['API']=='glUniform3fv' and 1000<event['args'][0]<=1007:
    driver[event['args'][0]-1000]=event['values']
  for index,vector in expected.items():
   assert all(abs(a-b)<=max(6e-6,abs(b)*6e-6)for a,b in zip(driver[index],vector)),(row['name'],'recorded native consumer',index)
  checks.append({'name':row['name'],'independentEnergyAndXYZDirectionMatch':True,'recordedNativeConsumerMatch':True,'selectedUniformIds':sorted(expected)})
 target=OUT/'uniform-oracle-review.json';assert not target.exists()
 report={'schema':'rrp-native-uniform-independent-energy-oracle-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Separate read-only mathematical cross-check of frozen7stage native RQ uniform observations using input positions/radius/RGB, not VM-produced expected arrays.',
  'sourceBinding':{Path(__file__).resolve().relative_to(W).as_posix():sha(Path(__file__)),(OUT/'probe_uniform_queue.py').relative_to(W).as_posix():sha(OUT/'probe_uniform_queue.py')},
  'artifactBinding':{'nativeQueueProof':bind(proof)},'checks':checks,'scalarComponentsChecked':components,
  'passed':True,'VMRerun':False,'actualGLDriver':False,
  'limits':['Single seeded sun-first list ordering and identity-root transforms only; actual world ordering is not established.',
   'Removed or quality-truncated values can remain cached; only selected active uniforms are compared and current native flags bound their intended use.',
   'Synthetic compiled-program metadata, named OS/libc/GL-recording stubs and noAssignShader/liveGame limits of the original queue proof remain.']}
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'scalarComponentsChecked':components}))
if __name__=='__main__':main()
