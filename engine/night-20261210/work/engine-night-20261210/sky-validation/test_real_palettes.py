"""All authored sky/sun palette rows on the explicit V3 host sky pass."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
import numpy as np
R=Path(__file__).resolve().parent;W=R.parents[2]
s=importlib.util.spec_from_file_location('rrp_real_palette_gpu',R/'verify_host.py');host=importlib.util.module_from_spec(s);s.loader.exec_module(host)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'real-palettes';out.mkdir(exist_ok=False);proof=R/'timecycle-contract/actual-file-native-parser-proof.json';assert sha(proof.read_bytes())=='e12019ce344a2d1c7dc85fcf300838bc4ae4d93285406e5ee6cc24a7d3c22486';native=json.loads(proof.read_bytes());palette=R/'timecycle-contract/actual-palettes.json';m=json.loads(palette.read_bytes());assert sha(palette.read_bytes())==native['artifactBinding']['palette']['sha256']and len(m['rows'])==184;manifest=W/'work/engine-night-20261210/sky/sky-cloud-shader-manifest-v3.json';assert sha(manifest.read_bytes())=='665d6f15e69d9da0c49fd977eff4fe2d5b7e2ad2776a9d4edc534e81555df9f0';sm=json.loads(manifest.read_bytes());pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in(proof,palette,manifest,R/'verify_host.py',Path(__file__))};text={}
 for key in('sky.vertex.glsl','sky-baseline.fragment.glsl','sky-atmosphere-v3.fragment.glsl'):
  b=sm['shaders'][key];p=W/b['path'];data=p.read_bytes();assert sha(data)==b['sha256']and len(data)==b['bytes'];pins[b['path']]=b['sha256'];text[key]=data
 centre=host.rays()[32,32];variants=[('palette-control',[0,0,0,0],centre),('controlled-sun-above',[1,0,0,0],centre),('controlled-overcast',[1,1,0,0],centre),('controlled-sun-below',[1,0,0,0],[.1,1.,-.4]),('underwater-gate',[1,0,1,0],centre)];r=host.Renderer();failures=[];rows=[];comparisons=0;worst=0.;offExact=0;draws=0
 try:
  programs=[r.program(text['sky.vertex.glsl'],text[n])for n in('sky-baseline.fragment.glsl','sky-atmosphere-v3.fragment.glsl')]
  for index,row in enumerate(m['rows']):
   samples=[]
   for name,atmosphere,sun in variants:
    c={'name':name,'top':(np.array(row['skyTopRGB'])/255).tolist(),'bottom':(np.array(row['skyBottomRGB'])/255).tolist(),'core':[*((np.array(row['sunCoreRGB'])/255).tolist()),.998],'corona':(np.array(row['sunCoronaRGB'])/255).tolist(),'sun':[*sun,.9998],'atmosphere':atmosphere};actual=[host.draw_sky(r,p,c)for p in programs];draws+=2;errors=[]
    for which in range(2):
     expected=host.oracle_sky(c,which==1);delta=np.abs(actual[which].astype(float)-expected);error=float(delta.max());worst=max(worst,error);comparisons+=delta.size;errors.append(error);assert np.all(actual[which][:,:,3]==255)
     if error>2.5:failures.append({'weatherIndex':row['weatherIndex'],'timeIndex':row['timeIndex'],'scenario':name,'variant':which,'maxChannelErrorByte':error})
    disabled=atmosphere[0]==0 or atmosphere[2]>0
    if disabled:assert np.array_equal(*actual);offExact+=1
    samples.append({'scenario':name,'maxByte':errors,'disabledOwnBaselineRGBAByteExact':disabled})
   rows.append({'weatherIndex':row['weatherIndex'],'weatherLabel':row['weatherLabel'],'timeIndex':row['timeIndex'],'timeLabel':row['timeLabel'],'scenarios':samples})
   if(index+1)%46==0:print(json.dumps({'paletteRowsVerified':index+1,'total':184}),flush=True)
  report={'schema':'rrp-all-authored-timecycle-palette-V3-host-GPU-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':not failures,'actualGLVersion':r.c.version,'renderer':r.c.renderer,'vendor':r.c.vendor,'sourceBinding':pins,'paletteRows':184,'weatherGroups':23,'timeLabelsPerGroup':8,'scenariosPerPalette':len(variants),'drawCount':draws,'scalarComparisons':comparisons,'maxChannelErrorByte':worst,'acceptanceToleranceByte':2.5,'disabledOwnBaselineRGBAByteExactChecks':offExact,'rows':rows,'actualGame':False,'nativeCurrentTimeWeather':False,'nativeGameSkyComparison':False,'AndroidExecuted':False,'physicalPhone':False,'ownedContextClosed':True,'failures':failures,'limits':['All184exact authored RGB palette rows are sourced through separate bounded native table-store/constructor proof, not current in-game weather/time selection.','Sun direction, disk angular controls, overcast and underwater gates are explicit independent LAB scenarios, not native per-frame data or reconstructed sky geometry.','The comparison baseline is our linear palette gradient, never native horizon bands or sky sprites.','Current host ANGLE path only; no physical ARM graphics, live program ownership, current snapshot transport or actual Game image is tested.']}
 finally:r.close()
 assert all(sha((W/n).read_bytes())==h for n,h in pins.items());p=out/'host-gpu-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'paletteRows':184,'drawCount':draws,'comparisons':comparisons,'worstByte':worst,'disabledExact':offExact,'sha256':sha(p.read_bytes())}))
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
