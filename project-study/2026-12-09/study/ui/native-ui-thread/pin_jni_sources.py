"""Pin small JNI ABI metadata and stream primary docs without storing bodies."""
from pathlib import Path
from datetime import datetime, timezone
import base64, hashlib, json, re, sys, urllib.request
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def tables(text):
 out={}
 for name in('JNINativeInterface','JNIInvokeInterface'):
  m=re.search(r'struct '+name+r'\s*\{',text);assert m
  end=text.index('\n};',m.end());block=text[m.end():end]
  items=[(x.start(),x.group(1)or x.group(2))for x in re.finditer(r'void\s*\*\s*(reserved\d+)\s*;|\(\*\s*(\w+)\s*\)',block)]
  selected={}
  for i,(pos,function)in enumerate(items):
   if function in('GetEnv','AttachCurrentThread','DetachCurrentThread','NewGlobalRef','DeleteGlobalRef','DeleteLocalRef','GetStaticMethodID','CallStaticVoidMethodV','CallStaticBooleanMethodV','NewStringUTF','NewByteArray','SetByteArrayRegion'):
    selected[function]={'index':i,'offsetARM64':i*8,'offsetARM32':i*4,'line':text[:m.end()+pos].count('\n')+1}
  out[name]={'totalFieldsParsed':len(items),'selected':selected}
 return out
def main():
 report={'schema':'rrp-native-ui-JNI-primary-source-pins-v1','retrievedUTC':datetime.now(timezone.utc).isoformat(),'upstreamBodiesRetained':False,'primaryDocs':[]}
 urls=[('Android JNI tips','https://developer.android.com/ndk/guides/jni-tips',['#javavm-and-jnienv','#threads','#local-and-global-references']),
 ('JNI Invocation API, Java SE 21','https://docs.oracle.com/en/java/javase/21/docs/specs/jni/invocation.html',['#attachcurrentthread','#detachcurrentthread','#getenv']),
 ('JNI Functions, Java SE 21','https://docs.oracle.com/en/java/javase/21/docs/specs/jni/functions.html',['#global-and-local-references','#interface-function-table']),
 ('Android processes and threads','https://developer.android.com/guide/components/processes-and-threads',['#Threads'])]
 for title,url,anchors in urls:
  row={'title':title,'url':url,'anchors':anchors,'readDate':'2026-12-09','role':'Primary platform/specification guidance, not current app runtime evidence'}
  try:
   h=hashlib.sha256();size=0
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RRP-readonly-study/1.0'}),timeout=30)as r:
    row.update(resolvedURL=r.url,status=r.status,etag=r.headers.get('ETag'),lastModified=r.headers.get('Last-Modified'))
    while True:
     block=r.read(16384)
     if not block:break
     size+=len(block);assert size<4*1024*1024;h.update(block)
   row.update(responseBytes=size,responseSHA256=h.hexdigest(),bodyStored=False)
  except Exception as e:row['retrievalError']=type(e).__name__+': '+str(e)
  report['primaryDocs'].append(row)
 header=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/sysroot/usr/include/jni.h');raw=header.read_bytes();t=raw.decode('utf8')
 report['trustedLocalNDKHeader']={'path':str(header),'bytes':len(raw),'sha256':sha(raw),'tables':tables(t),'role':'Exact installed NDK r27d header used to identify ABI vtable slots; not actual ART execution'}
 assert report['trustedLocalNDKHeader']['tables']['JNIInvokeInterface']['selected']['GetEnv']['index']==6
 assert report['trustedLocalNDKHeader']['tables']['JNINativeInterface']['selected']['CallStaticVoidMethodV']['index']==142
 base='https://android.googlesource.com/platform/libnativehelper/+'
 upstream={'tag':'android-16.0.0_r1','tagMetadataURL':base+'/refs/tags/android-16.0.0_r1?format=JSON','path':'include_jni/jni.h','browserNote':'web.open source pages returned internal errors; HTTPS Gitiles retrieval is recorded separately.'}
 try:
  with urllib.request.urlopen(upstream['tagMetadataURL'],timeout=20)as f:meta=f.read(256*1024)
  md=json.loads(meta.decode('utf8').removeprefix(")]}'\n"));commit=md['commit'];upstream.update(commit=commit,tagMetadataSHA256=sha(meta))
  url=base+'/'+commit+'/'+upstream['path']+'?format=TEXT'
  with urllib.request.urlopen(url,timeout=20)as f:data=f.read(256*1024)
  rawup=base64.b64decode(data,validate=False);upstream.update(url=url.removesuffix('?format=TEXT'),decodedBytes=len(rawup),decodedSHA256=sha(rawup),tables=tables(rawup.decode('utf8')),sameBytesAsLocalNDK=rawup==raw)
 except Exception as e:upstream['retrievalError']=type(e).__name__+': '+str(e)
 report['primaryAOSPHeader']=upstream
 oldp=OUT.parent/'resource-resolution/primary-source-pins.json';old=json.loads(oldp.read_text('utf8'))
 report['reusedAOSPViewPost']={'origin':str(oldp.relative_to(W)).replace('\\','/'),'originSHA256':sha(oldp.read_bytes()),'commit':old['commit'],'files':[f for f in old['files']if f['upstreamPath'].endswith(('/View.java','/HandlerActionQueue.java'))],'role':'Already sealed API 36 reference path; no repeated AOSP source downloads or View execution'}
 p=OUT/'primary-source-pins.json';p.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'docs':[{'title':r['title'],'bytes':r.get('responseBytes'),'error':r.get('retrievalError')}for r in report['primaryDocs']],'AOSPHeader':upstream.get('commit',upstream.get('retrievalError')),'localHeaderSHA256':sha(raw)}),flush=True)
if __name__=='__main__':main()
