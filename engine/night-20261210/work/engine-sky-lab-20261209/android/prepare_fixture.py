"""Embed exact shader bytes, authored pixels and independent double samples."""
from pathlib import Path
import hashlib,json,math,struct
import numpy as np
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def clamp(x):return max(0.,min(1.,x))
def smooth(a,b,x):t=clamp((x-a)/(b-a));return t*t*(3-2*t)
def norm(v):s=max(map(abs,v));v=[x/s for x in v];n=math.sqrt(sum(x*x for x in v));return [x/n for x in v]
def pixel_sky(c,x,y,enhanced):
 ray=norm([1.4*(2*(x+.5)/64-1),1.,.8*(2*(y+.5)/64-1)+.25]);e=clamp(ray[2]);base=[b+(t-b)*e for t,b in zip(c['top'],c['bottom'])]
 if not enhanced or c['atmosphere'][0]<=0 or c['atmosphere'][2]>0:return [*base,1.]
 strength,overcast=map(clamp,c['atmosphere'][:2]);eased=e*(2-e);color=[a+(b+(t-b)*eased-a)*strength*.65 for a,b,t in zip(base,c['bottom'],c['top'])]
 s=max(map(abs,c['sun'][:3]))
 if 1.e-12<s<=1.e12:
  sun=norm(c['sun'][:3]);day=smooth(-.025,.08,sun[2]);tr=1-overcast*.92;mu=max(-1.,min(1.,sum(a*b for a,b in zip(ray,sun))));glow=(.12*max(mu,0.)**16+.025*.25*(1+mu*mu)*(1-e)**2)*day*tr*strength
  color=[a+b*glow for a,b in zip(color,c['corona'])]
  outer,inner=c['core'][3],c['sun'][3]
  if outer>=-1 and inner<=1 and inner-outer>=1.e-5:
   disk=clamp(smooth(outer,inner,mu)*day*tr*strength);color=[a+(b-a)*disk for a,b in zip(color,c['core'][:3])]
 return [*(clamp(x)for x in color),1.]
