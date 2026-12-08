"""Bind only final rendered PNGs; no resource copies or runtime changes."""
from pathlib import Path
import hashlib,json,shutil,sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def main():
 report=json.loads((ROOT/'comparison-report.json').read_text('utf8'));extract=json.loads((ROOT/'shader-extraction.json').read_text('utf8'));assert report['passed']and extract['selectionBits']==6
 assert report['shaderExtractionSHA256']==sha(ROOT/'shader-extraction.json')and report['assetManifestSHA256']==sha(ROOT/'asset-manifest.json')and report['sourceSHA256']==sha(ROOT/'render_skin.py')and extract['extractorSHA256']==sha(ROOT/'extract_shaders.py')
 assert sha(ROOT/'shader-probe.so')==extract['probeSHA256']
 for stage in extract['stages'].values():assert sha(ROOT/stage['file'])==stage['sha256']
 images=[];labels={'front':'Спереди','three-quarter':'Три четверти','upper-detail':'Лицо и верхняя часть'}
 for v in report['views']:
  assert v['alphaByteIdentical']and v['coverageByteIdentical']
  for kind in('before','after'):
   row=v['files'][kind];p=ROOT/row['file'];assert sha(p)==row['PNG_SHA256'];rgba=np.asarray(Image.open(p).convert('RGBA'));assert rgba.shape==(report['height'],report['width'],4)and hashlib.sha256(np.flipud(rgba).tobytes()).hexdigest()==row['RGBA_SHA256']
   images.append({'file':p.name,'bytes':p.stat().st_size,'sha256':sha(p),'width':report['width'],'height':report['height'],'variant':'2.4.1 shader selection'if kind=='before'else'2.4.2 shader selection','view':v['name'],'captionRU':labels[v['name']]+'. '+('До: выбор шейдера2.4.1.'if kind=='before'else'После: выбор шейдера2.4.2.')+' Реальный ресурс, нейтральная I-палитра и управляемое освещение. Компонентный стенд, не кадр игры.'})
 assert len(images)==6 and len({i['file']for i in images})==6
 publication={'schema':'rrp-host-preview-final-rendered-png-only-v1','images':images,'resourceFilesIncluded':False,'actualGameFrameOrPhone':False,'comparisonReportSHA256':sha(ROOT/'comparison-report.json')};(ROOT/'publication-images.json').write_text(json.dumps(publication,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 files=['probe_egl.py','egl-readiness.json','inspect_assets.py','asset-inventory.json','skin_asset.py','asset-manifest.json','shader_probe.cpp','build_shader_probe.py','shader-build-report.json','extract_shaders.py','shader-extraction.json','before.vertex.glsl','before.fragment.glsl','after.vertex.glsl','after.fragment.glsl','render_skin.py','comparison-report.json','publication-images.json','README.ru.txt']
 total=sum(p.stat().st_size for p in ROOT.rglob('*')if p.is_file());reserve=shutil.disk_usage(WS).free;assert total<10*1024*1024 and reserve>=800*1024*1024
 out={'schema':'rrp-host-preview-producer-qualification-v1','status':'actual-host-EGL-component-comparison','sourceAndEvidenceSHA256':{n:sha(ROOT/n)for n in files},'finalImages':[pin(ROOT/i['file'])for i in images],'totalBranchBytesAtSeal':total,'hostReserveBytesAtSeal':reserve,'realProductionMeshAndDiffuse':True,'exact241And242SelectionExecuted':True,'neutralIdentityPalette':True,'actualHostGPUReadback':True,'historicalCameraRetained':True,'existingAndroidRuntimeSealsModified':False,'physicalGameOrPhoneFrame':False,'AVDStarted':False,'limitations':['One component with controlled lighting/neutralI palette andGL_LINEAR level0; no animation/nativeGame pose/mipsampling/performance claim.','Actual host Intel/D3D11 ANGLE GLES3; no ARM hardware or JNI/hook execution.','Before/after visible difference is subtle; alpha and coverage byte-identical.']}
 (ROOT/'host-preview-qualification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'sealSHA256':sha(ROOT/'host-preview-qualification.json'),'publicationSHA256':sha(ROOT/'publication-images.json'),'finalPNGCount':len(images),'outputBytes':total,'reserveBytes':reserve}))
if __name__=='__main__':main()
