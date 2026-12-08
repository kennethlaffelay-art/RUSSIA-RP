"""Run exact copied production Java with host Android I/O stubs.

This supplements, never substitutes for, actual ART tests. Recovery/PIN/parser
code is unchanged. The13 real HDR2 patch recipes run through production Java.
Only files below client-patch/host-fixtures are materialized or mutated.
"""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

import texture_mips as m

OUT = m.HERE / 'client-patch/host-fixtures'
SNAP = m.WS / 'work/resource-import-20261207/client/build/compile-2jnpq70g/source/com/russiarp/unified'
SDK = json.loads((m.WS / 'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))

STUBS = {
'android/content/res/AssetManager.java': '''package android.content.res;
import java.io.*;
public class AssetManager {private final File root;public AssetManager(File value){root=value;}public InputStream open(String name)throws IOException{return new FileInputStream(new File(root,name));}}''',
'android/app/Activity.java': '''package android.app;
import java.io.*;import android.content.res.AssetManager;import android.content.ContentResolver;
public class Activity {private File root;private AssetManager assets;public Activity(){}public Activity(File path,File assetPath){root=path;assets=new AssetManager(assetPath);}
public File getFilesDir(){File p=new File(root,"files");p.mkdirs();return p;}public File getCacheDir(){File p=new File(root,"cache");p.mkdirs();return p;}public AssetManager getAssets(){return assets;}public ContentResolver getContentResolver(){throw new UnsupportedOperationException();}}''',
'android/content/ContentResolver.java': '''package android.content;import java.io.*;import android.database.Cursor;import android.net.Uri;
public class ContentResolver {public Cursor query(Uri u,String[] p,String s,String[] a,String sort){throw new UnsupportedOperationException();}public InputStream openInputStream(Uri u)throws IOException{throw new UnsupportedOperationException();}}''',
'android/database/Cursor.java': '''package android.database;public interface Cursor extends AutoCloseable {boolean moveToNext();String getString(int n);boolean isNull(int n);long getLong(int n);void close();}''',
'android/net/Uri.java': '''package android.net;public class Uri {}''',
'android/os/Environment.java': '''package android.os;import java.io.File;public class Environment {public static File getExternalStorageDirectory(){throw new UnsupportedOperationException("external RMLT access forbidden in host fixture");}}''',
'android/os/Looper.java': '''package android.os;public class Looper {public static Looper myLooper(){return null;}public static Looper getMainLooper(){return new Looper();}}''',
'android/os/StatFs.java': '''package android.os;public class StatFs {public StatFs(String p){}public long getAvailableBytes(){return Long.MAX_VALUE/2;}}''',
'android/provider/DocumentsContract.java': '''package android.provider;import android.net.Uri;public class DocumentsContract {
public static String getTreeDocumentId(Uri uri){throw new UnsupportedOperationException();}public static Uri buildChildDocumentsUriUsingTree(Uri a,String b){throw new UnsupportedOperationException();}public static Uri buildDocumentUriUsingTree(Uri a,String b){throw new UnsupportedOperationException();}
public static class Document {public static final String COLUMN_DOCUMENT_ID="id",COLUMN_DISPLAY_NAME="name",COLUMN_MIME_TYPE="type",COLUMN_SIZE="size",MIME_TYPE_DIR="dir";}}''',
'com/russiarp/unified/BackendBridge.java': '''package com.russiarp.unified;import android.app.Activity;import java.io.*;
public class BackendBridge {public static String hex(byte[] data){StringBuilder s=new StringBuilder();for(byte b:data)s.append(String.format("%02x",b&255));return s.toString();}
public static File cacheRoot(Activity a)throws IOException{throw new IOException("external root forbidden");}public static void installRequired(Activity a,File f,String[] p,CacheGate.Progress r)throws IOException{throw new IOException("network/materialize outside explicit ResourceAssets fixtures forbidden");}
public static void initializeLocalDefaults(Activity a,File f){}public static void applyGraphics(Activity a,File f){}}''',
'com/russiarp/unified/HostMigrationMain.java': '''package com.russiarp.unified;
import android.app.Activity;import java.io.*;import java.nio.file.*;import java.nio.charset.StandardCharsets;import java.security.*;import org.json.*;import com.russiarp.engineassetqa.CacheGateMigrationProbe;
public class HostMigrationMain {
 static String hash(File f)throws Exception{MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream i=new FileInputStream(f)){byte[] b=new byte[1048576];int n;while((n=i.read(b))!=-1)d.update(b,0,n);}return BackendBridge.hex(d.digest());}
 public static void main(String[] args)throws Exception{
  File workspace=new File(args[0]),assets=new File(args[1]),base=new File(args[2]),pack=new File(args[3]);Activity owner=new Activity(workspace,assets);
  JSONObject result=CacheGateMigrationProbe.run(owner,HostMigrationMain.class.getClassLoader(),owner.getAssets(),Files.readAllBytes(Paths.get(args[4])));
  JSONObject plan=new JSONObject(new String(Files.readAllBytes(new File(assets,"unified/source-plan.json").toPath()),StandardCharsets.UTF_8));JSONObject source=plan.getJSONObject("sources").getJSONObject("resourcePack");
  File download=new File(owner.getCacheDir(),"unified-downloads");if(!download.mkdirs())throw new AssertionError("new cache dir");Files.copy(pack.toPath(),new File(download,"resources-"+source.getString("sha256")+".zip").toPath());
  JSONArray rows=plan.getJSONArray("files"),checks=new JSONArray();
  for(int n=0;n<rows.length();n++){JSONObject row=rows.getJSONObject(n),recipe=row.getJSONObject("recipe");if(!"resource_pack".equals(recipe.getString("source")))continue;
   File input=new File(base,row.getString("path")),target=new File(workspace,"materialize-fixture.bin");Files.copy(input.toPath(),target.toPath());ResourceAssets.apply(owner,plan,row,target);
   boolean ok=target.length()==row.getLong("size")&&hash(target).equals(row.getString("sha256"));checks.put(new JSONObject().put("path",row.getString("path")).put("bytes",target.length()).put("passed",ok));if(!target.delete())throw new AssertionError("owned output cleanup");if(!ok)throw new AssertionError("real Java HDR2 output mismatch");
  }
  if(checks.length()!=13)throw new AssertionError("13 native resource recipes");
  result.put("hostJVM",true).put("actualART",false).put("actualProductionJavaHDR2Checks",checks).put("resourceRecipesPassed",13);
  System.out.println(result.toString());
 }
}'''
}


def run(label, args, folder):
    p = subprocess.run(list(map(str, args)), capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    (folder / (label + '.log')).write_bytes(p.stdout + p.stderr)
    if p.returncode:
        raise ValueError(label + ' failed, inspect ' + str(folder))
    return p.stdout.decode('utf8')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fresh = pathlib.Path(tempfile.mkdtemp(prefix='run-', dir=OUT))
    java, classes, assets, data = [fresh / n for n in ('java', 'classes', 'assets', 'data')]
    for d in (java, classes, assets, data):
        d.mkdir()
    for name, text in STUBS.items():
        p = java / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf8')
    actual = [m.HERE / 'client-patch/src/main/java/com/russiarp/unified/CacheGate.java',
              m.HERE / 'client-patch/CacheGateMigrationProbe.java', SNAP / 'ResourceAssets.java', SNAP / 'GraphicsAssets.java']
    for p in (m.HERE / 'client-patch/src/main/assets').rglob('*'):
        if p.is_file():
            q = assets / p.relative_to(m.HERE / 'client-patch/src/main/assets')
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, q)
    jar = m.WS / 'work/unified-launch-20261206/cache/java-qa/json-20240303.jar'
    run('javac', [SDK['javac'], '-encoding', 'UTF-8', '-source', '8', '-target', '8', '-cp', jar, '-d', classes, *sorted(java.rglob('*.java')), *actual], fresh)
    output = run('java', [SDK['java'], '-cp', str(classes) + os.pathsep + str(jar), 'com.russiarp.unified.HostMigrationMain', data, assets,
           m.WS / 'work/graphics-upgrade-20261206/audit-engine-assets/materialized-hd',
           m.HERE / 'immutable-pack/resource-pack-generation23.zip', m.HERE / 'client-patch/old-toc.bin'], fresh)
    report = json.loads(output.strip())
    report['sourcePins'] = [m.file_pin(p) for p in actual]
    report['stubbedPlatformScope'] = 'Host filesystem/asset streams, no Android framework/network/JNI; actual Java CacheGate recovery/PIN and ResourceAssets/GraphicsAssets13 HDR2 inputs/outputs.'
    report['jsonJar'] = m.file_pin(jar)
    report['runner'] = m.file_pin(pathlib.Path(__file__))
    report['directory'] = fresh.relative_to(m.WS).as_posix()
    m.write_json(OUT / 'report.json', report)
    if not report['passed']:
        raise ValueError('Host migration checks failed; inspect report.json')
    print(json.dumps({'passed': report['passed'], 'migrationChecks': len(report['checks']), 'realJavaHDR2Recipes': report['resourceRecipesPassed'], 'directory': report['directory']}))


if __name__ == '__main__':
    main()
