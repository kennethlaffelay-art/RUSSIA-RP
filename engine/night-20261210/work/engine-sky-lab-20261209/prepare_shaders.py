"""Bind the explicit owned sky/cloud proposals, never a shared Game program."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 shaders={}
 for name in('sky.vertex.glsl','sky-baseline.fragment.glsl','sky-atmosphere-v2.fragment.glsl','cloud.vertex.glsl','cloud-premult.fragment.glsl'):
  p=R/'shaders'/name;b=p.read_bytes();assert 0<len(b)<8192;shaders[name]={'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
 result={'schema':'rrp-owned-sky-cloud-shader-proposal-v2','runtimeEnabled':False,'actualGame':False,'shaders':shaders,'generatorSHA256':sha(Path(__file__).read_bytes()),'contracts':['All uniforms must be finite and producer-owned. RayMatrix must produce nonzero finite camera rays.','Sky colors are encoded palette RGB; these curves are stylized display-space proposals, not physical scattering or HDR.','Atmosphere.x=0 or underwater.z>0 returns own linear-palette baseline exactly. Native Game sky is NOT this comparison baseline.','SunDirection.xyz source-facing world unit direction after scale normalization; w=controlled inner disk cosine. Highp SunCore.w=controlled outer cosine. These angular controls are not native SunSz units.','Cloud sampler is NEAREST with CLAMP_TO_EDGE; texture dimensions equal original64x64 and CloudTint finite0..1. Four taps interpolate premultiplied authored RGB/alpha.','Cloud output is premultiplied and blends using ONE/ONE_MINUS_SRC_ALPHA. Original compressed records and decoded alpha are never rewritten.'],
  'limits':['No native sky draw identification, current time/weather snapshot, queue synchronization, shader ownership, context-loss integration, APK or production renderer change is implemented.','No physical atmosphere, volumetric clouds, clouds geometry, cloud shadow map, high-resolution replacement texture, new moon artwork or actual Game image is claimed.','The linear-palette baseline is an explicit controlled reference, not a reconstruction of native horizon bands/underwater geometry.']}
 result['revision']={'previousManifest':'sky-cloud-shader-manifest.json','reason':'Before any GPU qualification, SunCore.w disk edge cosine moved to highp to avoid lowp quantization of narrow angular intervals. First source is preserved, not qualified.'}
 out=R/'sky-cloud-shader-manifest-v2.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'manifestSHA256':sha(out.read_bytes()),'shaders':len(shaders),'runtimeEnabled':False}))
if __name__=='__main__':main()
