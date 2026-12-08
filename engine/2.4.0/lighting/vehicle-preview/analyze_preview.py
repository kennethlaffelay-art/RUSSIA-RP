"""Analyze existing genuine GLES readbacks only; never edits image pixels."""
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parent;VALIDATION=ROOT.parents[1]/'validation/results'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 out=[]
 for folder in sorted(VALIDATION.glob('fx-vehicle-preview-v1-fa5c76b4-*-es*')):
  reportPath=folder/'report.json'
  if not reportPath.exists():continue
  report=json.loads(reportPath.read_text('utf8'))
  assert report['exitCode']==0 and report['fixture']['passed']and not report['fixture']['failures']
  views=[]
  for view in range(3):
   pa=folder/f'view{view}-before.rgba';pb=folder/f'view{view}-after.rgba'
   a=np.frombuffer(pa.read_bytes(),dtype=np.uint8).reshape(480,640,4);b=np.frombuffer(pb.read_bytes(),dtype=np.uint8).reshape(480,640,4)
   delta=np.abs(a[:,:,:3].astype(np.int16)-b[:,:,:3].astype(np.int16));background=np.array((14,17,22),dtype=np.int16)
   mask=np.abs(a[:,:,:3].astype(np.int16)-background).sum(axis=2)>10
   views.append({'index':view,'screenMeanAbsoluteByteRGBDifference':float(delta.mean()),'changedPixels':int(np.count_nonzero(np.any(delta!=0,axis=2))),
    'approximateObjectColorMaskPixels':int(np.count_nonzero(mask)),'approximateObjectColorMaskMAD':float(delta[mask].mean()),'maximumByteRGBDifference':int(delta.max()),
    'alphaIdentical':bool(np.array_equal(a[:,:,3],b[:,:,3])),'beforeRawSHA256':sha(pa),'afterRawSHA256':sha(pb)})
  out.append({'report':str(reportPath.relative_to(ROOT.parents[1])).replace('\\','/'),'reportSHA256':sha(reportPath),'actualGLVersion':report['fixture']['actualGLVersion'],'requestedGLES':report['requestedGLES'],'views':views})
 doc={'schema':'rrp-real-vehicle-readback-analysis-v1','readbacks':out,'imagePixelsModified':False,
  'objectMaskLimitation':'Approximate color difference from known clear color; not a native depth/segmentation mask.',
  'interpretation':'Dense authored mesh shows small shader-only differences. No artistic amplification, alternate geometry, relighting or misleading beauty-shot claim.'}
 (ROOT/'readback-analysis.json').write_text(json.dumps(doc,indent=2)+'\n')
 print(json.dumps(doc))
if __name__=='__main__':main()
