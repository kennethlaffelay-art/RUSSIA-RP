"""Exercise previously uncovered multi-file cuts in the unchanged owned recover.

Host-compiles exact current CacheGate source with rejecting Android/Backend stubs.
Only recover() executes on three tiny synthetic entries. No full cache prepare,
closed historical12-case test rerun, Android, network, native, AVD or donor script.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):return {'path':path.relative_to(W).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes())}
STUBS={
 'android/content/res/AssetManager.java':'package android.content.res; import java.io.*; public class AssetManager {public InputStream open(String n)throws IOException{throw new AssertionError("assets forbidden");}}',
 'android/content/ContentResolver.java':'package android.content; import android.net.Uri; import android.database.Cursor; import java.io.*; public class ContentResolver {public Cursor query(Uri u,String[] p,String s,String[] a,String sort){throw new AssertionError("SAF forbidden");} public InputStream openInputStream(Uri u)throws IOException{throw new AssertionError("SAF forbidden");}}',
 'android/app/Activity.java':'package android.app; import java.io.*; import android.content.res.AssetManager; import android.content.ContentResolver; public class Activity {public AssetManager getAssets(){throw new AssertionError("Android forbidden");} public File getFilesDir(){throw new AssertionError("Android forbidden");} public ContentResolver getContentResolver(){throw new AssertionError("Android forbidden");}}',
 'android/database/Cursor.java':'package android.database; public interface Cursor extends AutoCloseable {boolean moveToNext();String getString(int n);boolean isNull(int n);long getLong(int n);void close();}',
 'android/net/Uri.java':'package android.net; public class Uri {}',
 'android/os/Environment.java':'package android.os; import java.io.File; public class Environment {public static File getExternalStorageDirectory(){throw new AssertionError("external root forbidden");}}',
 'android/os/Looper.java':'package android.os; public class Looper {public static Looper myLooper(){throw new AssertionError("prepare forbidden");}public static Looper getMainLooper(){throw new AssertionError("prepare forbidden");}}',
 'android/os/StatFs.java':'package android.os; public class StatFs {public StatFs(String p){throw new AssertionError("prepare forbidden");}public long getAvailableBytes(){throw new AssertionError("prepare forbidden");}}',
 'android/provider/DocumentsContract.java':'package android.provider; import android.net.Uri; public class DocumentsContract {public static String getTreeDocumentId(Uri u){throw new AssertionError("SAF forbidden");}public static Uri buildChildDocumentsUriUsingTree(Uri u,String n){throw new AssertionError("SAF forbidden");}public static Uri buildDocumentUriUsingTree(Uri u,String n){throw new AssertionError("SAF forbidden");}public static class Document {public static final String COLUMN_DOCUMENT_ID="id",COLUMN_DISPLAY_NAME="name",COLUMN_MIME_TYPE="type",COLUMN_SIZE="size",MIME_TYPE_DIR="dir";}}',
 'com/russiarp/unified/BackendBridge.java':'package com.russiarp.unified; import android.app.Activity; import java.io.File; public class BackendBridge {public static File cacheRoot(Activity a){throw new AssertionError("prepare forbidden");}public static void installRequired(Activity a,File f,String[] p,CacheGate.Progress r){throw new AssertionError("network forbidden");}public static void initializeLocalDefaults(Activity a,File f){throw new AssertionError("prepare forbidden");}public static void applyGraphics(Activity a,File f){throw new AssertionError("prepare forbidden");}}',
 'com/russiarp/unified/ResourceAssets.java':'package com.russiarp.unified; import org.json.JSONObject; public class ResourceAssets {public static JSONObject step(JSONObject j){throw new AssertionError("recipe forbidden");}public static long packSize(JSONObject j){throw new AssertionError("recipe forbidden");}}'}
def main():
 root=OUT/'journal-cut-fixtures';root.mkdir(exist_ok=True);assert root.resolve().is_relative_to(OUT.resolve())
 java=root/'java';classes=root/'classes';data=root/'data'
 for folder in(java,classes,data):folder.mkdir(exist_ok=True)
 assert not list(data.iterdir()),'Fresh owned fixture directory required; no deletion.'
 for name,text in STUBS.items():
  path=java/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text+'\n','utf8')
 source=W/'work/engine-upgrade-20261208/assets/client-patch/src/main/java/com/russiarp/unified/CacheGate.java'
 assert sha(source.read_bytes())=='25509362747d82f3e839e5fd1c0cb7b76210c33d6dbc59d2443b5e5d4eb6e993'
 sdk=json.loads((W/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'));jar=W/'work/unified-launch-20261206/cache/java-qa/json-20240303.jar'
 kwargs={'capture_output':True,'creationflags':subprocess.CREATE_NO_WINDOW,'timeout':20}
 cp=str(classes)+os.pathsep+str(jar)
 p=subprocess.run([sdk['javac'],'-encoding','UTF-8','-source','8','-target','8','-cp',str(jar),'-d',str(classes),
                 *map(str,java.rglob('*.java')),str(source),str(OUT/'JournalCutProbe.java')],**kwargs)
 (root/'javac.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'Host compile failed; see owned log.'
 p=subprocess.run([sdk['java'],'-Xms8m','-Xmx64m','-cp',cp,'com.russiarp.installerstudy.JournalCutProbe',str(data)],**kwargs)
 (root/'java.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,'Host recovery cuts failed; see owned log.'
 result=json.loads(p.stdout.decode('utf8').strip());assert result['passed']and len(result['cases'])==5
 report={'schema':'rrp-current-owned-journal-multifile-cut-fixtures-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
         'passed':True,'cases':result['cases'],'syntheticEntries':3,'productionSource':pin(source),'driver':pin(OUT/'JournalCutProbe.java'),
         'runner':pin(Path(__file__)),'jsonJar':pin(jar),'generatedCacheGateClass':pin(classes/'com/russiarp/unified/CacheGate.class'),
         'actualMethodExecuted':'Unchanged CacheGate.recover(File,File,File,List,String); targets() and prepare() not invoked.',
         'closedHistoricalTestsRerun':False,'actualAndroidExecuted':False,'networkUsed':False,'GameStarted':False,'externalRMLTOrPhoneWakeTouched':False,
         'limits':['Host JVM/Windows filesystem only. Android, backend and recipe stubs throw if called.',
                   'Activation/rollback cuts are represented by owned filesystem states; actual production rename timing was not interrupted.',
                   'Three tiny synthetic entries exercise multi-file helper branches; not a full313-file installation or catalog revalidation.',
                   'No atomicText replacement, Android/FUSE/storage permission or physical power-loss durability claim.']}
 (OUT/'journal-cut-fixtures.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'passed':True,'cases':5,'syntheticEntries':3,'AndroidExecuted':False,'prepareCalled':False}))
if __name__=='__main__':main()
