import argparse,pathlib,json,hashlib,time,uuid,re
import setup_owned as owned
from run_native_fixture import png_rgba,finite
V=pathlib.Path(__file__).resolve().parent;P='com.russiarp.engineworldqa'
def sha(b):return hashlib.sha256(b).hexdigest()
def command(*args,check=True,timeout=60):
 r=owned.adb(*map(str,args),timeout=timeout)
 if check:assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')[:500]
 return r
def main():
 global P
 p=argparse.ArgumentParser();p.add_argument('--label',required=True);p.add_argument('--gles',type=int,choices=[2,3],required=True);p.add_argument('--install',action='store_true');p.add_argument('--resume-run');v=p.parse_args();assert re.fullmatch(r'[A-Za-z0-9_-]+',v.label)
 owned.verify_owned();b=V/'build'/v.label;meta=json.loads((b/'build-report.json').read_text());apk=pathlib.Path(meta['APK']);assert sha(apk.read_bytes())==meta['APK_SHA256'];P=meta['package'];assert P in('com.russiarp.engineworldqa','com.russiarp.engineworldqa64','com.russiarp.engineworldqa32')
 run=v.resume_run or uuid.uuid4().hex;assert re.fullmatch(r'[a-f0-9]{32}',run);out=V/'results'/('wld-'+v.label[-8:]+'-'+run[:8]+'-es'+str(v.gles));out.mkdir(parents=True,exist_ok=False)
 if v.install:
  install=['install']
  if meta['nativeABI']!='x86_64':install+=['--abi',meta['nativeABI']]
  r=command(*install,'-r',apk);(out/'install.log').write_bytes(r.stdout+r.stderr)
 if not v.resume_run:
  command('shell','am','force-stop',P);r=command('shell','am','start','-W','-n',P+'/com.russiarp.engineworldqa.WorldLabActivity','--ei','gles',v.gles,'--es','run',run);(out/'launch.log').write_bytes(r.stdout+r.stderr)
 print(json.dumps({'started':not bool(v.resume_run),'resumedHostCollection':bool(v.resume_run),'out':str(out)}),flush=True)
 result=None
 for _ in range(45):
  r=command('exec-out','run-as',P,'cat','files/world-report-'+run+'.json',check=False)
  if r.returncode==0:
   try:result=json.loads(r.stdout);break
   except json.JSONDecodeError:pass
  time.sleep(1)
 if result is None:
  pid=command('shell','pidof',P,check=False).stdout.decode().strip()
  if pid.isdigit():(out/'own-logcat.log').write_bytes(command('logcat','-d','--pid='+pid,check=False).stdout)
  raise RuntimeError('No owned world QA report; inspect own logcat')
 (out/'device-result.json').write_text(json.dumps(result,indent=2)+'\n');images={}
 for row in result.get('images',[]):
  leaf=row['file'];assert leaf.startswith('world-'+run+'-')and re.fullmatch(r'[A-Za-z0-9_.-]+\.rgba',leaf)
  localLeaf=leaf[len('world-'+run+'-'):];raw=command('exec-out','run-as',P,'cat','files/'+leaf).stdout;assert sha(raw)==row['sha256']and len(raw)==row['width']*row['height']*4;(out/localLeaf).write_bytes(raw);png=png_rgba(raw,row['width'],row['height'],row['lowerLeftOrigin']);(out/(localLeaf+'.png')).write_bytes(png);images[leaf]={'localFile':localLeaf,'rawSHA256':sha(raw),'PNG_SHA256':sha(png)}
 abiInfo=[line.strip()for line in command('shell','dumpsys','package',P).stdout.decode('utf8','replace').splitlines()if'primaryCpuAbi='in line or'secondaryCpuAbi='in line];(out/'package-abi.txt').write_text('\n'.join(abiInfo)+'\n')
 report={'schema':'rrp-private-world-boundary-host-qa-v1','requestedGLES':v.gles,'package':P,'requestedNativeABI':meta['nativeABI'],'packageABIInfo':abiInfo,'APK_SHA256':meta['APK_SHA256'],'nativeSO_SHA256':meta['nativeSO_SHA256'],'shim':meta['QAOnlyShim'],'buildReportSHA256':sha((b/'build-report.json').read_bytes()),'sourceLock':meta['sourceLock'],'result':result,'images':images,'finiteJSON':finite(result),'serial':owned.SERIAL,'adbPort':5062,'productionGameHookInstalled':False,'GameStarted':False,'userDevicesTouched':False};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':str(out/'report.json'),'nativeSO_SHA256':meta['nativeSO_SHA256'],'packageABIInfo':abiInfo,'result':result}),flush=True)
 assert result.get('passed')is True and result['failures']==0 and result['actualJavaJNIAndDlopenDlsym']is True and finite(result)
 assert result['requestedGLES']==v.gles and result['actualGLVersion'].startswith('OpenGL ES '+str(v.gles))
 assert result['checks']and all(x.get('passed')is True for x in result['checks'])and len(images)==4
 if meta['nativeABI']!='x86_64':
  assert any('primaryCpuAbi='+meta['nativeABI']in x for x in abiInfo)and result['highSession']>(1<<32)and result['highTicket']>(1<<32)
  assert ('aarch64-'if meta['nativeABI']=='arm64-v8a'else'ARMv7-')in result['QACompiledArchitecture']
if __name__=='__main__':main()
