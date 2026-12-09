"""Relate observed Android normalization intermediates to saved failed pixels."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,math,re,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
s=importlib.util.spec_from_file_location('rrp_bias_math',R/'verify_host.py');host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 diag=R/'precision-diagnostics/android/result-8353d087/report.json';d=json.loads(diag.read_bytes());assert d['executionPassed']and d['drawCount']==27;old=W/'work/engine-sky-lab-20261209/android/diagnostic-v2/result-9db182c3/report.json';f=json.loads(old.read_bytes());assert f['passed']is False and f['actualGLVersion']==d['actualGLVersion']and f['renderer']==d['renderer'];source=W/'work/engine-sky-lab-20261209/android/source-receipt.json';cases={c['name']:c for c in json.loads(source.read_bytes())['skyCases']};observed={}
 for row in d['observations']:
  if row['normalization']!='rsqrt':continue
  for sample in row['centerSamples']:observed[row['case'],tuple(sample['xy']),row['mode']]=sample['decoded']
 rows=[]
 for text in f['failures']:
  m=re.fullmatch(r'sky\|([^|]+)\|variant=1\|xy=(\d+),(\d+)\|channel=(\d+)\|actual=(\d+)\|expected=([0-9.]+)',text)
  assert m,text;name,x,y,ch,actual,ideal=m.groups();x,y,ch,actual=int(x),int(y),int(ch),int(actual)
  if(name,(x,y),0)not in observed:continue
  c=cases[name];ray=host.rays()[y,x];rscale=math.sqrt(observed[name,(x,y),0]);sscale=math.sqrt(observed[name,(x,y),1]);mu=observed[name,(x,y),2];e=float(host.clamp(ray[2]*rscale));top=host.f32(c['top']);bottom=host.f32(c['bottom']);base=bottom+(top-bottom)*e;strength,overcast=map(float,host.clamp(host.f32(c['atmosphere'][:2])));color=base+(bottom+(top-bottom)*e*(2-e)-base)*strength*.65;sun=host.unit(host.f32(c['sun'][:3]))*sscale;day=host.smooth(-.025,.08,sun[2]);tr=1-overcast*.92;glow=(.12*max(mu,0.)**16+.025*.25*(1+mu*mu)*(1-e)**2)*day*tr*strength;color+=host.f32(c['corona'])*glow;outer,inner=c['core'][3],c['sun'][3]
  if outer>=-1 and inner<=1 and inner-outer>=1.e-5:
   disk=float(host.clamp(host.smooth(outer,inner,mu)*day*tr*strength));color+=(host.f32(c['core'][:3])-color)*disk
  predicted=float(host.clamp(color[ch])*255);rows.append({'case':name,'xy':[x,y],'channel':ch,'savedActualByte':actual,'idealOracleByte':float(ideal),'predictionUsingObservedIntermediatesByte':predicted,'predictionErrorByte':abs(predicted-actual),'observedRayNormSquared':rscale*rscale,'observedSunNormSquared':sscale*sscale,'observedDot':mu})
 assert len(rows)>=20;worst=max(row['predictionErrorByte']for row in rows)
 report={'schema':'rrp-observed-Android-normalization-bias-explanation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':{p.relative_to(W).as_posix():sha(p.read_bytes())for p in(diag,old,source,R/'verify_host.py',Path(__file__))},'explainedFailedChannels':len(rows),'worstPredictionErrorByte':worst,'rows':rows,'actualGame':False,'newGPUExecuted':False,'scope':'Saved V2 failure channels from previous5580 run reconstructed with separately measured5610 rsqrt ray/sun norm and dot intermediates. Stated GLversion/renderer match; these are separate processes/AVDs. Finite numeric explanation only, not a normative driver compliance claim.','limits':['RGB24 packed measurements and double reconstruction include rounding error.','Only the saved enabled-day and axis-scale channel subset is modeled; overcast/partial-strength failed channels are not required here.','The earlier detailed failed pixels and current intermediate captures came from different AVD processes; current5610 V2 recheck independently reproduces the same19.8676 worst error.','V3 full Android image-pass and host-oracle results remain independent observations, not generated from this explanation.']}
 p=R/'android-bias-explanation.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'channels':len(rows),'worstPredictionErrorByte':worst,'sha256':sha(p.read_bytes())}))
if __name__=='__main__':main()
