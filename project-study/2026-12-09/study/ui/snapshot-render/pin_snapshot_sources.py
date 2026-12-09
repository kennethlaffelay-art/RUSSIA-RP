"""Pin primary GLES/Bitmap references without storing upstream source bodies."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys, urllib.request
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def small(url,limit=256*1024):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-study/1.0'}),timeout=30)as f:
  raw=f.read(limit+1);assert len(raw)<=limit;return raw
def main():
 r={'schema':'rrp-offscreen-snapshot-primary-sources-v1','readDate':'2026-12-09','retrievedUTC':datetime.now(timezone.utc).isoformat(),'upstreamBodiesRetained':False}
 api='https://api.github.com/repos/KhronosGroup/OpenGL-Refpages/commits/main';meta=small(api);commit=json.loads(meta)['sha']
 r['Khronos']={'repository':'KhronosGroup/OpenGL-Refpages','commit':commit,'commitMetadataURL':api,'commitMetadataSHA256':sha(meta),'role':'Primary reference API contract, not current app driver observation','files':[]}
 for path,needles in [('es2.0/glReadPixels.xml',['lowest','GL_RGBA','GL_UNSIGNED_BYTE','GL_INVALID_FRAMEBUFFER_OPERATION']),('es2.0/glCheckFramebufferStatus.xml',['GL_FRAMEBUFFER_INCOMPLETE_DIMENSIONS','width','height']),('es3.0/glCheckFramebufferStatus.xml',['GL_FRAMEBUFFER_COMPLETE','GL_FRAMEBUFFER_INCOMPLETE_ATTACHMENT'])]:
  url='https://raw.githubusercontent.com/KhronosGroup/OpenGL-Refpages/'+commit+'/'+path;raw=small(url);lines=raw.decode('utf8').splitlines()
  r['Khronos']['files'].append({'upstreamPath':path,'url':'https://github.com/KhronosGroup/OpenGL-Refpages/blob/'+commit+'/'+path,'rawURL':url,'bytes':len(raw),'sha256':sha(raw),'lineCount':len(lines),'anchors':[{'literal':n,'lines':[i+1 for i,t in enumerate(lines)if n in t]}for n in needles]})
 r['Android']=[]
 for title,url,anchors in [('Bitmap buffer copy','https://developer.android.com/reference/android/graphics/Bitmap',['#copyPixelsFromBuffer(java.nio.Buffer)','#compress(android.graphics.Bitmap.CompressFormat,%20int,%20java.io.OutputStream)']),('Bitmap PNG compression','https://developer.android.com/reference/android/graphics/Bitmap.CompressFormat',['#PNG'])]:
  h=hashlib.sha256();size=0
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-study/1.0'}),timeout=30)as f:
   row={'title':title,'url':url,'anchors':anchors,'resolvedURL':f.url,'status':f.status,'lastModified':f.headers.get('Last-Modified')}
   while True:
    raw=f.read(16384)
    if not raw:break
    size+=len(raw);assert size<4*1024*1024;h.update(raw)
  row.update(bytes=size,sha256=h.hexdigest(),bodyStored=False);r['Android'].append(row)
 r['interpretation']=['GLES readback requires a suitable current context and complete framebuffer; the reference row order starts at the lower row. Actual app image orientation is not inferred solely from this rule.',
 'GLES 2 framebuffer completeness includes a same-dimensions attachment rule. This is version-specific; the width-only depth-raster cache witness is not itself a proven runtime framebuffer failure.',
 'Bitmap.copyPixelsFromBuffer copies bytes without the color conversion performed by setPixels; buffer format/color-space/premultiplication must match the Bitmap contract.',
 'Android PNG compression is lossless and ignores its quality argument. Increasing a quality integer does not increase native snapshot resolution.']
 p=OUT/'primary-source-pins.json';p.write_text(json.dumps(r,indent=2)+'\n','utf8')
 print(json.dumps({'KhronosCommit':commit,'files':len(r['Khronos']['files']),'AndroidPages':len(r['Android'])}))
if __name__=='__main__':main()
