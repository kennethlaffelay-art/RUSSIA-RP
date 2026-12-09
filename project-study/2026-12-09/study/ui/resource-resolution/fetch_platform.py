"""Fetch bounded primary AOSP source files, pinned to Android16/API36 r1.

Research only: never builds, runs or patches Android/project code.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import base64,hashlib,json,urllib.request,urllib.error
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
COMMIT='99b01a65cc4c104933788b3143285ab6bae65827'
BASE='https://android.googlesource.com/platform/frameworks/base/+/'
FILES={
 'Resources.java':'core/java/android/content/res/Resources.java',
 'ResourcesImpl.java':'core/java/android/content/res/ResourcesImpl.java',
 'AssetManager.java':'core/java/android/content/res/AssetManager.java',
 'android_util_AssetManager.cpp':'core/jni/android_util_AssetManager.cpp',
 'AssetManager2.cpp':'libs/androidfw/AssetManager2.cpp',
 'LoadedArsc.cpp':'libs/androidfw/LoadedArsc.cpp',
 'ResourceTypes.h':'libs/androidfw/include/androidfw/ResourceTypes.h',
 'ResourceUtils.cpp':'libs/androidfw/ResourceUtils.cpp',
 'ResourcesManager.java':'core/java/android/app/ResourcesManager.java',
 'ContextWrapper.java':'core/java/android/content/ContextWrapper.java',
 'ContextImpl.java':'core/java/android/app/ContextImpl.java',
 'ImageView.java':'core/java/android/widget/ImageView.java',
 'View.java':'core/java/android/view/View.java',
 'HandlerActionQueue.java':'core/java/android/view/HandlerActionQueue.java'}
ANCHORS={
 'Resources.java':['int getIdentifier(','getResourcePackageName('],
 'ResourcesImpl.java':['int getIdentifier(','Integer.parseInt(name)','mAssets.getResourceIdentifier'],
 'AssetManager.java':['int getResourceIdentifier(','nativeGetResourceIdentifier'],
 'android_util_AssetManager.cpp':['NativeGetResourceIdentifier(','GetResourceId('],
 'AssetManager2.cpp':['AssetManager2::GetResourceId(','package_name = fallback_package','package_name != package->GetPackageName()','FindEntryByName('],
 'LoadedArsc.cpp':['LoadedPackage::FindEntryByName('],
 'ResourceTypes.h':['struct ResTable_package','struct ResTable_type','FLAG_SPARSE','FLAG_OFFSET16','FLAG_COMPACT','union ResTable_entry'],
 'ResourceUtils.cpp':['bool ExtractResourceName('],
 'ResourcesManager.java':['createAssetManager(','AssetManager.Builder'],
 'ContextWrapper.java':['String getPackageName()','Resources getResources()'],
 'ContextImpl.java':['String getPackageName()','mBasePackageName ='],
 'ImageView.java':['public ImageView(Context context)','public ImageView(Context context, @Nullable AttributeSet attrs)'],
 'View.java':['public boolean post(Runnable action)','void dispatchAttachedToWindow(','mRunQueue.executeActions','HandlerActionQueue getRunQueue('],
 'HandlerActionQueue.java':['void post(Runnable action)','void executeActions(Handler handler)']}
def sha(b):return hashlib.sha256(b).hexdigest()
def request(url,limit):
 for attempt in range(3):
  try:
   with urllib.request.urlopen(url,timeout=35)as f:
    raw=f.read(limit+1);assert len(raw)<=limit,('Bound',url)
   return raw
  except urllib.error.HTTPError as error:
   if error.code not in(429,500,502,503,504)or attempt==2:raise
def fetch(item):
 name,path=item;url=BASE+COMMIT+'/'+path
 raw=base64.b64decode(request(url+'?format=TEXT',6*1024*1024),validate=True)
 assert len(raw)<4*1024*1024
 target=OUT/'platform'/name;target.write_bytes(raw)
 lines=raw.decode('utf8').splitlines();anchors=[]
 for token in ANCHORS[name]:
  hits=[i+1 for i,line in enumerate(lines)if token in line]
  assert hits,(name,token)
  anchors.append({'literal':token,'lines':hits})
 return {'upstreamPath':path,'url':url,'path':target.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'lineCount':len(lines),'anchors':anchors}
def main():
 (OUT/'platform').mkdir(parents=True,exist_ok=True)
 tagURL=BASE+'android-16.0.0_r1?format=JSON';metaRaw=request(tagURL,32*1024)
 meta=json.loads(metaRaw.split(b'\n',1)[1]);assert meta['commit']==COMMIT
 with ThreadPoolExecutor(max_workers=4)as pool:rows=list(pool.map(fetch,FILES.items()))
 report={'schema':'rrp-resource-resolution-primary-aosp-source-pins-v1','fetchedUTC':datetime.now(timezone.utc).isoformat(),
         'androidTag':'android-16.0.0_r1','API':36,'commit':COMMIT,'tree':meta['tree'],'tagMetadataURL':tagURL,
         'retrieval':'HTTPS Gitiles primary-source download; web.open tag/commit pages returned internal errors, raw?format=TEXT worked.',
         'files':rows,'limits':['Source reference only; not a dump of the device framework/vendor ROM.','No Android/phone/UI execution and no assumption that targetSdk selects this implementation on older OS.']}
 (OUT/'primary-source-pins.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'files':len(rows),'bytes':sum(r['bytes']for r in rows),'commit':COMMIT}))
if __name__=='__main__':main()
