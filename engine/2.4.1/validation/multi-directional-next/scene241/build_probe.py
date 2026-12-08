import pathlib,json,subprocess,hashlib,zipfile,copy,sys,struct
H=pathlib.Path(__file__).resolve().parent;V=H.parents[1];WS=V.parents[2];sys.path.insert(0,str(V));import setup_owned as owned
TC=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text());report=V.parent/'next-integration/scene-next-build-report.json';R=json.loads(report.read_text());KEY=owned.PRIVATE/'lab-sign.p12';PASS=owned.PRIVATE/'lab-sign.pass'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(a,n,B):
 r=subprocess.run(list(map(str,a)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(B/n).write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
for abi,bits,machine in [('armeabi-v7a',1,40),('arm64-v8a',2,183)]:
 row=R['artifacts'][abi];lib=V.parent/row['file'];assert sha(lib)==row['sha256'];raw=lib.read_bytes();assert raw[:4]==b'\x7fELF'and raw[4]==bits and struct.unpack_from('<H',raw,18)[0]==machine
 B=H/('build-'+abi);B.mkdir(exist_ok=True);C=B/'classes';C.mkdir(exist_ok=True);D=B/'dex';D.mkdir(exist_ok=True);pkg='com.russiarp.sceneabiqa'+('64'if bits==2 else'32')
 manifest=B/'AndroidManifest.xml';manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="'+pkg+'" android:versionCode="1" android:versionName="0.1"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="30"/><application android:label="Owned scene ABI QA" android:debuggable="true" android:allowBackup="false"><activity android:name="com.russiarp.sceneabiqa.SceneABIActivity" android:exported="true"/></application></manifest>')
 pins={str(p.relative_to(V.parent)):sha(p)for p in(H/'SceneABIActivity.java',H/'ShadowBridge.java',lib,report)}
 args=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',TC['android_jar']+';'+TC['core_lambda_stubs'],'-d',str(C),str(H/'ShadowBridge.java'),str(H/'SceneABIActivity.java')];afile=B/'javac.args';afile.write_text('\n'.join('"'+s.replace('\\','/')+'"'for s in args));run([TC['javac'],'@'+str(afile)],'javac.log',B)
 run([TC['java'],'-cp',TC['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26','--lib',TC['android_jar'],'--output',D,*C.rglob('*.class')],'d8.log',B)
 base=B/'base.apk';run([TC['aapt2'],'link','-I',TC['android_jar'],'--manifest',manifest,'--min-sdk-version','26','--target-sdk-version','30','-o',base],'aapt.log',B)
 unsigned=B/'unsigned.apk'
 with zipfile.ZipFile(base)as old,zipfile.ZipFile(unsigned,'w',zipfile.ZIP_STORED)as z:
  for i in old.infolist():z.writestr(copy.copy(i),old.read(i))
  z.writestr('classes.dex',(D/'classes.dex').read_bytes());z.writestr('lib/'+abi+'/librrpshadows.so',raw)
 aligned=B/'aligned.apk';run([TC['zipalign'],'-f','-P','16','4',unsigned,aligned],'align.log',B);apk=B/'SceneABIProbe.apk';run([TC['java'],'-jar',TC['apksigner_jar'],'sign','--ks',KEY,'--ks-pass','file:'+str(PASS),'--out',apk,aligned],'sign.log',B);run([TC['java'],'-jar',TC['apksigner_jar'],'verify','--verbose',apk],'verify.log',B)
 assert pins=={str(p.relative_to(V.parent)):sha(p)for p in(H/'SceneABIActivity.java',H/'ShadowBridge.java',lib,report)}
 out={'package':pkg,'ABI':abi,'APK':str(apk.resolve()),'APK_SHA256':sha(apk),'nativeSHA256':row['sha256'],'sourcePins':pins,'permissions':[],'GamePresent':False,'productionAPKChanged':False};(B/'build-report.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
