"""Own fragment intermediates only; no production/candidate shader edits."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
TEMPLATE='''#version 100
precision highp float;
varying highp vec3 SkyRay;
uniform highp vec4 SunDirection;
uniform highp vec4 DiagnosticControl;
highp vec3 diagnosticUnit(highp vec3 v){highp float scale=max(max(abs(v.x),abs(v.y)),abs(v.z));v/=scale;NORMALIZE;return v;}
highp vec3 pack24(highp float v){highp vec3 outv=fract(v*vec3(1.,255.,65025.));outv-=outv.yzz*vec3(1./255.,1./255.,0.);return outv;}
void main(){highp vec3 r=diagnosticUnit(SkyRay);highp vec3 s=diagnosticUnit(SunDirection.xyz);highp float value=.5+128.*(dot(r,r)-1.);if(DiagnosticControl.x>.5)value=.5+128.*(dot(s,s)-1.);if(DiagnosticControl.x>1.5)value=.5+.499*dot(r,s);gl_FragColor=vec4(pack24(clamp(value,0.,.99999)),1.);}
'''
def main():
 out=R/'precision-diagnostics';out.mkdir(exist_ok=False);rows={}
 for name,code in(('rsqrt','v*=inversesqrt(dot(v,v))'),('sqrt-division','v/=sqrt(dot(v,v))'),('newton-rsqrt','highp float q=inversesqrt(dot(v,v));q*=1.5-.5*dot(v,v)*q*q;v*=q')):
  raw=TEMPLATE.replace('NORMALIZE',code).encode();p=out/(name+'.fragment.glsl');p.write_bytes(raw);rows[name]={'path':str(p.relative_to(R)),'bytes':len(raw),'sha256':sha(raw)}
 report={'schema':'rrp-owned-sky-normalization-intermediate-diagnostics-v1','diagnosticFragments':rows,'generatorSHA256':sha(Path(__file__).read_bytes()),'controls':{'x0':'encoded .5+128*(dot(normalizedRay,normalizedRay)-1)','x1':'encoded .5+128*(dot(normalizedSun,normalizedSun)-1)','x2':'encoded .5+.499*dot(normalizedRay,normalizedSun)'},'decode':'dot(rgbBytes/255,[1,1/255,1/65025]); inverse control encoding afterward','assumptions':['Finite nonzero controlled ray/sun vectors only. No fallback or runtime path.','Framebuffer RGBA8; no blending/dither/sRGB; alpha255 is constant.','RGB24 float packing limits precision; evaluate against float32/double reference and record actual residual before interpreting small errors.'],'actualGPUExecuted':False,'actualGame':False,'candidateShaderModified':False}
 p=out/'manifest.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'manifestSHA256':sha(p.read_bytes()),'files':len(rows)}))
if __name__=='__main__':main()