def sample_cloud(c,rgba,x,y,premult):
 uv=[((x+.5)/64)*c['scale'][0]+c['bias'][0],((y+.5)/64)*c['scale'][1]+c['bias'][1]];px,py=[a*64-.5 for a in uv];ix,iy=math.floor(px),math.floor(py);fx,fy=px-ix,py-iy;acc=np.zeros(4,float)
 for dx,dy,w in((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
  p=rgba[max(0,min(63,iy+dy)),max(0,min(63,ix+dx))].astype(float)/255
  if premult:p[:3]*=p[3]
  acc+=p*w
 if not premult:acc[:3]*=acc[3]
 acc[:3]*=np.array(c['tint'][:3])*c['tint'][3];acc[3]*=c['tint'][3]
 if c['blend']:acc+=np.array(c['clear'])*(1-acc[3])
 return acc.tolist()
def number(x):
 assert math.isfinite(x);return format(x,'.10g')+('f'if '.'in format(x,'.10g')or 'e'in format(x,'.10g')else '.f')
def arr(x):return '{'+','.join(number(v)for v in x)+'}'
def main():
 manifest=L/'sky-cloud-shader-manifest-v2.json';assert sha(manifest.read_bytes())=='7fb2922c7088ba4a8d7bae296c976400c63ead1635c37a53188c19e7eb030eb6';m=json.loads(manifest.read_bytes());pins={manifest.relative_to(W).as_posix():sha(manifest.read_bytes())};lines=[]
 for name,var in(('sky.vertex.glsl','skyVertex'),('sky-baseline.fragment.glsl','baseFragment'),('sky-atmosphere-v2.fragment.glsl','skyFragment'),('cloud.vertex.glsl','cloudVertex'),('cloud-premult.fragment.glsl','cloudFragment')):
  b=m['shaders'][name];p=W/b['path'];data=p.read_bytes();assert len(data)==b['bytes']and sha(data)==b['sha256'];pins[b['path']]=b['sha256'];lines.append('static const char* '+var+'=R"RRPSKY('+data.decode()+')RRPSKY";')
 straight='#version 100\nprecision highp float;varying highp vec2 CloudUV;uniform sampler2D CloudTexture;uniform lowp vec4 CloudTint;void main(){highp vec4 c=texture2D(CloudTexture,CloudUV);gl_FragColor=vec4(c.rgb*c.a*CloudTint.rgb*CloudTint.a,c.a*CloudTint.a);}'
 lines.append('static const char* straightFragment=R"RRPSKY('+straight+')RRPSKY";')
 centre=norm([1.4/64,1.,.8/64+.25]);sky=[]
 top=[86/255,130/255,178/255];bottom=[174/255,188/255,200/255]
 for name,strength,overcast,water,sunaxis,inner,outer in(
  ('enabled-day',1,0,0,centre,.9998,.998),('zero-strength',0,0,0,centre,.9998,.998),('underwater',1,0,1,centre,.9998,.998),('overcast',1,1,0,centre,.9998,.998),('partial-strength',.35,.4,0,centre,.9998,.998),('night-sun-below',1,0,0,[.1,1,-.4],.9998,.998),('zero-sun-axis',1,0,0,[0,0,0],.9998,.998),('small-sun-axis',1,0,0,[a*1.e-10 for a in centre],.9998,.998),('large-sun-axis',1,0,0,[a*1.e10 for a in centre],.9998,.998),('bad-disk-width',1,0,0,centre,.998,.9998),('equal-disk-width',1,0,0,centre,.998,.998),('tiny-disk-width',1,0,0,centre,.998001,.998)):
  sky.append({'name':name,'top':top,'bottom':bottom,'core':[228/255,221/255,201/255,outer],'corona':[210/255,209/255,197/255],'sun':[*sunaxis,inner],'atmosphere':[strength,overcast,water,0.]})
 for c in sky:
  for k in('top','bottom','core','corona','sun','atmosphere'):c[k]=list(map(f32,c[k]))
 lines.append('struct SkyCase{const char* name;float top[3],bottom[3],core[4],corona[3],sun[4],atmosphere[4];};static const SkyCase skyCases[]={')
 for c in sky:lines.append('{'+','.join([json.dumps(c['name']),*(arr(c[k])for k in('top','bottom','core','corona','sun','atmosphere'))])+'},')
 lines.append('};')
 samples=[(x,y)for y in range(4,64,8)for x in range(4,64,8)]+[(32,32),(31,31),(33,33)]
 lines.append('static constexpr int samples[][2]={'+','.join('{'+str(x)+','+str(y)+'}'for x,y in samples)+'};')
 lines.append('static const float skyExpected[][2]['+str(len(samples))+'][4]={')
 for c in sky:lines.append('{'+','.join('{'+','.join(arr([255*z for z in pixel_sky(c,x,y,which)])for x,y in samples)+'}'for which in(False,True))+'},')
 lines.append('};')
 asset=L/'authored-cloud-pixels.json';assert sha(asset.read_bytes())=='6239a7ade27cea2efeaf45763232bfd33c47817f41c81a32bd5733d3d549d1c1';a=json.loads(asset.read_bytes());pins[asset.relative_to(W).as_posix()]=sha(asset.read_bytes());pixels=[]
 for name in('cloudmasked','cloudhigh'):
  b=next(x for x in a['records']if x['name']==name)['outputs']['rgba'];p=W/b['path'];raw=p.read_bytes();assert sha(raw)==b['sha256']and len(raw)==16384;pins[b['path']]=b['sha256'];pixels.append(np.frombuffer(raw,np.uint8).reshape(64,64,4));lines.append('static const unsigned char '+name+'Pixels[]={'+','.join(map(str,raw))+'};')
 cloud=[]
 for name,scale,bias,tint,clear,blend in(('authored-centres',[1,1],[0,0],[1,1,1,1],[0,0,0,0],False),('magnified',[.5,.5],[.07,.03],[.8,.85,.9,1],[0,0,0,0],False),('fractional-footprint',[.71,.83],[.13,.07],[.6,.7,.8,.65],[0,0,0,0],False),('clamped-borders',[1.4,1.4],[-.2,-.2],[1,1,1,1],[0,0,0,0],False),('zero-alpha',[.71,.83],[.13,.07],[.6,.7,.8,0],[0,0,0,0],False),('dark-background',[.71,.83],[.13,.07],[.8,.85,.9,.8],[.02,.03,.04,1],True),('bright-background',[.71,.83],[.13,.07],[.8,.85,.9,.8],[.85,.9,.95,1],True)):
  cloud.append({'name':name,'scale':list(map(f32,scale)),'bias':list(map(f32,bias)),'tint':list(map(f32,tint)),'clear':list(map(f32,clear)),'blend':blend})
 lines.append('struct CloudCase{const char* name;float scale[2],bias[2],tint[4],clear[4];bool blend;};static const CloudCase cloudCases[]={')
 for c in cloud:lines.append('{'+','.join([json.dumps(c['name']),*(arr(c[k])for k in('scale','bias','tint','clear')),str(c['blend']).lower()])+'},')
 lines.append('};static const float cloudExpected[2]['+str(len(cloud))+'][2]['+str(len(samples))+'][4]={')
 for rgba in pixels:lines.append('{'+','.join('{'+','.join('{'+','.join(arr([255*z for z in sample_cloud(c,rgba,x,y,which)])for x,y in samples)+'}'for which in(False,True))+'}'for c in cloud)+'},')
 lines.append('};');header=R/'sky_sources.h';assert not header.exists();header.write_bytes(('\n'.join(lines)+'\n').encode())
 prefix_source=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';old=prefix_source.read_bytes();prefix=old.decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "sky_sources.h"').replace('static ','[[maybe_unused]] static ')
 body=R/'fixture_body.inc';out=R/'sky_fixture.cpp';assert not out.exists();out.write_bytes((prefix+body.read_text('utf8')).encode())
 for p in(Path(__file__).resolve(),body,out,header):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 report={'schema':'rrp-owned-sky-Android-fixture-source-v1','sourceBinding':pins,'skyCases':sky,'cloudCases':cloud,'sampleCoordinates':samples,'previousUtilitySource':{'path':prefix_source.relative_to(W).as_posix(),'sha256':sha(old)},'palettes':'Controlled byte-RGB snapshot from firsttext EXTRASUNNY_LA Midday row; native loader path not yet qualified. They are NOT current game/time/weather.','actualGame':False,'runtimeEnabled':False,'oracleScope':'Separate Python double-math sample arrays with float32 uniform inputs, not GLSL precision/FMA simulation.'}
 p=R/'source-receipt.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'receiptSHA256':sha(p.read_bytes()),'sourceFiles':len(pins),'headerBytes':header.stat().st_size}))
if __name__=='__main__':main()
