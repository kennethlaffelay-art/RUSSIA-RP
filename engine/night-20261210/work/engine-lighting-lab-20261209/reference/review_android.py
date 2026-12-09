"""Read-only receipt/source review and finite independent CPU recomputation.

Never executes the Android ELF, GL, ADB, Game or a native producer.
"""
from pathlib import Path
import hashlib,json,math,re
import spot_reference as ref
import compare_rgba8 as image
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 checks=[]
 def ok(name,value):assert value,name;checks.append(name)
 run=L/'android/result-76bcfad3';receipt=run/'execution-receipt.json';r=json.loads(receipt.read_bytes());g=json.loads((run/'report.json').read_bytes());build=L/'android/build-report.json';b=json.loads(build.read_bytes())
 for key,file in [('buildReceiptSHA256',build),('rawStdoutSHA256',run/'stdout.txt'),('rawStderrSHA256',run/'stderr.txt'),('reportSHA256',run/'report.json'),('sourceSHA256',L/'android/run_fixture.py')]:ok('receipt '+key,r[key]==sha(file))
 ok('fixture actual ELF pin',r['fixtureSHA256']==b['artifact']['sha256']==sha(W/b['artifact']['path']))
 for name,pin in b['sourceBinding'].items():ok('source '+name,sha(W/name)==pin)
 for name,pin in r['publishedRuntimeAndQualificationPinsUnchanged'].items():ok('unchanged published '+name,sha(W/name)==pin)
 ok('reported actual standalone driver',r['passed'] and r['exitCode']==0 and g['passed'] and g['checks']==r['checks']==9189 and 'SwiftShader' in g['renderer'])
 ok('report checked 414 draws/8280 channels',g['sourceProfiles']==12 and g['drawProfiles']==6 and g['drawCalls']==414 and g['analyticChannelComparisons']==8280 and g['maxChannelErrorByte']<=3)
 ok('exact native-off/point baselines',g['disabledExactChecks']==84 and g['pointV3ExactChecks']==12)
 ok('honest no main client/Game/phone',not r['AndroidPackageInstalled'] and not r['ActivityStarted'] and not r['actualGame'] and not r['nativeProducer'] and not r['physicalGPU'] and r['mainCodeAndPIDPreserved'] and r['ownedContextClosed'])
 body=(L/'android/fixture_body.inc').read_text('utf8')
 tokens=re.findall(r'\{"([^"]+)",([^{}]+?)\}',body.split('static constexpr Case cases[]={',1)[1].split('};',1)[0])
 def num(s):
  s=s.strip().replace('f','')
  if '/'in s:
   a,z=s.split('/');return ref.f32(float(a)/float(z))
  return ref.f32(float(s))
 cases=[]
 for name,tail in tokens:
  a=[s.strip()for s in tail.split(',')];assert len(a)==8
  cases.append((name,*map(num,a[:6]),a[6]=='true',a[7]=='true'))
 ok('all 23 source cases parsed without execution',len(cases)==23)
 points=[(-.4,0,.45),(.4,.1,.7),(-.3,.25,.9)];colors=[(1.1,.7,.4),(.25,.7,.9),(.8,.3,.15)];radii=[.85,1.3,1.5];samples=[(24,24),(32,24),(39,24),(28,32),(34,37)]
 # An independent direct transcription of the reviewed C++ algebra is
 # compared with the pre-existing Python vector oracle. No pixel readback is
 # synthesized or substituted for the parent's actual execution report.
 maximum=0.;comparisons=0;disabled=0
 for name,tag,mask,inner,outer,scale,yaw,zero_rgb,zero_alpha in cases:
  code=round(-128*tag);packed=code-1;valid=packed//8;active=packed%8
  if tag>=0 or not 1<=code<=64 or abs(-128*tag-code)>=.001 or active&~valid:active=0
  for x,y in samples:
   px=2*(x+.5)/64-1;py=2*(y+.5)/64-1;p=(px,py,0.);lights=[];direct=[0.,0.,0.]
   for i in range(3):
    axis=tuple(((-points[i][0]+yaw)if k==0 else -points[i][k])*scale for k in range(3))
    lights.append(ref.Light(points[i],(0.,0.,0.)if zero_rgb else colors[i],radii[i],axis,inner,outer))
    if not active&(1<<i) or zero_rgb:continue
    delta=tuple(p[k]-points[i][k]for k in range(3));d2=sum(v*v for v in delta);r2=radii[i]**2
    if not 1e-8<d2<r2:continue
    weight=0.;rounded=math.floor(mask+.5)
    if 0<=rounded<=7 and abs(mask-rounded)<.001:
     weight=1.
     if int(rounded)&(1<<i):
      weight=0.;axis_max=max(map(abs,axis))
      if axis_max>1e-12 and axis_max<=1e12 and outer>=-1 and inner<=1 and inner-outer>=1e-4:
       aa=tuple(v/axis_max for v in axis);nn=math.sqrt(sum(v*v for v in aa));mu=sum(a*d for a,d in zip(aa,delta))/(nn*math.sqrt(d2));t=max(0.,min(1.,(mu-outer)/(inner-outer)));weight=t*t*(3-2*t)
    amount=points[i][2]/math.sqrt(d2)*(1-d2/r2)**2*weight
    for k in range(3):direct[k]+=amount*colors[i][k]
   actual,_=ref.radiance(lights,p,(0.,0.,1.),mask,active,strict_host=False)
   error=max(abs(a-z)for a,z in zip(actual,direct));maximum=max(maximum,error);assert error<2e-14,(name,x,y,actual,direct);comparisons+=3
   if actual==(0.,0.,0.):disabled+=1
 ok('23case x5sample independent cone/radial recomputation',comparisons==345 and maximum<2e-14)
 a=bytes([10,20,30,40,50,60,70,80]);ok('raw compare exact',image.compare(a,a,2,1)['passed'])
 z=bytearray(a);z[0]+=2;ok('raw compare RGB tolerance',image.compare(a,z,2,1,2)['passed']);ok('raw compare RGB failure',not image.compare(a,z,2,1,1)['passed']);z[3]+=1;ok('raw compare alpha gate',not image.compare(a,z,2,1,2)['passed']);ok('raw compare explicit alpha relaxation',image.compare(a,z,2,1,2,False)['passed'])
 for wh in[(0,1),(-1,-1),(513,513),(True,1)]:
  try:image.compare(b'',b'',*wh)
  except ValueError:ok('bounded image dimensions '+repr(wh),True)
  else:raise AssertionError(wh)
 out={'schema':'rrp-spot-v4-Android-independent-readonly-review-v1','status':'passed-readonly-source-receipt-and-CPU-recomputation','checks':len(checks),'sourceBinding':{str(p.relative_to(W)).replace('\\','/'):sha(p)for p in[Path(__file__),R/'spot_reference.py',R/'compare_rgba8.py',R/'reference-stress-report.json',L/'android/fixture_body.inc',L/'android/source-receipt.json',build,receipt,run/'report.json',L/'spot-prototype-v4-manifest.json']},'finiteCPUComparisons':comparisons,'maximumDoubleOracleRGBDifference':maximum,'zeroContributionSamples':disabled,'observedParentExecution':{'driver':g['renderer'],'checks':g['checks'],'draws':g['drawCalls'],'maximumByteError':g['maxChannelErrorByte'],'rerunByReviewer':False},'findings':[],'actualGame':False,'nativeUniformTransport':False,'GLExecutedByReviewer':False,'AndroidExecutedByReviewer':False,'productionModified':False,'limits':['Source/receipt pin review and 345 finite independent CPU channel comparisons; Android/GL execution was performed by parent, not rerun by reviewer.','The recomputation validates cone/radial contribution algebra on fixture sample coordinates; it is not a second whole-image readback, bit-exact GPU arithmetic proof, arbitrary-input proof or native producer/lifetime/queue/installed-client proof.','Actual draw coverage is q0/q3 of three families; q1/q2 are compile/metadata checked. Reported pixel tolerances are limited to the explicit triangle/texture/alpha/fog fixtures and SwiftShader GLES2.','Four spotlight vec4 uniforms are LAB-only; no new native fixed uniform IDs or production hooks were introduced. Near-integer mask band and strict host contract differ explicitly.']}
 target=R/'android-independent-readonly-review.json';target.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n','utf8');print(json.dumps({'checks':len(checks),'cpuComparisons':comparisons,'maxDifference':maximum,'sha256':sha(target)}))
if __name__=='__main__':main()
