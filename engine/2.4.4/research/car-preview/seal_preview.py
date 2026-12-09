"""Read-only result/provenance checks; no rerender or pixel modification."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
import numpy as np
from PIL import Image
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 result=json.loads((OUT/'comparison-report.json').read_text());build=json.loads((OUT/'probe-build-report.json').read_text());extraction=json.loads((OUT/'shader-extraction.json').read_text());assert result['passed']and extraction['selectionBits']==6
 for name,digest in build['sourceSHA256'].items():assert file_sha(WS/name)==digest
 assert file_sha(OUT/'car-probe.so')==build['probeSHA256']==extraction['probeSHA256']
 for stage in extraction['stages'].values():assert file_sha(OUT/stage['file'])==stage['sha256']
 for name,digest in result['sourceSHA256'].items():
  p=WS/'work/engine-late-20261208/sampler/host_egl.py'if name=='host_egl.py'else OUT/name;assert file_sha(p)==digest
 images=[]
 for view in result['views']:
  pixels=[]
  for variant,row in view['files'].items():
   raw=OUT/row['rawFile'];png=OUT/row['PNG'];assert file_sha(raw)==row['RGBA_SHA256']and file_sha(png)==row['PNG_SHA256'];rgba=np.frombuffer(raw.read_bytes(),np.uint8).reshape(result['height'],result['width'],4);assert np.array_equal(np.asarray(Image.open(png)),np.flipud(rgba));pixels.append(rgba);images.append({'file':png.name,'sha256':row['PNG_SHA256'],'bytes':png.stat().st_size,'caption':view['name']+' / '+variant+' / controlled resource preview, not Game frame'})
  a,b=pixels;assert np.array_equal(a[:,:,3],b[:,:,3]);delta=np.abs(a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16));visible=a[:,:,3]>0
  assert abs(float(delta[visible].mean())-view['visibleMeanAbsoluteRGBByteDifference'])<1e-12 and int(delta.max())==view['maxRGBByteDifference']
 runtime=WS/'work/unified-launch-20261206/toolchain/sdk/emulator/lib64/gles_angle';libraries={n:{'sha256':file_sha(runtime/n),'bytes':(runtime/n).stat().st_size}for n in('libEGL.dll','libGLESv2.dll')}
 files={p.name:{'sha256':file_sha(p),'bytes':p.stat().st_size}for p in OUT.iterdir()if p.is_file()and p.name!='preview-handoff.json'}
 handoff={'schema':'rrp-real-authored-car-preview-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'producer-checked-awaiting-independent-visual-review','files':files,'renderedPNGsOnlyForOffsite':images,'contextLibraries':libraries,'actualGLVersion':result['actualGLVersion'],'renderer':result['renderer'],'sourceSelectionExecutedInBoundedCpp':True,'native243SelectionReady':False,'currentCarAndNormalReady':True,'allOriginalDiffuseLevel0HashesVerified':True,'authoredFrameAndMaterialTuplesVerified':True,'allPNGEqualLosslessOrientationOnlyRawExport':True,'allAlphaAndCoverageByteExact':True,'productionResourcesCopied':False,'GameFrame':False,'physicalPhoneOrFPS':False,'normalMappingAdded':False,'nonuniformSceneIsExplicitSyntheticStress':True,'allGPUContextsClosed':True,'scope':'Same real authored vehicle with exact stock243 native Out_Refl fallback versus current per-fragment car candidate, controlled shader assignment/material lighting.'}
 p=OUT/'preview-handoff.json';p.write_text(json.dumps(handoff,indent=2)+'\n');print(json.dumps({'reportSHA256':file_sha(p),'PNGs':images,'totalFilesBytes':sum(x['bytes']for x in files.values())}))
if __name__=='__main__':main()
