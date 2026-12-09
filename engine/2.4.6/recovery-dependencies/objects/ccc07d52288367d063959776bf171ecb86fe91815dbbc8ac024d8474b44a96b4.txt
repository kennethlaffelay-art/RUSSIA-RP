"""Build only three tiny headless LAB APKs with exact production scene SOs."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,copy,hashlib,json,os,re,secrets,struct,zipfile
from lab_common import *
def private_key():
 profile=Path(os.environ['USERPROFILE']).resolve();d=profile/'.codex/private-lab/graphics245-q01a2324a-20261209';d.mkdir(parents=True,exist_ok=True)
 assert d.resolve().is_relative_to(profile/'.codex')
 key=d/'lab-sign.p12';password=d/'lab-sign.pass'
 if not key.exists():
  assert not password.exists(),'Partial LAB key state; do not overwrite'
  with password.open('x',encoding='ascii')as f:f.write(secrets.token_urlsafe(32))
  os.chmod(password,0o600)
  run([TC['keytool'],'-genkeypair','-noprompt','-storetype','PKCS12','-keystore',key,'-alias','graphics245lab','-storepass:file',password,'-keypass:file',password,'-keyalg','RSA','-keysize','2048','-validity','14','-dname','CN=RUSSIA RP Headless Graphics LAB245'],timeout=60)
  os.chmod(key,0o600)
 assert key.is_file()and password.is_file()and not key.is_symlink()and not password.is_symlink()
 return key,password
def main():
 args=argparse.ArgumentParser();args.add_argument('--report',default=str(ROOT/'build/scene-build-report.json'));args.add_argument('--expected-report-sha');a=args.parse_args()
 receipt,native,digest=read_native_report(a.report,a.expected_report_sha)
 sources=[OUT/'ShadowBridge.java',OUT/'SmokeInstrumentation.java'];pins={relative(p):sha(p)for p in sources+[OUT/'lab_common.py',Path(__file__)]}
 source_id=hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest()[:10]
 build=OUT/('build-'+digest[:12]+'-'+source_id);build.mkdir(exist_ok=True)
 previous=build/'lab-build-report.json'
 if previous.exists():
  old=json.loads(previous.read_text('utf8'));assert old['sourcePins']==pins and old['nativeBuildReportSHA256']==digest
  for row in old['APKs'].values():assert sha(source_file(row['file']))==row['sha256']and certificate(source_file(row['file']))==row['signerCertificateSHA256']
  native_still_pinned(receipt,native,digest);print(json.dumps({'reused':True,'report':relative(previous),'sha256':sha(previous)}));return
 classes=build/'classes';dex=build/'dex';classes.mkdir(exist_ok=True);dex.mkdir(exist_ok=True)
 javac=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',TC['android_jar']+';'+TC['core_lambda_stubs'],'-d',str(classes),*map(str,sources)]
 argfile=build/'javac.args';argfile.write_text('\n'.join('"'+str(x).replace('\\','/')+'"'for x in javac),'utf8')
 run([TC['javac'],'-J-Xmx192m','@'+str(argfile)],build/'javac.log')
 run([TC['java'],'-Xmx192m','-cp',TC['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26','--lib',TC['android_jar'],'--output',dex,*classes.rglob('*.class')],build/'d8.log')
 key,password=private_key();rows={};signer=None
 for abi,(suffix,machine,ec)in ABIS.items():
  b=build/suffix;b.mkdir(exist_ok=True);pkg=PREFIX+suffix;lib=source_file(native['artifacts'][abi]['file']);data=lib.read_bytes()
  assert data[:4]==b'\x7fELF'and data[4]==ec and struct.unpack_from('<H',data,18)[0]==machine
  ndk=json.loads((ROOT/'toolchain/ndk.json').read_text('utf8'));readelf=Path(ndk['tools']['clang++.exe']).parent/'llvm-readelf.exe'
  symbols=run([readelf,'--dyn-syms','--wide',lib],b/'native-exports.txt').stdout.decode('utf8','replace')
  exports={line.split()[-1]for line in symbols.splitlines()if' GLOBAL 'in line and' DEFAULT 'in line and' UND 'not in line}
  assert exports=={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('disable','install','getStatsJSON')}
  dynamic=run([readelf,'-d',lib],b/'native-needed.txt').stdout.decode('utf8','replace');needed=re.findall(r'Shared library: \[([^\]]+)\]',dynamic)
  assert set(needed)<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
  headers=run([readelf,'-l','--wide',lib],b/'native-loads.txt').stdout.decode('utf8','replace');aligns=[line.split()[-1]for line in headers.splitlines()if line.strip().startswith('LOAD ')]
  assert aligns and all(int(x,16)>=16384 for x in aligns)
  manifest=b/'AndroidManifest.xml';manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="'+pkg+'" android:versionCode="1" android:versionName="0.1"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="30"/><application android:label="Headless Graphics LAB245" android:debuggable="true" android:allowBackup="false" android:extractNativeLibs="false"/><instrumentation android:name="com.russiarp.graphics245qa.SmokeInstrumentation" android:targetPackage="'+pkg+'" android:handleProfiling="false" android:functionalTest="true"/></manifest>','utf8')
  base=b/'base.apk';run([TC['aapt2'],'link','-I',TC['android_jar'],'--manifest',manifest,'--min-sdk-version','26','--target-sdk-version','30','-o',base],b/'aapt.log')
  unsigned=b/'unsigned.apk'
  with zipfile.ZipFile(base)as old,zipfile.ZipFile(unsigned,'w',zipfile.ZIP_STORED)as z:
   for item in old.infolist():z.writestr(copy.copy(item),old.read(item))
   z.writestr('classes.dex',(dex/'classes.dex').read_bytes());z.writestr('lib/'+abi+'/librrpshadows.so',data)
  aligned=b/'aligned.apk';run([TC['zipalign'],'-f','-P','16','4',unsigned,aligned],b/'align.log')
  apk=b/('Graphics245-'+suffix+'.apk');run([TC['java'],'-Xmx192m','-jar',TC['apksigner_jar'],'sign','--ks',key,'--ks-key-alias','graphics245lab','--ks-pass','file:'+str(password),'--v1-signing-enabled','false','--v2-signing-enabled','true','--v3-signing-enabled','false','--v4-signing-enabled','false','--out',apk,aligned],b/'sign.log')
  cert=certificate(apk,b/'signature-verify.log');run([TC['zipalign'],'-c','-P','16','4',apk],b/'align-verify.log')
  badging=run([TC['aapt2'],'dump','badging',apk],b/'badging.txt').stdout.decode('utf8','replace')
  tree=run([TC['aapt2'],'dump','xmltree',apk,'--file','AndroidManifest.xml'],b/'manifest-tree.txt').stdout.decode('utf8','replace')
  assert "package: name='"+pkg+"'"in badging and "targetSdkVersion:'30'"in badging and "native-code: '"+abi+"'"in badging
  assert 'uses-permission:'not in badging and 'launchable-activity:'not in badging
  assert all('E: '+x not in tree for x in('activity','service','receiver','provider'))and 'E: instrumentation'in tree
  if signer is None:signer=cert
  assert cert==signer
  with zipfile.ZipFile(apk)as z:
   names=z.namelist();assert len(names)==len(set(names))and set(names)=={'AndroidManifest.xml','resources.arsc','classes.dex','lib/'+abi+'/librrpshadows.so'}
   with zipfile.ZipFile(base)as original:
    assert z.read('AndroidManifest.xml')==original.read('AndroidManifest.xml')and z.read('resources.arsc')==original.read('resources.arsc')
   assert z.read('lib/'+abi+'/librrpshadows.so')==data and z.getinfo('lib/'+abi+'/librrpshadows.so').compress_type==zipfile.ZIP_STORED
  assert apk.stat().st_size<2*1024*1024
  rows[abi]={'package':pkg,'file':relative(apk),'sha256':sha(apk),'bytes':apk.stat().st_size,'nativeSHA256':native['artifacts'][abi]['sha256'],'signerCertificateSHA256':cert,'permissions':[],'hasActivity':False,'targetSDK':30,'manifestSHA256':sha(manifest),'actualJNIExports':sorted(exports),'actualNeeded':needed,'actualLoadAlignment':aligns,'officialManifestAudit':True}
 native_still_pinned(receipt,native,digest);assert pins=={relative(p):sha(p)for p in sources+[OUT/'lab_common.py',Path(__file__)]}
 result={'schema':'rrp-headless-android-smoke-lab-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourcePins':pins,'nativeBuildReport':relative(receipt),'nativeBuildReportSHA256':digest,'APKs':rows,'signerCertificateSHA256':signer,'keyPrivateProfileOnly':True,'privateKeyIncluded':False,'productionSigningKeyUsed':False,'installed':False,'GameOrMainClientChanged':False,'EGLExecuted':False,'noActivityOrPermissions':True,'toolchainReceiptSHA256':sha(TC_PATH)}
 path=build/'lab-build-report.json';path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'report':relative(path),'sha256':sha(path),'artifacts':{k:{n:v[n]for n in('file','sha256','bytes')}for k,v in rows.items()}}))
if __name__=='__main__':main()
