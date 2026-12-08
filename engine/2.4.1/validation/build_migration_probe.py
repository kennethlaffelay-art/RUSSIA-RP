"""QA-only Android ART migration APK; no Game code or external directories."""
import pathlib,json,hashlib,copy,zipfile,subprocess,re
V=pathlib.Path(__file__).resolve().parent;A=V.parent/'assets/client-patch';WS=V.parents[2]
TC=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
import setup_owned
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);log.write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
B=V/'art-migration-v3';B.mkdir(exist_ok=True);src=B/'src';src.mkdir(exist_ok=True);classes=B/'classes';classes.mkdir(exist_ok=True);dex=B/'dex';dex.mkdir(exist_ok=True)
probe=A/'CacheGateMigrationProbe.java';candidate=A/'candidate-dex/classes.dex';catalog=A/'migration-catalogs.apk';old=A/'old-toc.bin'
expected={'CacheGateMigrationProbe.java':'0e10d1e5fc42e42a5961e2500a44c12033b4d67b59c4871a99d950ec17a0d6c8','classes.dex':'72e0f1ae335cdac104090bc21e4975cde5f12d084fa84f209fc24c1171a645d7','migration-catalogs.apk':'cbee95d4ce4284812db6118d2872f9756b56e9c33be1b6cb82d17cc94dde7974'}
for p in(probe,candidate,catalog):assert sha(p)==expected[p.name]
pins={str(p):sha(p)for p in(probe,candidate,catalog,old)}
(src/'CacheGateMigrationProbe.java').write_bytes(probe.read_bytes())
activity=r'''package com.russiarp.engineassetqa;
import android.app.Activity;import android.os.Bundle;import android.content.res.AssetManager;import android.widget.TextView;
import dalvik.system.DexClassLoader;import java.io.*;import java.lang.reflect.*;import java.nio.file.Files;import org.json.JSONObject;
public final class MigrationProbeActivity extends Activity {
 private byte[] asset(String n)throws Exception{try(InputStream i=getAssets().open(n)){ByteArrayOutputStream o=new ByteArrayOutputStream();byte[]b=new byte[16384];int q;while((q=i.read(b))!=-1)o.write(b,0,q);return o.toByteArray();}}
 @Override public void onCreate(Bundle b){super.onCreate(b);TextView text=new TextView(this);text.setText("Owned migration QA running");setContentView(text);String r=getIntent().getStringExtra("run");final String run=r!=null&&r.matches("[a-z0-9]{32}")?r:"invalid";new Thread(()->{
  android.os.Looper.prepare();JSONObject result=new JSONObject();try{
   File dir=new File(getFilesDir(),"probe-input-"+run);if(!dir.mkdir())throw new IOException("fresh owned dir");File dex=new File(dir,"candidate.dex"),cat=new File(dir,"catalogs.apk");Files.write(dex.toPath(),asset("candidate.dex"));Files.write(cat.toPath(),asset("catalogs.apk"));
   DexClassLoader loader=new DexClassLoader(dex.getAbsolutePath(),getCodeCacheDir().getAbsolutePath(),null,getClassLoader());Constructor<AssetManager> ctor=AssetManager.class.getDeclaredConstructor();ctor.setAccessible(true);AssetManager catalogs=ctor.newInstance();Method add=AssetManager.class.getDeclaredMethod("addAssetPath",String.class);add.setAccessible(true);int cookie=(Integer)add.invoke(catalogs,cat.getAbsolutePath());if(cookie==0)throw new IOException("catalog asset path rejected");
   result=CacheGateMigrationProbe.run(this,loader,catalogs,asset("old-toc.bin"));result.put("actualART",true).put("AndroidSDK",android.os.Build.VERSION.SDK_INT).put("run",run).put("classLoader",loader.getClass().getName());catalogs.close();
  }catch(Throwable failure){try{result.put("passed",false).put("fatal",failure.getClass().getName()+": "+String.valueOf(failure.getMessage())).put("actualART",true);}catch(Exception ignored){}}
  try{Files.write(new File(getFilesDir(),"report-"+run+".json").toPath(),result.toString(2).getBytes("UTF-8"));}catch(Exception ignored){}
  final String value=result.toString();runOnUiThread(()->text.setText(value));
 },"owned-cache-migration-qa").start();}
}'''
(src/'MigrationProbeActivity.java').write_text(activity)
manifest=B/'AndroidManifest.xml';manifest.write_text('''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.russiarp.engineassetqa" android:versionCode="1" android:versionName="0.1"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="30"/><application android:label="RUSSIA Owned ART QA" android:debuggable="true" android:allowBackup="false" android:theme="@android:style/Theme.Material.NoActionBar"><activity android:name=".MigrationProbeActivity" android:exported="true"/></application></manifest>''')
args=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',TC['android_jar']+';'+TC['core_lambda_stubs'],'-d',str(classes),*map(str,src.glob('*.java'))];argfile=B/'javac.args';argfile.write_text('\n'.join('"'+s.replace('\\','/')+'"'for s in args));run([TC['javac'],'@'+str(argfile)],B/'javac.log')
run([TC['java'],'-cp',TC['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26','--lib',TC['android_jar'],'--output',dex,*classes.rglob('*.class')],B/'d8.log')
base=B/'base.apk';run([TC['aapt2'],'link','-I',TC['android_jar'],'--manifest',manifest,'--min-sdk-version','26','--target-sdk-version','30','-o',base],B/'aapt.log')
unsigned=B/'unsigned.apk'
with zipfile.ZipFile(base)as oldzip,zipfile.ZipFile(unsigned,'w',zipfile.ZIP_STORED)as z:
 for info in oldzip.infolist():z.writestr(copy.copy(info),oldzip.read(info))
 for name,p in{'classes.dex':dex/'classes.dex','assets/candidate.dex':candidate,'assets/catalogs.apk':catalog,'assets/old-toc.bin':old}.items():z.writestr(name,p.read_bytes())
aligned=B/'aligned.apk';run([TC['zipalign'],'-f','4',unsigned,aligned],B/'align.log');apk=B/'MigrationProbe.apk';key=setup_owned.PRIVATE/'lab-sign.p12';password=setup_owned.PRIVATE/'lab-sign.pass';assert key.is_file()and password.is_file();run([TC['java'],'-jar',TC['apksigner_jar'],'sign','--ks',key,'--ks-pass','file:'+str(password),'--out',apk,aligned],B/'sign.log');run([TC['java'],'-jar',TC['apksigner_jar'],'verify','--verbose',apk],B/'verify.log')
assert pins=={str(p):sha(p)for p in(probe,candidate,catalog,old)}
report={'sourceInputPins':pins,'APK_SHA256':sha(apk),'APKBytes':apk.stat().st_size,'package':'com.russiarp.engineassetqa','permissions':[],'GameStarted':False,'externalRMLTOrPhoneWakeTouched':False,'actualARTRun':False,'wrapperSourceSHA256':sha(src/'MigrationProbeActivity.java')};(B/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
