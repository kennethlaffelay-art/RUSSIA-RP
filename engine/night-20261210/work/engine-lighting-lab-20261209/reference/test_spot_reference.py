"""CPU-only adversarial/property oracle; writes reference/ reports and cases."""
from dataclasses import asdict,replace
from pathlib import Path
import hashlib,json,math,random
import spot_reference as ref
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;W=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def near(a,b,t=2e-12):return abs(a-b)<=t*max(1.0,abs(a),abs(b))
def main():
 checks=[];fixtures=[];rng=random.Random(20261209)
 def ok(name,value):assert value,name;checks.append(name)
 def fixture(name,lights,p=(0.,0.,10.),n=(0.,0.,-1.),spot=1,active=1):
  rgb,slots=ref.radiance(lights,p,n,spot,active);fixtures.append({'name':name,'lights':[asdict(l)for l in lights],'point':p,'normal':n,'spotMask':spot,'activeMask':active,'wireW':ref.encode_tag(active,active),'expectedRadianceRGB':rgb,'slotDiagnostics':slots});return rgb,slots
 light=ref.Light((0.,0.,0.),(1.5,.9,.3),20.,(0.,0.,1.),.95,.8)
 point,_=fixture('point-axis', [light],spot=0);spot,_=fixture('spot-axis',[light]);ok('onaxis spot equals point exactly',spot==point)
 backward,_=fixture('spot-axis-away',[replace(light,axis=(0.,0.,-1.))]);ok('axis points away disables',backward==(0.,0.,0.))
 for name,mu,expected in [('outer-edge',.8,0.),('inner-edge',.95,1.),('cos-midpoint',.875,.5),('outside-cone',.7,0.),('inside-core',.99,1.)]:
  direction=(math.sqrt(1-mu*mu),0.,mu);value,_=ref.cone(light.axis,light.inner,light.outer,direction);ok(name,near(value,expected));fixture(name,[light],tuple(10*x for x in direction),tuple(-x for x in direction))
 for axis in[(0.,0.,0.),(0.,0.,1e-12),(0.,0.,1e12+1.)]:
  rgb,_=fixture('invalid-axis-'+repr(axis),[replace(light,axis=axis)]);ok('invalid-axis slotzero '+repr(axis),rgb==(0.,0.,0.))
 for axis in[(0.,0.,1.1e-12),(0.,0.,1e12)]:
  rgb,_=fixture('scaled-axis-'+repr(axis),[replace(light,axis=axis)]);ok('rescaled valid axis invariant '+repr(axis),all(near(a,b)for a,b in zip(rgb,spot)))
 for inner,outer in[(.8,.8),(.79,.8),(.80001,.8),(1.1,.8),(.9,-1.1)]:
  rgb,_=fixture('invalid-cone-'+repr((inner,outer)),[replace(light,inner=inner,outer=outer)]);ok('invalid finite cone slotzero '+repr((inner,outer)),rgb==(0.,0.,0.))
 for radius,p in[(1e-4,(0.,0.,5e-5)),(4096.0001,(0.,0.,10.)),(20.,(0.,0.,0.)),(20.,(0.,0.,1e-4)),(20.,(0.,0.,20.)),(20.,(0.,0.,21.))]:
  rgb,_=fixture('radial-guard-'+repr((radius,p)),[replace(light,radius=radius)],p);ok('radial guard zero '+repr((radius,p)),rgb==(0.,0.,0.))
 rgb,_=fixture('max-radius-large-coordinates',[replace(light,position=(10000.,-20000.,3000.),radius=4096.)],(10000.,-20000.,4000.));ok('large finite world radius yields positive',all(math.isfinite(x)and x>0 for x in rgb))
 # Narrow asymmetric LAB cones make the spatial witness identifiable. The
 # earlier broad .95/.8 pair placed both centroids near the cropped center;
 # that failed test was a fixture assumption, not a shader or math change.
 left=replace(light,position=(-.7,0.,0.),axis=(.05,0.,1.),inner=math.cos(math.radians(9)),outer=math.cos(math.radians(18)));right=replace(left,position=(.7,0.,0.),axis=(-.15,.03,1.),rgb=(.2,.8,1.2));mixed,_=fixture('point-plus-spot-distinct-roles',[left,right],spot=2,active=3)
 only_point,_=ref.radiance([left],(0.,0.,10.),(0.,0.,-1.),0,1);bad_right=replace(right,axis=(0.,0.,0.));still_point,_=fixture('invalid-second-spot-keeps-first-point',[left,bad_right],spot=2,active=3);ok('invalid spot disables only its source',still_point==only_point)
 for mask in(.5,8.,-1.,1.5):
  rgb,_=ref.radiance([light],(0.,0.,10.),(0.,0.,-1.),mask,1,strict_host=False);ok('defensive malformed mask allzero '+str(mask),rgb==(0.,0.,0.))
 ok('near-integer defensive band is explicitly not strict host',ref.defensive_mask(.0005)==0)
 try:ref.host_mask(.0005)
 except ValueError:ok('host rejects near-integer mask',True)
 else:raise AssertionError('Strict host mask accepted near-integer')
 for bad in(float('nan'),float('inf'),-float('inf')):
  for field in('radius','inner','outer','axis','position','rgb'):
   value=(bad,0.,0.)if field in('axis','position','rgb')else bad
   try:ref.radiance([replace(light,**{field:value})],(0.,0.,10.),(0.,0.,-1.),1,1)
   except ValueError:ok('host nonfinite rejection '+field+repr(bad),True)
   else:raise AssertionError('Nonfinite host value accepted')
 pair,pair_info=fixture('two-asymmetric-spot-headlights',[left,right],spot=3,active=3)
 separate=[ref.radiance([l],(0.,0.,10.),(0.,0.,-1.),1,1)[0]for l in(left,right)]
 ok('asymmetric headlights add perfragment independent lobes',all(near(pair[k],sum(v[k]for v in separate))for k in range(3)))
 centers=[]
 for l in(left,right):
  total=weighted=0.
  for yi in range(33):
   for xi in range(65):
    x=-6.+12.*xi/64;y=-3.+6.*yi/32;rgb,_=ref.radiance([l],(x,y,12.),(0.,0.,-1.),1,1);energy=sum(rgb);total+=energy;weighted+=x*energy
  centers.append(weighted/total)
 ok('asymmetric headlight spatial centroids differ',abs(centers[0]-centers[1])>.2)
 off,_=fixture('active-mask-zero',[left,right],spot=3,active=0);ok('all dynamic off exactly zero',off==(0.,0.,0.))
 # Three independent bounds: angular integral, random role/energy/rotation,
 # and a temporal Lipschitz bound derived from max smoothstep derivative1.5.
 integrals=[]
 for inner,outer in[(.95,.8),(.9999,.9997),(.2,-.8)]:
  count=1000;delta=inner-outer;weighted=0.
  for i in range(count+1):
   mu=outer+delta*i/count;direction=(math.sqrt(max(0.,1-mu*mu)),0.,mu);value,_=ref.cone((0.,0.,1.),inner,outer,direction);weighted+=(1 if i in(0,count)else 4 if i%2 else 2)*value
  integral=2*math.pi*((1-inner)+delta*weighted/(3*count));expected=2*math.pi*(1-(inner+outer)/2);ok('solid-angle cubic integral '+repr((inner,outer)),near(integral,expected,1e-10));integrals.append({'inner':inner,'outer':outer,'numerical':integral,'closedForm':expected})
 random_cases=12000;worst_rotation=0.
 def rotate(v):return(-v[1],v[0],v[2])
 for _ in range(random_cases):
  radius=rng.uniform(.01,4096);distance=rng.uniform(.0002,1.2*radius);mu=rng.uniform(-1,1);az=rng.uniform(-math.pi,math.pi);u=(math.sqrt(1-mu*mu)*math.cos(az),math.sqrt(1-mu*mu)*math.sin(az),mu);origin=tuple(rng.uniform(-10000,10000)for _ in range(3));p=tuple(a+distance*b for a,b in zip(origin,u));n=tuple(-x for x in u);inner=rng.uniform(-.9,1.);outer=rng.uniform(-1.,inner-1e-4);axis=tuple(rng.uniform(-1,1)for _ in range(3));color=tuple(rng.uniform(-.3,1.5)for _ in range(3));l=ref.Light(origin,color,radius,axis,inner,outer)
  rgb,_=ref.radiance([l],p,n,1,1);assert all(math.isfinite(x)and -1e-14<=x<=max(c,0)+1e-12 for x,c in zip(rgb,color));rot,_=ref.radiance([replace(l,position=rotate(origin),axis=rotate(axis))],rotate(p),rotate(n),1,1);error=max(abs(a-b)for a,b in zip(rgb,rot));worst_rotation=max(worst_rotation,error);assert error<2e-11
 ok('12000 random finite energy and rotation cases',True)
 temporal=[];p=(2.,0.,10.);n=tuple(-x/math.hypot(*p)for x in p);step=.002
 for i in range(101):
  angle=-.1+i*step;axis=(math.sin(angle),0.,math.cos(angle));rgb,info=ref.radiance([replace(light,axis=axis)],p,n,1,1);temporal.append(rgb)
 bound=1.5*step/(light.inner-light.outer);observed=max(abs(a[0]-b[0])for a,b in zip(temporal,temporal[1:]));ceiling=light.rgb[0]*(1-math.fsum(x*x for x in p)/light.radius**2)**2*bound;ok('CPU temporal Lipschitz bound',observed<=ceiling+1e-12)
 # Coverage and zero lighting must bypass new clamp and preserve alpha, even
 # for noncanonical overbright base values. This does not model old fog/blend.
 texture=(.8,.7,.6,.4);out=(1.2,-.1,.3,.5)
 baseline=tuple(a*b for a,b in zip(texture,out));ok('zero dynamic exact native result',ref.compose_clamped(texture,out,(.2,.3,.4),(0.,0.,0.))==baseline)
 for alpha in(0.,.2,1.):
  t=texture[:3]+(alpha,);color=ref.compose_clamped(t,out,(.2,.3,.4),mixed);ok('alpha preserved '+str(alpha),color[3]==t[3]*out[3])
 zeroalpha=ref.compose_clamped(texture,out[:3]+(0.,),(.2,.3,.4),mixed);ok('zero coverage adds no RGB in straight or premultiplied downstream blend',zeroalpha==tuple(a*b for a,b in zip(texture,out[:3]+(0.,))))
 quantized=ref.f32(10000.+1e-4)-ref.f32(10000.);ok('large-coordinate binary32 precision limitation recorded',quantized==0.)
 casefile=OUT/'oracle-cases.json';casefile.write_text(json.dumps({'schema':'rrp-spot-v4-independent-CPU-cases-v1','sourceDomain':'Finite LAB inputs; no native uniform IDs or hook','cases':fixtures},indent=2,allow_nan=False)+'\n','utf8')
 manifest=ROOT/'spot-prototype-v4-manifest.json';report={'schema':'rrp-spot-v4-independent-CPU-reference-stress-v1','status':'passed-CPU-only','checks':checks,'namedCheckCount':len(checks),'fixtureCases':len(fixtures),'randomPropertyCases':random_cases,'worstRotationRGBError':worst_rotation,'solidAngleIntegrals':integrals,'asymmetricHeadlightSpatialCentroidsX':centers,'temporalSequence':{'frames':len(temporal),'observedMaximumRedDelta':observed,'analyticLipschitzCeiling':ceiling},'binary32LargeCoordinateWitness':{'base':10000.,'idealDelta':1e-4,'roundedDelta':quantized},'sourceBinding':{'referenceSHA256':sha((OUT/'spot_reference.py').read_bytes()),'testSHA256':sha(Path(__file__).read_bytes()),'rootV4manifestSHA256':sha(manifest.read_bytes())},'artifactBinding':{'oracleCasesSHA256':sha(casefile.read_bytes())},'GPUExecuted':False,'actualGame':False,'physicalPhone':False,'nativeUniformTransport':False,'productionModified':False,'limits':['Independent double-math reference and optional input-rounding helper, not a bitexact GLSL/FMA/lowp/derivative/framebuffer simulator. GPU accuracy and temporal image stability require separate actual driver observations.','Numeric random cases and analytic integral/energy/temporal bounds validate this reference, not an installed renderer or native point/spot selection.','Only the native-clamp color curve composition helper is supplied; existing other native curves, alpha modulation, fog, textures and framebuffer state remain the separate shader/GPU oracle scope.']}
 target=OUT/'reference-stress-report.json';target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n','utf8');print(json.dumps({'status':report['status'],'checks':len(checks),'cases':len(fixtures),'random':random_cases,'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
